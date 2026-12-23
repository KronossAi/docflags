import json, tempfile, subprocess, sys, unittest
from pathlib import Path
from docflags import source_lint
from docflags_shell import command_segments, OPAQUE
from docflags_presets import load_preset
from docflags_migration import migration_lint
from docflags_mcp import lint_markdown_with_presets
ROOT=Path(__file__).resolve().parents[1]

def fenced(*lines):return '```bash\n'+'\n'.join(lines)+'\n```\n'

class QuotedVariableTests(unittest.TestCase):
    def test_pure_opaque_values(self):
        p=load_preset('kubectl-1.35')
        text=fenced('kubectl get pods --namespace "$NS" --typo',
                    'kubectl --namespace="${NS}" get pods --typo',
                    'kubectl get pods --namespace "pre-${NS}" --typo',
                    'kubectl get "$RESOURCE" --typo',
                    'kubectl get pods "--$FLAG" --not-checked',
                    'kubectl get pods $UNQUOTED --not-checked',
                    'kubectl get pods --namespace "$(whoami)" --not-checked',
                    'kubectl get pods --namespace "${NS:-demo}" --not-checked',
                    'kubectl get pods --namespace "$@" --not-checked',
                    'kubectl get pods --namespace "${ARRAY[@]}" --not-checked')
        self.assertEqual(source_lint(text,p,shell_mode='structured'), ([],0))
        items,count=source_lint(text,p,shell_mode='structured',quoted_variables=True)
        self.assertEqual(count,5)
        self.assertEqual([x['line'] for x in items],[2,3,4])
        self.assertNotIn(OPAQUE,json.dumps(items))
    def test_no_expansion_or_evaluation(self):
        self.assertEqual(command_segments('X="$SOME" tool --name="${VALUE}"',quoted_variables=True),[['tool','--name='+OPAQUE]])
        self.assertEqual(command_segments('tool --x="$VAR"; tool --y="$(other)"',quoted_variables=True),[])
        self.assertEqual(command_segments('tool --x="$VAR" > out',quoted_variables=True),[])
        self.assertEqual(command_segments('tool --x="\\$literal"',quoted_variables=True),[['tool','--x=$literal']])
        with self.assertRaises(ValueError):source_lint(fenced('tool'),{},quoted_variables=True)
    def test_version_migration_with_quoted_value(self):
        old=load_preset('kubectl-1.17.17');new=load_preset('kubectl-1.35')
        text=fenced('kubectl run test --image "$IMAGE" --generator=run-pod/v1 --serviceaccount=default')
        r=migration_lint(text,old,new,quoted_variables=True)
        self.assertEqual([x['option'] for x in r['findings']],['--generator','--serviceaccount'])
    def test_mcp_and_audit_mode_guard(self):
        text=fenced('kubectl get pods --namespace "$NS" --typo')
        self.assertEqual(lint_markdown_with_presets(text,['kubectl-1.35'],shell_mode='structured',quoted_variables=True).finding_count,1)
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp)/'sample.md').write_text(text)
            cmd=[sys.executable,str(ROOT/'docflags.py'),'audit','--root',temp,'--preset','kubectl-1.35','--shell-mode','structured','--quoted-variables','--format','json']
            r=subprocess.run(cmd,cwd=temp,capture_output=True,text=True);self.assertEqual(r.returncode,1,r.stderr)
            b=Path(temp)/'baseline.json';b.write_text(r.stdout)
            self.assertTrue(json.loads(r.stdout)['quoted_variables'])
            cmd.remove('--quoted-variables')
            r=subprocess.run(cmd+['--baseline',str(b)],cwd=temp,capture_output=True,text=True);self.assertEqual(r.returncode,2)
            self.assertIn('quoted variable mode differs',r.stderr)
