import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset
from docflags_git_inventory_presets import GIT_INVENTORY_PRESET


def fenced(*lines):
    return '```bash\n'+'\n'.join(lines)+'\n```\n'


class GitInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=json.loads((Path(__file__).parent.parent/'fixtures/presets/git-inventory-provenance.json').read_text())
        cls.git=load_preset('git-2.56.1')

    def test_inventory_and_sources(self):
        p=self.proof
        self.assertEqual(len(p['advertised_commands']),154)
        self.assertEqual(len(p['excluded_guides']),19)
        self.assertEqual(len(p['covered_top_level_before']),85)
        self.assertEqual(len(p['covered_top_level_after']),102)
        self.assertEqual(len(p['remaining_top_level']),52)
        self.assertEqual(set(p['covered_top_level_after']),{k[1] for k in self.git}&set(p['advertised_commands']))
        self.assertEqual(set(p['remaining_top_level']),set(p['advertised_commands'])-set(p['covered_top_level_after']))
        self.assertEqual(sum(row['count'] for row in p['new_scopes'].values()),469)
        for key,row in p['new_scopes'].items():
            flags=self.git[tuple(key.split())]
            self.assertEqual(len(flags),row['count'])
            for item in row['declarations']:
                for name,spec in item['spellings'].items():
                    if name in p['excluded_broken'].get(key,[]):
                        self.assertNotIn(name,flags)
                    else:self.assertEqual(flags[name],tuple(spec))

    def test_all_new_scopes(self):
        names=sorted(GIT_INVENTORY_PRESET['commands'])
        findings,n=source_lint(fenced(*(name+' --docflags-sentinel-unknown' for name in names)),self.git,shell_mode='structured')
        self.assertEqual(n,len(names))
        self.assertEqual([x['line'] for x in findings],list(range(2,len(names)+2)))

    def test_arity_and_payload(self):
        doc=fenced('git range-diff -U3 --creation-factor 80 old...new',
                   'git range-diff --no-ignore-matching-lines sample',
                   'git range-diff -M90% --invalid-docflags old...new',
                   'git show-branch -g5,HEAD --invalid-docflags',
                   'git for-each-repo --config repo.all fetch --payload',
                   'git -C repo hook run --jobs 2 pre-commit -- --payload',
                   'git hook run --jobs 2 pre-commit --end-of-options --payload',
                   'git history drop --update-refs=branches --dry-run HEAD',
                   'git read-tree --prefix sub/ --invalid-docflags HEAD',
                   'git pack-objects --index-version 2 --invalid-docflags file',
                   'git version --build-options')
        findings,n=source_lint(doc,self.git,shell_mode='structured')
        self.assertEqual(n,11)
        self.assertEqual([(x['line'],x['flag']) for x in findings],
                         [(3,'--no-ignore-matching-lines'),(4,'--invalid-docflags'),(5,'--invalid-docflags'),(10,'--invalid-docflags'),(11,'--invalid-docflags')])
