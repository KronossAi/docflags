import json
from pathlib import Path
import unittest
from docflags import parse_help, source_lint
from docflags_presets import load_preset
from docflags_onboarding import merge_presets
from docflags_migration import migration_lint

ROOT=Path(__file__).resolve().parents[1]

def fenced(*lines):return '```bash\n'+'\n'.join(lines)+'\n```\n'

class NonCobraPresets(unittest.TestCase):
    def test_uv_provenance_matches_every_option_count(self):
        data=json.loads((ROOT/'fixtures/presets/uv-provenance.json').read_text())
        catalog=load_preset('uv-0.13.15')
        supplement=json.loads((ROOT/'fixtures/presets/uv-source-provenance.json').read_text())
        self.assertEqual(len(catalog),43)
        self.assertEqual(set(data['commands'])|set(supplement['aliases']),{' '.join(k) for k in catalog})
        for command,flags in catalog.items():
            prefix=' '.join(command);base=supplement['aliases'].get(prefix,prefix)
            self.assertEqual(len(flags),data['commands'][base]['option_spellings']+supplement['commands'][base]['added'])
    def test_uv_payload_and_inherited_flags(self):
        specs=load_preset('uv-0.13.15')
        sample=fenced('uv run --python 3.12 python script.py --fake', 'uvx ruff --fix',
                      'uv tool run --from ruff ruff check --fix', 'uv --directory proj run --typo python',
                      'uv pip --directory proj install --unknown example', 'uv pip install --no-deps requests',
                      'uv run -m pytest --bad-for-uv', 'uv run --script script.py --bad-for-uv')
        findings,count=source_lint(sample,specs,shell_mode='structured')
        self.assertEqual(count,8)
        self.assertEqual([(i['line'],i['flag']) for i in findings],[(5,'--typo'),(6,'--unknown')])
    def test_uv_source_hidden_aliases_and_command_aliases(self):
        specs=load_preset('uv-0.13.15')
        doc=fenced('uv sync --dev','uv --no-cache-dir sync --dev','uv pip ls --no-cache-dir',
                   'uv virtualenv --python 3.13','uv v --python 3.13',
                   'uv venv --python-version 3.13','uv pip install --dev package')
        rows,n=source_lint(doc,specs,shell_mode='structured');self.assertEqual(n,7)
        self.assertEqual([(x['line'],x['flag']) for x in rows],[(7,'--python-version'),(8,'--dev')])
        self.assertIn('uv venv --python VERSION',rows[0]['guidance']);self.assertIn('uv add --dev',rows[1]['guidance'])
        self.assertEqual(specs[('uv','sync')]['--dev'],('--dev',False))
        self.assertNotIn('--dev',specs[('uv','pip','install')])

    def test_rg_aliases_negations_and_hidden_short(self):
        specs=load_preset('ripgrep-15.2.0');flags=specs[('rg',)]
        self.assertEqual(len(flags),189)
        self.assertEqual(flags['--maxdepth'],('--max-depth',True))
        self.assertEqual(flags['--passthrough'],('--passthru',False))
        self.assertEqual(flags['-.'],('--hidden',False))
        self.assertEqual(flags['--no-context-separator'],('--no-context-separator',False))
        sample=fenced('rg -. --no-heading --no-context-separator --ignore --maxdepth 2 needle .',
                      'rg --print0 needle .','rg --maxdepth 1 --max-depth 2 needle')
        findings,n=source_lint(sample,specs,shell_mode='structured')
        self.assertEqual(n,3)
        self.assertEqual([x['flag'] for x in findings],['--print0'])
    def test_plain_help_punctuation_alias(self):
        flags=parse_help('USAGE:\n    rg PATTERN\n\nINPUT OPTIONS:\n    -., --hidden\n        Search hidden files\n', 'clap')
        self.assertEqual(flags['-.'],('--hidden',False))
    def test_combined_presets(self):
        specs=merge_presets(['ripgrep-15.2.0','uv-0.13.15','gh-2.108.0'],load_preset)
        report,count=source_lint(fenced('uv pip install --no-deps pkg && rg --hidden x . | gh pr list --state open'),specs,shell_mode='structured')
        self.assertEqual(count,3);self.assertEqual(report,[])
