"""Yarn Berry's verified built-in usage declarations and payload boundaries."""
import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset


def fenced(*lines):return '```bash\n'+'\n'.join(lines)+'\n```\n'


class YarnPresets(unittest.TestCase):
    def setUp(self):self.specs=load_preset('yarn-4.19.0')

    def test_inventory(self):
        data=json.loads((Path(__file__).parents[1]/'fixtures/presets/yarn-provenance.json').read_text())
        self.assertEqual({' '.join(k):len(v) for k,v in self.specs.items()},{k:v['option_spellings'] for k,v in data['commands'].items()})
        invalid='--not-a-docflags-option-xyz';rows,n=source_lint(fenced(*(' '.join(k)+' '+invalid for k in self.specs)),self.specs)
        self.assertEqual((len(rows),n),(59,59))

    def test_root_scope_and_berry_options(self):
        self.assertEqual(self.specs[('yarn','add')]['-D'],('--dev',False))
        self.assertEqual(self.specs[('yarn','add')]['--mode'],('--mode',True))
        sample=fenced('yarn --cwd repo install --immutable','yarn add -D demo',
                      'yarn dlx --package typescript tsc --child','yarn run --inspect build --child',
                      'yarn workspaces foreach -A run build --child','yarn create vite --template react','yarn npm audit --severity high',
                      'yarn install --frozen-lockfile','yarn workspace example run --child')
        rows,n=source_lint(sample,self.specs,shell_mode='structured');self.assertEqual(n,8)
        self.assertEqual([x['flag'] for x in rows],['--frozen-lockfile'])
