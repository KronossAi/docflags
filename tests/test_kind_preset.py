"""Version-specific kind scope; no cluster or Docker interaction."""
import unittest
from docflags import source_lint
from docflags_presets import load_preset
from docflags_target_audit import audit_target_document
from docflags_version_targets import EXACT_PRESETS

class KindPresetTests(unittest.TestCase):
    def test_exact_native_scope_and_inherited_routes(self):
        flags=load_preset('kind-0.33.0');self.assertEqual(len(flags),17);self.assertEqual(sum(map(len,flags.values())),138)
        self.assertEqual(EXACT_PRESETS['kind']['0.33.0'],'kind-0.33.0')
        for key in flags:
            self.assertEqual(flags[key]['--verbosity'],('--verbosity',True));self.assertNotIn('--version',flags[key])
        text='```sh\nkind --verbosity 2 create cluster --config file.yaml\nkind get -q nodes --all-clusters\nkind load docker-image image:tag --name demo\nkind create cluster --docflags-kind-absent\nkind get clusters --name demo\nkind create cluster --version\nkind help create cluster --config file.yaml\nkind create unknown --bogus\nkind --unsupported create cluster\n```\n'
        findings,count=source_lint(text,flags,shell_mode='structured');self.assertEqual(count,7)
        self.assertEqual([x['flag'] for x in findings],['--docflags-kind-absent','--name','--version','--config'])
        report=audit_target_document('<!-- docflags:target kind=0.33.0 -->\n'+text)
        self.assertEqual(report['summary']['checked'],7);self.assertEqual(report['summary']['findings'],4)
        self.assertEqual({x['preset'] for x in report['findings']},{'kind-0.33.0'})

if __name__=='__main__':unittest.main()
