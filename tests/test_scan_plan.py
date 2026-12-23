import unittest
from docflags import command_records, compile_scan, source_lint
from docflags_presets import load_preset
from docflags_onboarding import merge_presets

class ScanPlanTests(unittest.TestCase):
    def test_batch_equals_per_file_and_rejects_mismatched_policy(self):
        catalog=merge_presets(['terraform-1.11.4','pip-26.3','gh-2.108.0','kubectl-1.35'],load_preset)
        docs=['```bash\nterraform -chdir=folder plan -nope\npython -m pip --quiet install --no-deps package\n```',
              '```bash\nunknown command --anything\ngh -R owner/repo pr list --reviewers\nkubectl -n default get pod --bogus\n```']
        for mode in ('structured','conservative'):
            plan=compile_scan(catalog,mode)
            for doc in docs:
                self.assertEqual(source_lint(doc,catalog,shell_mode=mode),source_lint(doc,catalog,shell_mode=mode,scan_plan=plan))
                self.assertEqual(list(command_records(doc,catalog,shell_mode=mode)),list(command_records(doc,catalog,shell_mode=mode,scan_plan=plan)))
            with self.assertRaisesRegex(ValueError,'scan plan'):
                source_lint(docs[0],load_preset('terraform-1.11.4'),shell_mode=mode,scan_plan=plan)
            with self.assertRaisesRegex(ValueError,'scan plan'):
                source_lint(docs[0],catalog,shell_mode='conservative' if mode=='structured' else 'structured',scan_plan=plan)
