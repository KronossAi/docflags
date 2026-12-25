import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset
from docflags_onboarding import merge_presets
from docflags_report import catalog_scope

ROOT=Path(__file__).resolve().parents[1]
def fenced(*lines):return '```bash\n'+'\n'.join(lines)+'\n```\n'

class ComposePresets(unittest.TestCase):
    def test_attested_command_and_alias_counts(self):
        data=json.loads((ROOT/'fixtures/presets/compose-provenance.json').read_text());specs=load_preset('compose-2.39.4')
        self.assertEqual(len(specs),76)
        original = {key:flags for key,flags in specs.items() if key[-1] in data['commands'] and len(key)==(3 if key[0]=='docker' else 2)}
        self.assertEqual(len(original),64)
        for key,flags in original.items():self.assertEqual(len(flags),data['commands'][key[-1]]['registered_option_spellings'])
        self.assertEqual(specs[('docker','compose','exec')]['-T'],('--no-tty',False))
        self.assertEqual(specs[('docker-compose','exec')]['--no-TTY'],('--no-tty',False))
        self.assertEqual(specs[('docker','compose','run')]['--volumes'],('--volume',True))
        self.assertIn('--compress',specs[('docker','compose','build')])
    def test_prefix_local_routing_and_payload_boundaries(self):
        specs=merge_presets(['docker-27.5.1','compose-2.39.4'],load_preset)
        text=fenced('docker compose -f compose.yml -p project --dry-run up -d --wait',
                    'docker-compose --profile dev up --unknown', 'docker compose up --file compose.yml',
                    'docker compose exec -T service app --payload',
                    'docker compose -p project run -p 1234:1234 service app --payload',
                    'docker compose run --volumes source:target service app',
                    'docker compose run --no-tty service app','docker compose down --volume',
                    'docker compose build --compress','docker compose --unknown up -d',
                    'docker compose -f up','docker compose --project-name=demo config --quiet')
        findings,count=source_lint(text,specs,shell_mode='structured')
        self.assertEqual(count,10)
        self.assertEqual([(x['line'],x['flag']) for x in findings],[(3,'--unknown'),(4,'--file'),(8,'--no-tty')])
        self.assertEqual(findings[-1]['suggestion'],'--no-TTY')
    def test_prefix_only_scope_is_bound_and_not_in_leaf_flags(self):
        specs=load_preset('compose-2.39.4')
        self.assertNotIn('--file',specs[('docker','compose','up')])
        self.assertNotEqual(catalog_scope(specs,'structured')['digest'],catalog_scope(dict(specs),'structured')['digest'])
        sample=fenced('docker compose -f file up --unknown')
        self.assertEqual(source_lint(sample,specs,shell_mode='conservative'),([],0))
        self.assertEqual(source_lint(sample,dict(specs),shell_mode='structured'),([],0))
