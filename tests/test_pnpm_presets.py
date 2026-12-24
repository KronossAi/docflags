"""pnpm's pinned nopt registrations, aliases, and child payload boundaries."""
import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset


def fenced(*lines):
    return '```bash\n'+'\n'.join(lines)+'\n```\n'


class PNPMTests(unittest.TestCase):
    def setUp(self):
        self.specs=load_preset('pnpm-11.25.0')

    def test_inventory(self):
        data=json.loads((Path(__file__).parents[1]/'fixtures/presets/pnpm-provenance.json').read_text())
        self.assertEqual({' '.join(key):len(flags) for key,flags in self.specs.items()},
                         {k:v['option_spellings'] for k,v in data['commands'].items()})
        sample=fenced(*(' '.join(key)+' --not-a-docflags-option-xyz' for key in self.specs))
        rows,n=source_lint(sample,self.specs,shell_mode='structured')
        self.assertEqual((len(rows),n),(43,43))
        self.assertTrue(all(x['flag']=='--not-a-docflags-option-xyz' for x in rows))

    def test_parser_aliases_payload_and_global_scope(self):
        sample=fenced('pnpm add --no-registry --no-save-exact demo',
                      'pnpm i demo -D','pnpm install --frozen-lockfile',
                      'pnpm --filter app run build --not-pnpm',
                      'pnpm exec eslint --not-pnpm','pnpm dlx --package=typescript tsc --not-pnpm',
                      'pnpm run-script build --not-pnpm','pnpm add --save-exac demo',
                      'pnpm add --quiet demo','pnpm add --not-a-docflags-option-xyz demo')
        rows,n=source_lint(sample,self.specs,shell_mode='structured')
        self.assertEqual(n,10)
        self.assertEqual([(x['line'],x['flag']) for x in rows],[(11,'--not-a-docflags-option-xyz')])
