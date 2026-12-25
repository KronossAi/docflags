import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset
from docflags_git_revision_presets import GIT_REVISION_NO_INDEX,GIT_REVISION_SHORT_OPTIONAL


def fenced(*lines):
    return '```bash\n'+'\n'.join(lines)+'\n```\n'


class GitRevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=json.loads((Path(__file__).parent.parent/'fixtures/presets/git-revision-provenance.json').read_text())
        cls.git=load_preset('git-2.56.1')

    def test_exact_registry_and_arity(self):
        self.assertEqual(self.proof['counts'],{'git diff':257,'git log':266,'git show':266})
        for name,count in self.proof['counts'].items():
            flags=self.git[tuple(name.split())]
            self.assertEqual(len(flags),count)
            self.assertNotIn('--exclude-promisor-objects',flags)
            for decl in self.proof['diff_table_declarations']:
                for spelling,spec in decl['spellings'].items():
                    if spelling in self.proof['excluded_broken'] or (spelling=='--no-index' and name!='git diff'):continue
                    self.assertEqual(flags[spelling],tuple(spec),(name,spelling))
            for spelling,spec in self.proof['manual_revision_specs'].items():
                self.assertEqual(flags[spelling],tuple(spec),(name,spelling))
        self.assertEqual(self.git[('git','log')]['-n'],('--max-count',True))
        self.assertEqual(self.git[('git','log')]['--format'],('--format',False))
        self.assertEqual(self.git[('git','log')]['--max-count-oldest'],('--max-count-oldest',False))
        self.assertEqual(self.git[('git','log')]['--diff-filter'],('--diff-filter',True))
        self.assertEqual(self.git[('git','log')]['-M'],('--find-renames',False))
        self.assertEqual(GIT_REVISION_SHORT_OPTIONAL,['-B','-C','-M','-U','-X'])
        self.assertIn('--no-index',GIT_REVISION_NO_INDEX)
        self.assertNotIn('--author',GIT_REVISION_NO_INDEX)
        self.assertNotIn('--cached',GIT_REVISION_NO_INDEX)

    def test_detects_flags_after_numeric_and_attached_options(self):
        doc=fenced('git log -5 --oneline --docflags-unknown',
                   'git log -n5 --docflags-unknown',
                   'git show -M90% --docflags-unknown',
                   'git diff -pU3 --docflags-unknown',
                   'git diff -B20/60 --docflags-unknown',
                   'git log --author Alice --since yesterday --pretty=format:%s --graph',
                   'git -C repo show --color=always --stat --format=short HEAD',
                   'git diff --staged --name-status',
                   'git diff --diff-filter M --max-depth 2 HEAD~1 HEAD',
                   'git log --max-count-oldest=1 --docflags-unknown',
                   'git log --format=oneline --docflags-unknown')
        findings,count=source_lint(doc,self.git,shell_mode='structured')
        self.assertEqual(count,11)
        self.assertEqual([(x['line'],x['flag']) for x in findings],[(2,'--docflags-unknown'),(3,'--docflags-unknown'),(4,'--docflags-unknown'),(5,'--docflags-unknown'),(6,'--docflags-unknown'),(11,'--docflags-unknown'),(12,'--docflags-unknown')])

    def test_explicit_no_index_and_end_of_options(self):
        doc=fenced('git diff --no-index --author Alice file1 file2',
                   'git diff --quiet --no-index --cached file1 file2',
                   'git diff --no-index --color=never -U3 file1 file2',
                   'git diff --no-index --help-all',
                   'git diff --help-all',
                   'git log --no-index',
                   'git log --end-of-options --literal-ref',
                   'git show --format=short --end-of-options --literal-ref',
                   'git log --all -- --literal-file')
        findings,count=source_lint(doc,self.git,shell_mode='structured')
        self.assertEqual(count,9)
        self.assertEqual([(x['line'],x['flag']) for x in findings],[(2,'--author'),(3,'--cached'),(6,'--help-all'),(7,'--no-index')])

    def test_literal_revision_syntax_without_expansion(self):
        from docflags_shell import command_segments
        lines = ['git log HEAD~1..HEAD~2 --docflags-unknown', 'git show HEAD^{tree} --docflags-unknown',
                 'git log @{upstream} --docflags-unknown', 'git log HEAD@{2}~1 --docflags-unknown']
        findings,count=source_lint(fenced(*lines),self.git,shell_mode='structured')
        self.assertEqual(count,4)
        self.assertEqual([x['line'] for x in findings],[2,3,4,5])
        for item in ('git log ~/repo','git log branch{a,b}','other HEAD~1','git log --path=~',
                     'git log HEAD~foo','git log HEAD@{1,2}','git log HEAD^{bad}','git log HEAD~1*'):
            self.assertEqual(command_segments(item),[],item)

    def test_custom_catalogs_do_not_inherit_special_behavior(self):
        custom={('git','log'):{'--oneline':('--oneline',False)}}
        findings,count=source_lint(fenced('git log --end-of-options --literal-ref'),custom,shell_mode='structured')
        self.assertEqual(count,1)
        self.assertEqual([x['flag'] for x in findings],['--end-of-options'])
        findings,count=source_lint(fenced('git log [--oneline] [--not-real]'),self.git,shell_mode='usage')
        self.assertEqual(count,1)
        self.assertEqual([x['flag'] for x in findings],['--not-real'])

if __name__=='__main__':unittest.main()
