"""Git version-scoped option registrations and conservative routing."""
import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset


def fenced(*lines):
    return '```bash\n' + '\n'.join(lines) + '\n```\n'


class GitPresetTests(unittest.TestCase):
    def setUp(self):
        self.specs = load_preset('git-2.56.1')

    def test_inventory(self):
        data = json.loads((Path(__file__).parents[1] / 'fixtures/presets/git-provenance.json').read_text())
        self.assertEqual(len(data['commands']), 39)
        original = {key:flags for key,flags in self.specs.items() if ' '.join(key) in data['commands']}
        self.assertEqual(len(original), 39)
        for key, flags in original.items():
            self.assertEqual(len(flags), data['commands'][' '.join(key)]['option_spellings'])
            findings, matched = source_lint(fenced(' '.join(key) + ' --not-a-docflags-option-xyz'), self.specs)
            self.assertEqual(matched, 1, key)
            self.assertEqual([row['flag'] for row in findings], ['--not-a-docflags-option-xyz'], key)

    def test_known_arities_and_negation(self):
        clone = self.specs[('git', 'clone')]
        self.assertEqual(clone['-b'], ('--branch', True))
        self.assertEqual(clone['--no-branch'], ('--no-branch', False))
        self.assertEqual(clone['--recurse-submodules'], ('--recurse-submodules', False))
        self.assertTrue(self.specs[('git', 'push')]['--recurse-submodules'][1])
        sample = fenced('git clone --depth 1 --no-tags --filter=blob:none example',
                        'git branch -D old', 'git status --porcelain=v2 --no-renames',
                        'git push --recurse-submodules on-demand --force-with-lease=main',
                        'git grep -h -e needle -- --not-a-flag',
                        'git switch --create demo', 'git stash push --keep-index --no-include-untracked')
        rows, n = source_lint(sample, self.specs, shell_mode='structured')
        self.assertEqual((rows,n), ([],7))

    def test_root_scope_and_unsupported_commands(self):
        sample = fenced('git -C repo -c core.quotepath=false status --short',
                        'git --no-pager -C repo branch --not-a-docflags-option-xyz',
                        'git backfill --unknown', 'git bisect start --unknown',
                        'git clone --git-dir=wrong example')
        rows, n = source_lint(sample, self.specs, shell_mode='structured')
        self.assertEqual(n,4)
        self.assertEqual([(x['line'], x['flag']) for x in rows], [(3,'--not-a-docflags-option-xyz'),(5,'--unknown'),(6,'--git-dir')])

    def test_abbreviated_long_option_is_not_invented(self):
        rows, n = source_lint(fenced('git clone --dep 1 example', 'git status --porcel=v2',
                                     'git clone --depth-typo 1 example'), self.specs, shell_mode='structured')
        self.assertEqual(n,3)
        self.assertEqual([x['flag'] for x in rows], ['--depth-typo'])
