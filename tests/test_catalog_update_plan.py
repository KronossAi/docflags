import base64
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError

from tools import plan_catalog_updates as planner


def encoded(obj):
    return json.dumps(obj).encode()


def gh_release(version='2.109.0'):
    tag = 'v' + version
    name = f'gh_{version}_linux_amd64.tar.gz'
    root = 'https://github.com/cli/cli/releases'
    return {'tag_name': tag, 'draft': False, 'prerelease': False, 'html_url': root + '/tag/' + tag,
            'assets': [{'name': name, 'browser_download_url': f'{root}/download/{tag}/{name}', 'digest': 'sha256:' + 'a' * 64}]}


def npm_release(name='pnpm', version='12.31.0'):
    return {'name': name, 'version': version, 'dist': {'tarball': f'https://registry.npmjs.org/{name}/-/{name.split("/")[-1]}-{version}.tgz',
            'integrity': 'sha512-' + base64.b64encode(b'a' * 64).decode()}}


class CatalogUpdatePlanTests(unittest.TestCase):
    def test_kind_published_asset_identity(self):
        tag='v0.33.1';name='kind-linux-amd64';repo='kubernetes-sigs/kind'
        obj={'tag_name':tag,'draft':False,'prerelease':False,'html_url':f'https://github.com/{repo}/releases/tag/{tag}',
             'assets':[{'name':name,'browser_download_url':f'https://github.com/{repo}/releases/download/{tag}/{name}','digest':'sha256:'+'1'*64}]}
        p=planner.proposal('kind',encoded(obj))['observations'][0]
        self.assertEqual(p['version'],'0.33.1');self.assertEqual(p['artifact']['filename'],name)
        self.assertEqual(p['artifact']['digest'],'1'*64);self.assertEqual(p['comparison_version'],'0.33.0')
        obj['assets'][0]['browser_download_url']='https://example.org/kind-linux-amd64'
        with self.assertRaises(ValueError):planner.proposal('kind',encoded(obj))

    def test_task_published_asset_identity(self):
        tag='v3.55.1';name='task_linux_amd64.tar.gz';repo='go-task/task'
        obj={'tag_name':tag,'draft':False,'prerelease':False,'html_url':f'https://github.com/{repo}/releases/tag/{tag}',
             'assets':[{'name':name,'browser_download_url':f'https://github.com/{repo}/releases/download/{tag}/{name}','digest':'sha256:'+'1'*64}]}
        p=planner.proposal('task',encoded(obj))['observations'][0]
        self.assertEqual(p['version'],'3.55.1');self.assertEqual(p['artifact']['filename'],name)
        self.assertEqual(p['comparison_version'],'3.55.0')

    def test_numeric_comparison_and_major_line_no_mutation(self):
        p = planner.proposal('gh', encoded(gh_release()))
        self.assertEqual(p['observations'][0]['status'], 'newer-in-major-review-required')
        self.assertEqual(p['observations'][0]['comparison_version'], '2.108.0')
        self.assertEqual(p['bundled_versions'], ['2.46.0', '2.108.0'])
        self.assertEqual(p['observations'][0]['artifact']['verification'], 'published-not-downloaded')
        self.assertFalse(p['catalog_change_authorized'])
        for ver, expected in [('2.108.0','already-bundled'),('2.99.0','not-newer-than-known-line'),('3.0.0','new-major-review-required'),('2.108','ambiguous-version-spelling')]:
            item = planner.proposal('gh', encoded(gh_release(ver)))['observations'][0]
            self.assertEqual(item['status'], expected)
        self.assertEqual(planner.version_key('1.10'), planner.version_key('1.10.0'))
        self.assertGreater(planner.version_key('1.10'), planner.version_key('1.9'))
        for bad in ['v1.2','1.2rc1','1.2.3-beta','01.1','1.*','>=1.2','1','1.2.3+rev']:
            with self.subTest(bad=bad), self.assertRaises(ValueError): planner.version_key(bad)

    def test_reject_untrusted_release_and_ambiguity(self):
        baseline = gh_release()
        for key, value in [('draft',True),('prerelease',True),('tag_name','v2.109.0-beta.1'),('html_url','https://evil.invalid/release'),('assets',baseline['assets'] * 2)]:
            release = copy.deepcopy(baseline); release[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): planner.proposal('gh',encoded(release))
        for key, value in [('browser_download_url','https://evil.invalid/asset'),('digest','sha256:abc')]:
            release = copy.deepcopy(baseline); release['assets'][0][key] = value
            with self.assertRaises(ValueError): planner.proposal('gh',encoded(release))
        release = copy.deepcopy(baseline); release['assets'][0]['digest'] = None
        self.assertIsNone(planner.proposal('gh',encoded(release))['observations'][0]['artifact'])
        with self.assertRaises(ValueError): planner.proposal('gh', b'{"tag_name":"v1.2","tag_name":"v2.0"}')

    def test_registry_identity_integrity_and_major_versions(self):
        p = planner.proposal('pnpm', encoded(npm_release()))
        self.assertEqual(p['observations'][0]['comparison_version'], '12.30.1')
        self.assertEqual(p['bundled_versions'], ['11.25.0','12.30.1'])
        self.assertEqual(p['observations'][0]['artifact']['digest'],'61'*64)
        self.assertEqual(planner.proposal('pnpm', encoded(npm_release(version='11.26.0')))['observations'][0]['comparison_version'], '11.25.0')
        yarn = planner.proposal('yarn', encoded(npm_release('@yarnpkg/cli-dist','4.19.0')))
        self.assertEqual(yarn['observations'][0]['status'], 'already-bundled')
        bad = npm_release(); bad['dist']['integrity']='sha1-xyz'
        with self.assertRaises(ValueError): planner.proposal('pnpm', encoded(bad))
        with self.assertRaises(ValueError): planner.proposal('pnpm', encoded(npm_release('npm')))

    def test_pypi_v1_not_v2_and_yanked(self):
        def package(version, yanked=False):
            name=f'awscli-{version}-py3-none-any.whl'
            return {'info': {'name':'awscli','version':version}, 'urls':[{'packagetype':'bdist_wheel','yanked':yanked,'filename':name,
                'url': 'https://files.pythonhosted.org/packages/aa/bb/'+'c'*60+'/'+name, 'digests':{'sha256':'d'*64}}]}
        p=planner.proposal('awscli-v1',encoded(package('1.46.4')))
        self.assertEqual(p['bundled_versions'],['1.46.3'])
        self.assertEqual(p['observations'][0]['version'],'1.46.4')
        with self.assertRaises(ValueError): planner.proposal('awscli-v1',encoded(package('2.44.8')))
        with self.assertRaises(ValueError): planner.proposal('awscli-v1',encoded(package('1.46.4',True)))

    def test_go_multiple_supported_lines(self):
        def release(v, stable=True):
            tag='go'+v
            return {'version':tag,'stable':stable,'files':[{'filename':tag+'.linux-amd64.tar.gz','version':tag,'os':'linux','arch':'amd64','kind':'archive','sha256':'c'*64}]}
        p=planner.proposal('go',encoded([release('1.26.12'),release('1.28.0'),release('1.29rc1',False)]))
        self.assertEqual([x['version'] for x in p['observations']],['1.28.0','1.26.12'])
        with self.assertRaises(ValueError): planner.proposal('go',encoded([release('1.28.0'),release('1.28.0')]))

    def test_offline_capture_digest_matching_no_network(self):
        raw=encoded(gh_release()); timestamp='2026-12-26T03:30:00+00:00'
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            with patch.object(planner,'fetch',side_effect=AssertionError('network forbidden')):
                planner.write_capture(root,'gh',raw,timestamp)
                report=planner.replay(root,'gh')
                self.assertEqual(report['metadata_sha256'],hashlib.sha256(raw).hexdigest())
                self.assertEqual(report['transport'],'offline-digest-matched')
                self.assertEqual(report['captured_at'],timestamp)
                (root/'gh.json').write_bytes(raw+b' ')
                with self.assertRaises(ValueError): planner.replay(root,'gh')
                (root/'gh.capture.json').unlink()
                self.assertEqual(planner.replay(root,'gh')['transport'],'offline-unattested')
                self.assertIsNone(planner.replay(root,'gh')['captured_at'])

    def test_bounded_source_tag_identity(self):
        def tag(name, sha='a'*40, repo='aws/aws-cli'):
            return {'name': name, 'commit': {'sha': sha, 'url': f'https://api.github.com/repos/{repo}/commits/{sha}'}}
        tags = [tag('2.45.0-preview'), tag('1.99.0'), tag('2.44.8'), tag('2.45.1')]
        p = planner.proposal('awscli-v2', encoded(tags))
        observation = p['observations'][0]
        self.assertEqual(p['bundled_versions'], ['2.44.8'])
        self.assertEqual(observation['version'], '2.45.1')
        self.assertEqual(observation['source_revision'], 'a'*40)
        self.assertIsNone(observation['artifact'])
        self.assertIn('bounded-page-not-global-latest', observation['observation_basis'])
        with self.assertRaises(ValueError): planner.proposal('awscli-v2', encoded([tag('2.45.1'),tag('v2.45.1')]))
        with self.assertRaises(ValueError): planner.proposal('awscli-v2', encoded([tag('2.45.1',repo='unknown/repo')]))

    def test_checksum_bound_to_exact_metadata_version(self):
        item = planner.proposal('kubectl', b'v1.38.0')
        v = item['observations'][0]
        self.assertEqual(v['version'], '1.38.0')
        raw = b'a'*64+b'\n'
        planner.verify_checksum_metadata('kubectl',item,raw)
        self.assertEqual(v['artifact']['url'],'https://dl.k8s.io/release/v1.38.0/bin/linux/amd64/kubectl')
        self.assertEqual(v['checksum_metadata']['sha256'],hashlib.sha256(raw).hexdigest())
        self.assertFalse(item['catalog_change_authorized'])
        with self.assertRaises(ValueError): planner.verify_checksum_metadata('kubectl',item,b'a'*64+b' evil')
        meta = gh_release('4.0.0'); meta['html_url']='https://github.com/helm/helm/releases/tag/v4.0.0'; meta['assets']=[]
        helm=planner.proposal('helm',encoded(meta)); valid=('a'*64+'  helm-v4.0.0-linux-amd64.tar.gz\n').encode()
        for bad in (valid*2,valid.replace(b'4.0.0',b'4.1.0'),valid.replace(b'linux-amd64',b'windows-amd64')):
            with self.assertRaises(ValueError): planner.verify_checksum_metadata('helm',helm,bad)
        planner.verify_checksum_metadata('helm',helm,valid)
        self.assertEqual(helm['observations'][0]['artifact']['digest'],'a'*64)

    def test_checksum_offline_sidecar_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); timestamp='2026-12-26T03:30:00+00:00'; raw=b'v1.38.0'; sha=b'f'*64
            planner.write_capture(root,'kubectl',raw,timestamp)
            item=planner.replay(root,'kubectl')
            spec=planner.checksum_spec('kubectl','1.38.0')
            planner.write_capture(root,'kubectl',sha,timestamp,checksum_url=spec[2])
            self.assertTrue(planner.attach_supplement('kubectl',item,directory=root))
            self.assertEqual(item['observations'][0]['checksum_metadata']['transport'],'offline-digest-matched')
            (root/'kubectl.checksum.txt').write_bytes(b'e'*64)
            other=planner.replay(root,'kubectl')
            self.assertFalse(planner.attach_supplement('kubectl',other,directory=root))
            self.assertIsNone(other['observations'][0]['artifact'])
            self.assertEqual(other['observations'][0]['checksum_metadata']['status'],'unverified')

    @unittest.skipIf(planner.tomllib is None, 'developer Rust TOML replay requires Python 3.11+')
    def test_cargo_distribution_label_not_internal_crate_version(self):
        raw=('''manifest-version="2"
 date="2026-12-24"
 [pkg.rust]
 version="1.101.0 (123abc 2026-12-22)"
 [pkg.cargo]
 version="0.102.0 (abc123 2026-12-16)"
 [pkg.cargo.target.x86_64-unknown-linux-gnu]
 available=true
 xz_url="https://static.rust-lang.org/dist/2026-12-24/cargo-1.101.0-x86_64-unknown-linux-gnu.tar.xz"
 xz_hash="'''+'a'*64+'"\n').encode()
        p=planner.proposal('cargo',raw)['observations'][0]
        self.assertEqual(p['version'],'1.101.0'); self.assertEqual(p['cargo_internal_version'],'0.102.0')
        self.assertIn('executable-version-unverified', p['observation_basis'])
        with self.assertRaises(ValueError): planner.proposal('cargo',raw.replace(b'cargo-1.101.0',b'cargo-0.102.0'))

    def test_cloud_sdk_required_two_component_archives(self):
        revision=20261223164614
        obj={'version':'596.0.2','revision':revision,'components':[{'id':k,'data':{'source':f'components/google-cloud-sdk-{k}-{revision}.tar.gz','type':'tar','checksum':'a'*64}} for k in ('core','gcloud-deps')]}
        p=planner.proposal('gcloud',encoded(obj))['observations'][0]
        self.assertEqual(p['version'],'596.0.2')
        self.assertIn('gcloud-deps',p['additional_artifacts'][0]['filename'])
        with self.assertRaises(ValueError): planner.proposal('gcloud',encoded({**obj,'components':obj['components'][:1]}))

    def test_dated_observation_has_all_sources_without_authorization(self):
        path = Path(__file__).parent.parent / 'fixtures/presets/release-metadata-observation-2026-12-26.json'
        d = json.loads(path.read_text())
        self.assertEqual(d['schema'], planner.SCHEMA)
        # Historical inventory is immutable; new families have their own dated evidence.
        kind=json.loads((path.parent/'kind-release-metadata-observation.json').read_text())
        self.assertEqual(kind['schema'],planner.SCHEMA)
        self.assertEqual([s['source'] for s in kind['sources']],['kind'])
        self.assertEqual(kind['sources'][0]['observations'][0]['version'],'0.33.0')
        self.assertEqual(kind['sources'][0]['transport'],'offline-digest-matched')
        self.assertFalse(kind['sources'][0]['catalog_change_authorized'])
        task=json.loads((path.parent/'task-release-metadata-observation.json').read_text())
        self.assertEqual([s['source'] for s in task['sources']],['task'])
        self.assertEqual(task['sources'][0]['observations'][0]['version'],'3.55.0')
        self.assertTrue(all(s['transport']=='offline-digest-matched' and not s['catalog_change_authorized'] for s in task['sources']))
        self.assertEqual(set(s['source'] for s in d['sources']+kind['sources']+task['sources']), set(planner.ENDPOINTS))
        self.assertEqual(len({s['family'] for s in d['sources']}), 20)
        self.assertTrue(all(s['transport']=='offline-digest-matched' and not s['catalog_change_authorized'] for s in d['sources']))
        observations=[o for s in d['sources'] for o in s['observations']]
        self.assertEqual(len(observations),22)
        self.assertEqual(sum(o['artifact'] is not None for o in observations),19)
        self.assertTrue(all(o['artifact'] is None or o['artifact']['verification']=='published-not-downloaded' for o in observations))
        self.assertTrue(planner.SHA.fullmatch(d['raw_capture_archive_sha256']))

    def test_fixed_source_and_size_limits(self):
        with self.assertRaises(ValueError): planner.parse('https://evil.invalid',b'{}')
        with patch.object(planner,'MAX_METADATA',4):
            with self.assertRaises(ValueError): planner.parse('gh',b'{"a":1}')
        with self.assertRaises(URLError): planner.NoRedirect().redirect_request(None,None,None,None,None,None)
        with patch.object(planner,'build_opener',side_effect=AssertionError('network forbidden')):
            for url in ('https://evil.invalid','https://get.helm.sh/a','https://dl.k8s.io/release/v1.2../bin/linux/amd64/kubectl.sha256','https://releases.hashicorp.com/terraform/1.2/terraform_1.3_SHA256SUMS'):
                with self.assertRaises(ValueError): planner.fetch_url(url,1024)


if __name__ == '__main__': unittest.main()
