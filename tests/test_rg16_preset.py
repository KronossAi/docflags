"""Exact ripgrep 16 release spelling coverage remains separate from 15.2."""
import unittest
from docflags import source_lint
from docflags_presets import load_preset
from docflags_version_targets import EXACT_PRESETS
from docflags_target_audit import audit_target_document

class Ripgrep16Tests(unittest.TestCase):
    def test_exact_native_version_difference_and_target_routing(self):
        old=load_preset('ripgrep-15.2.0');new=load_preset('ripgrep-16.0.0');a,b=old[('rg',)],new[('rg',)]
        self.assertEqual(len(a),189);self.assertEqual(len(b),194);self.assertEqual({k:b[k] for k in a},a)
        self.assertEqual(set(b)-set(a),{'--glob-not','-G','--in','--in0','--max-bytes'})
        self.assertEqual(EXACT_PRESETS['ripgrep']['16.0.0'],'ripgrep-16.0.0')
        commands=['rg --glob-not "*.tmp" needle .','rg -G "*.tmp" needle .','rg --in paths.txt needle','rg --in0 paths0.txt needle','rg --max-bytes 1000 needle .']
        body='```sh\n'+'\n'.join(commands)+'\n```\n'
        self.assertEqual(source_lint(body,new,shell_mode='structured',strict_options=True),([],5))
        bad,n=source_lint(body,old,shell_mode='structured',strict_options=True);self.assertEqual(n,5);self.assertEqual([x['flag'] for x in bad],['--glob-not','-G','--in','--in0','--max-bytes'])
        r=audit_target_document('<!-- docflags:target ripgrep=15.2.0 -->\n'+body+'<!-- docflags:target ripgrep=16.0.0 -->\n'+body,strict_options=True)
        self.assertEqual(r['summary']['checked'],10);self.assertEqual({x['preset'] for x in r['findings']},{'ripgrep-15.2.0'});self.assertEqual(len(r['findings']),5)
        self.assertEqual(source_lint('```sh\nrg --docflags-rg16-absent needle .\n```',new,shell_mode='structured')[0][0]['flag'],'--docflags-rg16-absent')

if __name__=='__main__':unittest.main()
