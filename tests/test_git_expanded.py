import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset
from docflags_git_expanded_presets import GIT_EXPANDED


def fenced(*lines):
    return '```bash\n'+'\n'.join(lines)+'\n```\n'


class GitExpandedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=json.loads((Path(__file__).parent.parent/'fixtures/presets/git-expanded-provenance.json').read_text())
        cls.git=load_preset('git-2.56.1')

    def test_inventory_and_independent_declarations(self):
        self.assertEqual(len(self.git),152)
        self.assertEqual(len(GIT_EXPANDED['commands']),113)
        self.assertEqual(sum(map(len,self.git.values())),3178)
        for command, item in self.proof['commands'].items():
            flags=self.git[tuple(command.split())]
            self.assertEqual(len(flags),item['option_spellings'])
            for decl in item['declarations']:
                for name,spec in decl['spellings'].items():
                    self.assertEqual(flags[name],tuple(spec),(command,name))
        self.assertEqual(self.git[('git','remote','rm')],self.git[('git','remote','remove')])
        for command in ('git log','git diff','git stash list','git stash show','git update-index','git reflog show','git bisect start','git backfill'):
            self.assertNotIn(tuple(command.split()),self.git)
        self.assertEqual(self.git[('git','cat-file')]['--path'],('--path',True))
        self.assertEqual(self.git[('git','cat-file')]['--batch'],('--batch',False))
        self.assertEqual(self.git[('git','commit-graph','write')]['--max-new-filters'],('--max-new-filters',True))
        self.assertEqual(self.git[('git','write-tree')]['--prefix'],('--prefix',True))

    def test_every_new_prefix_detects_invalid_flag(self):
        names=sorted(GIT_EXPANDED['commands'])
        findings,count=source_lint(fenced(*(x+' --docflags-sentinel-unknown' for x in names)),self.git,shell_mode='structured')
        self.assertEqual(count,len(names))
        self.assertEqual([x['line'] for x in findings],list(range(2,len(names)+2)))
        self.assertTrue(all(x['flag']=='--docflags-sentinel-unknown' for x in findings))

    def test_parent_options_and_forwarded_arguments(self):
        doc=fenced('git -C repo remote -v get-url --all upstream',
                   'git remote --no-verbose add --fetch origin example',
                   'git notes --ref refs/notes/test add --message sample --not-real',
                   'git notes add --ref wrong',
                   'git remote get-url --verbose origin',
                   'git commit-graph --object-dir .git/objects write --changed-paths',
                   'git multi-pack-index --no-progress verify',
                   'git config get --global --show-origin user.name',
                   'git cat-file --batch --not-real',
                   'git cat-file --path relative --not-real',
                   'git bundle create --version 3 file.bundle --all --not-a-bundle-flag',
                   'git ls-remote --heads origin --literal-pattern',
                   'git merge-tree --write-tree branch1 branch2 --payload',
                   'git stash save --keep-index sample',
                   'git sparse-checkout add --skip-checks path',
                   'git log --oneline --not-real')
        findings,count=source_lint(doc,self.git,shell_mode='structured')
        self.assertEqual(count,15)
        self.assertEqual([(x['line'],x['flag']) for x in findings],[(4,'--not-real'),(5,'--ref'),(6,'--verbose'),(10,'--not-real'),(11,'--not-real')])

if __name__=='__main__':
    unittest.main()
