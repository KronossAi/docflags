"""npm 12's parser-backed strict flag behavior, aliases and subcommands."""
import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset


def fenced(*lines):return '```bash\n'+'\n'.join(lines)+'\n```\n'


class NPMPresets(unittest.TestCase):
    def setUp(self):self.specs=load_preset('npm-12.2.3')

    def test_inventory(self):
        proof=json.loads((Path(__file__).parents[1]/'fixtures/presets/npm-provenance.json').read_text())
        self.assertEqual({' '.join(k):len(v) for k,v in self.specs.items()},proof['commands'])
        self.assertNotIn(('npm','config'),self.specs)
        invalid='--not-a-docflags-option-xyz';rows,n=source_lint(fenced(*(' '.join(k)+' '+invalid for k in self.specs)),self.specs)
        self.assertEqual((len(rows),n),(125,125))

    def test_npm_12_exact_behavior(self):
        install=self.specs[('npm','install')];self.assertEqual(install['-D'],('--save-dev',False));self.assertIn('--dd',install);self.assertNotIn('-dd',install)
        sample=fenced('npm --prefix app i -D demo','npm install --legacy-peer-deps','npm install --legacy-peer-dep',
                      'npm install --dd','npm install -dd','npm run build -- --child',
                      'npm install --frozen-lockfile','npm trust github --repo example/demo --dry-run',
                      'npm install --no-no-registry','npm install --no-no-not-a-docflags-option-xyz')
        rows,n=source_lint(sample,self.specs,shell_mode='structured');self.assertEqual(n,10)
        self.assertEqual([x['flag'] for x in rows],['--legacy-peer-dep','-dd','--frozen-lockfile','--no-no-not-a-docflags-option-xyz'])
        self.assertEqual(rows[1]['suggestion'],'--dd')
