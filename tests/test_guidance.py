import unittest
from docflags import source_lint, finding_message
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from docflags_mcp import lint_markdown_with_presets

def fenced(*lines):return '```bash\n'+'\n'.join(lines)+'\n```\n'

class GuidanceTests(unittest.TestCase):
    def test_guidance_is_owner_and_command_scoped(self):
        catalog=merge_presets(['helm-3.17.3','gh-2.108.0','kubectl-1.35','ripgrep-15.2.0'],load_preset)
        text=fenced('helm install chart --name old','gh pr list --reviewer Alice','gh run watch --workflow build','gh run view --workflow CI','kubectl run test --generator=run-pod/v1','kubectl run test --serviceaccount=default','rg --print0 x','gh pr view --reviewer Alice')
        findings,count=source_lint(text,catalog,shell_mode='structured')
        self.assertEqual(count,8)
        self.assertEqual(len(findings),8)
        self.assertTrue(all(x.get('reference','').startswith('https://') and x.get('guidance') and x['suggestion'] is None for x in findings[:7]))
        self.assertNotIn('guidance',findings[-1]);self.assertIn('RUN_ID',finding_message(findings[2]))
        custom={('helm','install'):{'--namespace':('--namespace',True)}}
        own,_=source_lint(fenced('helm install chart --name old'),custom)
        self.assertNotIn('guidance',own[0])
        old,_=source_lint(fenced('kubectl run test --generator=run-pod/v1'),load_preset('kubectl-1.17.17'))
        self.assertEqual(old,[])
    def test_hidden_deprecated_gh_flags_are_not_unknown(self):
        catalog=load_preset('gh-2.108.0')
        self.assertEqual(source_lint(fenced('gh repo list --public','gh repo list --private'),catalog),([],2))
        self.assertEqual(catalog[('gh','repo','list')]['--public'],('--public',False))
    def test_no_invented_equals_false_in_non_cobra(self):
        findings,_=source_lint(fenced('pip install --no-dry-run pkg'),load_preset('pip-26.3'))
        self.assertIsNone(findings[0]['suggestion'])
    def test_mcp_exposes_review_guidance(self):
        r=lint_markdown_with_presets(fenced('gh pr list --reviewer alice'),['gh-2.108.0'])
        self.assertIn('review-requested',r.findings[0].guidance)
        self.assertIn('/v2.108.0/',r.findings[0].reference)
