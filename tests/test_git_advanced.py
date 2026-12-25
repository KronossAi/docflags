import json
from pathlib import Path
import unittest
from docflags import source_lint
from docflags_presets import load_preset


def fenced(*lines):
    return '```bash\n'+'\n'.join(lines)+'\n```\n'


class GitAdvancedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof=json.loads((Path(__file__).parent.parent/'fixtures/presets/git-advanced-provenance.json').read_text())
        cls.git=load_preset('git-2.56.1')

    def test_inventory(self):
        for command,n in self.proof['counts'].items():
            self.assertEqual(len(self.git[tuple(command.split())]),n)
        self.assertEqual(sum(self.proof['counts'].values()),72)
        self.assertEqual(self.git[('git','update-index')]['--cacheinfo'],('--cacheinfo',True))
        self.assertEqual(self.git[('git','update-index')]['--chmod'],('--chmod',True))
        self.assertEqual(self.git[('git','bisect','start')]['--term-old'],('--term-old',True))
        self.assertEqual(self.git[('git','bisect','terms')]['--term-old'],('--term-old',False))

    def test_bisect_scopes(self):
        doc=fenced('git bisect start --no-checkout --term-good ready --term-new=broken HEAD',
                   'git bisect start --first-par',
                   'git bisect terms --term-old',
                   'git bisect terms --term-ol',
                   'git bisect run --reset-when-found=found ./check.sh --child-option',
                   'git bisect run ./check.sh --reset-when-found --child-option',
                   'git -C repo bisect start --docflags-unknown',
                   'git bisect --not-real',
                   'git bisect visualize --some-log-flag',
                   'git bisect custom-state HEAD')
        findings,n=source_lint(doc,self.git,shell_mode='structured')
        self.assertEqual(n,8)
        self.assertEqual([(x['line'],x['flag']) for x in findings],
                         [(3,'--first-par'),(5,'--term-ol'),(8,'--docflags-unknown'),(9,'--not-real')])

    def test_update_index_callback_boundaries(self):
        oid='a'*40
        doc=fenced('git update-index --cacheinfo 100644,'+oid+',file --bad-option',
                   'git update-index --cacheinfo 100644 '+oid+' file --bad-option',
                   'git update-index file --bad-option',
                   'git update-index --cacheinfo 100644',
                   'git update-index --cacheinfo=100644,'+oid+',file',
                   'git update-index --unresolve --path-like',
                   'git update-index -g --path-like',
                   'git update-index --stdin --not-a-path',
                   'git update-index --chmod=+x file',
                   'git update-index --cacheinfo opaque --not-really-an-option')
        findings,n=source_lint(doc,self.git,shell_mode='structured',strict_options=True)
        self.assertEqual(n,10)
        self.assertEqual([(x['line'],x['flag'],x.get('kind')) for x in findings],
                         [(2,'--bad-option',None),(3,'--bad-option',None),(4,'--bad-option',None),
                          (5,'--cacheinfo','missing-option-value'),(6,'--cacheinfo','missing-option-value')])
