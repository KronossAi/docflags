import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset
from docflags_mcp import lint_markdown_with_presets
from docflags_git_forward_presets import GIT_FORWARD_PRESET,GIT_STASH_SHOW_REQUIRED_ATTACHED


def fenced(*lines):return '```bash\n'+'\n'.join(lines)+'\n```\n'


class GitForwardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=json.loads((Path(__file__).parent.parent/'fixtures/presets/git-forward-provenance.json').read_text())
        cls.git=load_preset('git-2.56.1')

    def test_inventory_and_command_specific_scope(self):
        self.assertEqual(self.proof['counts'],{'git rev-list':225,'git stash list':266,'git stash show':251,'git reflog show':266,'git reflog':266})
        self.assertEqual(sum(self.proof['counts'].values()),1274)
        for command,count in self.proof['counts'].items():self.assertEqual(len(self.git[tuple(command.split())]),count)
        log=self.git[('git','log')]
        for command in [('git','reflog'),('git','reflog','show'),('git','stash','list')]:self.assertEqual(self.git[command],log)
        rev=self.git[('git','rev-list')]
        for name,value in self.proof['rev_list_probes'].items():
            self.assertEqual(name in rev, bool(value.get('accepted') or value.get('source_context')),name)
        for flag in ('--missing','--missing-only','--disk-usage','--exclude-promisor-objects','--graph-indent','--no-graph-indent','--help-all'):
            self.assertIn(flag,rev)
        for flag in ('--stat','--patch','--notes','--source','--no-index','--no-ignore-matching-lines'):
            self.assertNotIn(flag,rev)
        show=self.git[('git','stash','show')]
        self.assertEqual(show['-u'],('--include-untracked',False))
        self.assertIn('--only-untracked',show)
        self.assertEqual(show['--diff-filter'],('--diff-filter',False))
        self.assertNotIn('--default',show)
        self.assertNotIn('--no-index',show)
        self.assertIn('--diff-filter',GIT_STASH_SHOW_REQUIRED_ATTACHED)
        self.assertIn('-G',GIT_STASH_SHOW_REQUIRED_ATTACHED)
        self.assertNotIn('-M',GIT_STASH_SHOW_REQUIRED_ATTACHED)

    def test_every_prefix_detects_unknown(self):
        lines=sorted(GIT_FORWARD_PRESET['commands'])
        findings,count=source_lint(fenced(*(name+' --docflags-sentinel-unknown' for name in lines)),self.git,shell_mode='structured')
        self.assertEqual(count,len(lines))
        self.assertEqual([x['line'] for x in findings],list(range(2,len(lines)+2)))

    def test_forwarded_flags_counts_reflog_parent_and_negation_bug(self):
        doc=fenced('git rev-list -5 --count --docflags-unknown HEAD',
                   'git rev-list --objects --filter=blob:none --missing=print HEAD',
                   'git rev-list --graph --graph-indent HEAD',
                   'git rev-list --stat HEAD',
                   'git stash list -n1 --format=%gd',
                   'git stash show -M90% --patch stash@{0}',
                   'git stash show -Gexample --name-only --docflags-unknown',
                   'git stash show --only-untracked --name-only',
                   'git reflog show --format=%gs -1',
                   'git -C repo reflog --date=iso -1',
                   'git reflog delete --rewrite HEAD@{1}',
                   'git log --no-ignore-matching-lines HEAD',
                   'git diff --no-index --no-ignore-matching-lines a b',
                   'git stash show --no-ignore-matching-lines',
                   'git rev-list --notes HEAD')
        findings,count=source_lint(doc,self.git,shell_mode='structured')
        self.assertEqual(count,15)
        self.assertEqual([(x['line'],x['flag']) for x in findings],[(2,'--docflags-unknown'),(5,'--stat'),(8,'--docflags-unknown'),(13,'--no-ignore-matching-lines'),(14,'--no-ignore-matching-lines'),(15,'--no-ignore-matching-lines'),(16,'--notes')])
        for f in findings[3:6]:
            self.assertIn('aborts',f['guidance']);self.assertIsNone(f['suggestion'])
        self.assertIn('rejects',findings[-1]['guidance'])

    def test_strict_attached_values_and_mcp(self):
        doc=fenced('git stash show --diff-filter M',
                   'git stash show --diff-filter=M',
                   'git stash show -G pattern',
                   'git stash show -Gpattern',
                   'git stash show --format=short --color',
                   'git stash show --only-untracked',
                   'git stash list --grep first',
                   'git log --grep first',
                   'git stash show --max-count=1')
        self.assertEqual(source_lint(doc,self.git,shell_mode='structured'),([],9))
        findings,count=source_lint(doc,self.git,shell_mode='structured',strict_options=True)
        self.assertEqual(count,9)
        self.assertEqual([(x['line'],x['flag'],x['kind']) for x in findings],[(2,'--diff-filter','missing-option-value'),(4,'-G','missing-option-value')])
        self.assertIn('--diff-filter=VALUE',findings[0]['guidance'])
        self.assertIn('-GVALUE',findings[1]['guidance'])
        report=lint_markdown_with_presets(fenced('git stash show --diff-filter M'),['git-2.56.1'],shell_mode='structured',strict_options=True)
        self.assertEqual(report.finding_count,1)
        self.assertEqual(report.findings[0].kind,'missing-option-value')
        self.assertIn('separate word',report.findings[0].guidance)

if __name__=='__main__':unittest.main()
