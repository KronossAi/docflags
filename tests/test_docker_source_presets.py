import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset
from docflags_onboarding import merge_presets
from docflags_report import catalog_scope
ROOT=Path(__file__).resolve().parents[1]
def fenced(*lines):return '```bash\n'+'\n'.join(lines)+'\n```\n'

class DockerSourcePresets(unittest.TestCase):
    def test_exact_source_aliases_and_distinct_inspect_scopes(self):
        catalog=load_preset('docker-27.5.1');meta=json.loads((ROOT/'fixtures/presets/docker-source-provenance.json').read_text())
        self.assertEqual(len(catalog),193)
        for alias,target in meta['aliases'].items():self.assertEqual(catalog[tuple(alias.split())],catalog[tuple(target.split())])
        self.assertEqual(catalog[('docker','network','create')]['--internal'],('--internal',False))
        self.assertEqual(catalog[('docker','network','create')]['--ipv6'],('--ipv6',False))
        self.assertEqual(catalog[('docker','container','run')]['--net'],('--network',True))
        self.assertEqual(catalog[('docker','container','update')]['--restart'],('--restart',True));
        self.assertIn('--size',catalog[('docker','container','inspect')]);self.assertNotIn('--size',catalog[('docker','image','inspect')])
    def test_root_prefix_local_and_payload(self):
        catalog=merge_presets(['docker-27.5.1','compose-2.39.4'],load_preset)
        doc=fenced('docker --context prod container ls -a','docker --context prod compose -f file up -d',
                   'docker network create --internal --ipv6 --unknown network','docker container run --net bridge image app --payload',
                   'docker create --dns-opt option image app --payload','docker image inspect --type image ID',
                   'docker volume create --name data','docker container logs -h','docker ps --context prod')
        rows,n=source_lint(doc,catalog,shell_mode='structured');self.assertEqual(n,9)
        self.assertEqual([(x['line'],x['flag']) for x in rows],[(4,'--unknown'),(7,'--type'),(10,'--context')])
    def test_restart_policy_is_update_not_start(self):
        catalog=load_preset('docker-27.5.1')
        rows,n=source_lint(fenced('docker start sample --restart=always','docker update --restart always sample'),catalog,shell_mode='structured')
        self.assertEqual(n,2);self.assertEqual([x['flag'] for x in rows],['--restart']);self.assertIn('docker update --restart',rows[0]['guidance'])

    def test_compose_root_route_requires_both_explicit_versions(self):
        doc=fenced('docker --context prod compose -f file up -d')
        p=load_preset('compose-2.39.4');self.assertEqual(source_lint(doc,p,shell_mode='structured'),([],0))
        both=merge_presets(['docker-27.5.1','compose-2.39.4'],load_preset);self.assertEqual(source_lint(doc,both,shell_mode='structured'),([],1))
        self.assertNotEqual(catalog_scope(p,'structured')['digest'],catalog_scope(both,'structured')['digest'])
