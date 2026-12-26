"""Task option scope is exact and experiment-dependent options abstain."""
import unittest
from docflags import source_lint
from docflags_presets import load_preset
from docflags_onboarding import merge_presets
from docflags_report import inspect_document,catalog_scope
from docflags_target_audit import audit_target_document
from docflags_migration import used_options
from docflags_help import FlagSpecs

class TaskPresetTests(unittest.TestCase):
    def test_source_pinned_default_and_conditional_scope(self):
        specs=load_preset('task-3.55.0');flags=specs[('task',)];self.assertEqual(len(flags),68)
        self.assertEqual(flags['--force-all'],('--force-all',False))
        self.assertEqual(list(flags.conditional_options),['--force-all'])
        text='```sh\ntask --dry build\ntask build --concurrency 2\ntask --force-all build --unknown\ntask --docflags-task-absent\ntask build -- --docflags-task-absent\n```\n'
        report=inspect_document(text,specs,shell_mode='structured');self.assertEqual(report['summary']['checked'],5)
        self.assertEqual([x['flag'] for x in report['findings']],['--docflags-task-absent'])
        outcomes=report['coverage_diagnostics']['check_outcomes'];self.assertEqual(outcomes['conditional-option-unverified'],1)
        report=audit_target_document('<!-- docflags:target task=3.55.0 -->\n'+text)
        self.assertEqual(report['summary']['checked'],5);self.assertEqual(report['check_outcomes']['conditional-option-unverified'],1)
        self.assertEqual({x['preset'] for x in report['findings']},{'task-3.55.0'})
        # Even a literal-looking environment assignment is not enough to prove
        # Task's config precedence. Do not silently validate conditional flags.
        for mode,body in [('structured','TASK_X_GENTLE_FORCE=1 task --force-all build'),('usage','task [--force-all] [task]')]:
            seen=[];findings,n=source_lint('```sh\n'+body+'\n```',specs,shell_mode=mode,on_check_status=lambda _,reason:seen.append(reason))
            self.assertEqual((n,findings,seen),(1,[],['conditional-option-unverified']))
        digest=catalog_scope(specs,'structured')['digest'];del flags.conditional_options
        self.assertNotEqual(catalog_scope(specs,'structured')['digest'],digest)
        merged=merge_presets(['task-3.55.0','kind-0.33.0'],load_preset)
        self.assertEqual(list(used_options(['task','--force-all','--dry'],('task',),merged[('task',)],True)),[])

if __name__=='__main__':unittest.main()
