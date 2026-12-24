"""Check ansible-core exact parser scope without contacting managed hosts."""
import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset


def fenced(*lines):
    return '```bash\n' + '\n'.join(lines) + '\n```\n'


class AnsiblePresetTests(unittest.TestCase):
    def setUp(self):
        self.specs = load_preset('ansible-core-2.21.7')

    def test_inventory(self):
        proof=json.loads((Path(__file__).parents[1]/'fixtures/presets/ansible-provenance.json').read_text())
        self.assertEqual({' '.join(k):len(v) for k,v in self.specs.items()},proof['commands'])
        invalid='--not-a-docflags-option-xyz'
        rows,n=source_lint(fenced(*(' '.join(key)+' '+invalid for key in self.specs)),self.specs)
        self.assertEqual((len(rows),n),(34,34))
        self.assertTrue(all(x['flag']==invalid for x in rows))

    def test_subcommands_aliases_and_arity(self):
        install=self.specs[('ansible-galaxy','collection','install')]
        self.assertEqual(install['-r'],('--requirements-file',True))
        self.assertEqual(install['--api-key'],('--token',True))
        self.assertEqual(install['--force'],('--force',False))
        sample=fenced('ansible-playbook -i inventory --check play.yml --limit test',
                      'ansible-galaxy -v collection install -r requirements.yml --force',
                      'ansible-inventory -i inventory --list',
                      'ansible-vault encrypt --vault-id dev@prompt secrets.yml',
                      'ansible-galaxy collection install --made-up-flag',
                      'ansible-playbook --made-up-flag play.yml')
        rows,n=source_lint(sample,self.specs,shell_mode='structured')
        self.assertEqual(n,6)
        self.assertEqual([(x['line'],x['flag']) for x in rows],[(6,'--made-up-flag'),(7,'--made-up-flag')])
