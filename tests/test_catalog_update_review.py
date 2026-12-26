import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import catalog_snapshot, plan_catalog_updates as planner, review_catalog_update as reviewer

ROOT=Path(__file__).parent.parent


class CatalogUpdateReviewTests(unittest.TestCase):
    def test_artifact_bytes_exact_and_bounded(self):
        content=b'not-an-executable-artifact'
        expected={'filename':'package.tgz','url':'https://example.invalid/package.tgz','algorithm':'sha256','digest':hashlib.sha256(content).hexdigest()}
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'artifact'; path.write_bytes(content)
            result=reviewer.verify_local_artifact(path,expected)
            self.assertEqual(result['verification'],'local-bytes-match-captured-checksum')
            self.assertEqual(result['size_bytes'],len(content)); self.assertNotIn(str(path),json.dumps(result))
            with patch.object(reviewer,'MAX_ARTIFACT_BYTES',len(content)-1), self.assertRaises(ValueError):
                reviewer.verify_local_artifact(path,expected)
            path.write_bytes(content+b'changed')
            with self.assertRaises(ValueError): reviewer.verify_local_artifact(path,expected)
            if hasattr(Path,'symlink_to'):
                alias=path.with_name('alias')
                try: alias.symlink_to(path)
                except OSError: pass
                else:
                    with self.assertRaises(ValueError): reviewer.verify_local_artifact(alias,expected)

    def test_history_gate_preserves_catalog_and_provenance(self):
        prior=json.loads((ROOT/'fixtures/presets/catalog-maintenance-snapshot.json').read_text()); after=copy.deepcopy(prior)
        target=copy.deepcopy(prior['presets'][0]);target.update(preset='demo-2.0.0',family='demo',version='2.0.0');after['presets'].append(target)
        after['evidence_files'].append({'file':'demo-2.0.0-provenance.json','sha256':'a'*64})
        # File names allow digits/hyphens only in today's reviewed snapshot format;
        # use a separate normalized evidence name for version-specific proof.
        after['evidence_files'][-1]['file']='demo-2-0-0-provenance.json'
        diff=reviewer.historical_gate(prior,after,'demo-2.0.0')
        self.assertEqual(diff['new_presets'],['demo-2.0.0'])
        self.assertEqual(diff['new_evidence_files'],['demo-2-0-0-provenance.json'])
        for mutate in ('semantic','evidence','removed','wrong-version'):
            broken=copy.deepcopy(after)
            if mutate=='semantic':broken['presets'][0]['catalog_digest']='sha256:'+'1'*64
            elif mutate=='evidence':broken['evidence_files'][0]['sha256']='2'*64
            elif mutate=='removed':broken['presets'].pop(0)
            else:broken['presets'][-1]['preset']='demo-2.0.1';broken['presets'][-1]['version']='2.0.1'
            with self.subTest(mutate=mutate),self.assertRaises(ValueError): reviewer.historical_gate(prior,broken,'demo-2.0.0')

    def test_review_existing_versions_no_executable_or_network(self):
        data=b'authored-inert-package-fixture'; version='2.108.0'; tag='v'+version
        filename=f'gh_{version}_linux_amd64.tar.gz';url=f'https://github.com/cli/cli/releases/download/{tag}/{filename}'
        raw=json.dumps({'tag_name':tag,'draft':False,'prerelease':False,'html_url':f'https://github.com/cli/cli/releases/tag/{tag}',
            'assets':[{'name':filename,'browser_download_url':url,'digest':'sha256:'+hashlib.sha256(data).hexdigest()}]}).encode()
        prior=json.loads((ROOT/'fixtures/presets/catalog-maintenance-snapshot.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path=root/'inert';path.write_bytes(data)
            planner.write_capture(root,'gh',raw,'2026-12-26T03:30:00+00:00')
            with patch.object(planner,'fetch_url',side_effect=AssertionError('network forbidden')):
                result=reviewer.review('gh',version,root,'2.46.0',{filename:path},prior,allow_existing=True)
                self.assertEqual(result['mode'],'existing-version-replay');self.assertFalse(result['catalog_change_authorized'])
                self.assertEqual(len(result['catalog_diff']['shared_commands']),2)
                self.assertEqual(len(result['catalog_diff']['target_only_coverage']),203)
                self.assertEqual(result['capture_parser_validation'],'separate-native-or-source-proof-required')
                self.assertEqual(len(result['route_or_contract_scopes']),2)
                self.assertFalse(any(result['preservation'].values()))
                with self.assertRaises(ValueError): reviewer.review('gh',version,root,'2.46.0',{filename:path},prior)
                (root/'gh.capture.json').unlink()
                with self.assertRaises(ValueError): reviewer.expected_artifacts('gh',version,root)

    def test_capture_encoder_rejects_ambiguous_parser_shapes(self):
        from tools.capture_pip_catalog import encode_registered
        encoded,aliases,flags=encode_registered([[['-r'],['--requirement','--requirements'],True],[[],['--quiet'],False]])
        self.assertEqual(set(encoded.split()),{'r:requirement=','quiet'})
        self.assertEqual(aliases,{'--requirements':'--requirement'})
        self.assertEqual(flags['-r'],('--requirement',True))
        for rows in ([[['-a','-b'],['--thing'],True]],[[[],['--thing'],True],[[],['--thing'],False]],[[[],[],True]],[[[],['--thing'],1]]):
            with self.assertRaises(ValueError):encode_registered(rows)

    def test_source_only_tags_cannot_claim_artifact_verification(self):
        raw=json.dumps([{'name':'v2.56.1','commit':{'sha':'a'*40,'url':'https://api.github.com/repos/git/git/commits/'+'a'*40}}]).encode()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);planner.write_capture(root,'git',raw,'2026-12-26T03:30:00+00:00')
            with self.assertRaisesRegex(ValueError,'source-only tag'): reviewer.expected_artifacts('git','2.56.1',root)


if __name__=='__main__':unittest.main()
