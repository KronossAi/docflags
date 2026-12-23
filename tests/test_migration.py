import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from docflags import parse_help, source_lint
from docflags_migration import compare_catalogs, migration_lint
from docflags_presets import load_preset
from docflags_onboarding import merge_presets
from docflags_report import catalog_scope

CLI = Path(__file__).resolve().parents[1] / 'docflags.py'

def fenced(*lines):
    return '```bash\n'+'\n'.join(lines)+'\n```\n'

class VersionMigrationTests(unittest.TestCase):
    def test_native_older_help_inline_defaults(self):
        flags=parse_help("Options:\n  --active=false: text\n  --mode='false': other\n  --url='http://a: b': docs\n  -p, --port=80: port\n", 'kubectl')
        self.assertEqual(flags['--active'],('--active',False))
        self.assertEqual(flags['--mode'],('--mode',True))
        self.assertEqual(flags['--url'],('--url',True))
        self.assertEqual(flags['-p'],('--port',True))

    def test_real_kubectl_migration(self):
        old=load_preset('kubectl-1.17.17');new=load_preset('kubectl-1.35')
        report=compare_catalogs(old,new)
        self.assertEqual(len(report['shared_commands']),30)
        self.assertEqual(report['source_only_coverage'],[])
        text=fenced('kubectl run test --image=busybox --generator=run-pod/v1 --serviceaccount=default',
                    'kubectl -n kube-system get pods --output=name',
                    'kubectl run test --image=busybox --unknown-first --generator=run-pod/v1',
                    'kubectl exec test -- cat --generator=x')
        result=migration_lint(text,old,new)
        self.assertEqual(result['summary']['shared_matched'],4)
        self.assertEqual([(x['line'], x['option']) for x in result['findings']],[(2,'--generator'),(2,'--serviceaccount')])

    def test_diff_distinguishes_coverage_gaps_and_changed_semantics(self):
        old={('tool','one'):{'--x':('--x',False),'-a':('--alpha',True),'--gone':('--gone',True)},
             ('tool','only-old'):{'--x':('--x',True)}}
        new={('tool','one'):{'--x':('--x',True),'-a':('--another',True),'--new':('--new',False)},
             ('tool','only-new'):{'--x':('--x',True)}}
        diff=compare_catalogs(old,new)
        self.assertEqual(diff['source_only_coverage'],['tool only-old'])
        self.assertEqual(diff['target_only_coverage'],['tool only-new'])
        self.assertEqual(diff['change_counts'],{'added':1,'arity-changed':1,'canonical-changed':1,'missing-in-target':1})
        result=migration_lint(fenced('tool one --x -avalue --gone=something','tool only-old --x val'),old,new)
        self.assertEqual(result['summary']['source_only_matched'],1)
        self.assertEqual([x['option'] for x in result['findings']],['--x','-a','--gone'])

    def test_payload_and_unknown_flags_not_guessed(self):
        old={('docker','run'):{'--rm':('--rm',False),'--old':('--old',False)}}
        new={('docker','run'):{'--rm':('--rm',False)}}
        result=migration_lint(fenced('docker run --rm image --old','docker run --old image',
                                    'docker run --unknown value --old image'),old,new)
        self.assertEqual([x['line'] for x in result['findings']],[3])

    def test_cli_migrate_gate(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'sample.md';path.write_text(fenced('kubectl run test --image=busybox --generator=run-pod/v1 --serviceaccount=abc'))
            args=[sys.executable,str(CLI),'migrate','--from-preset','kubectl-1.17.17','--to-preset','kubectl-1.35','--root',temp,'--format','json','--require-match']
            proc=subprocess.run(args,capture_output=True,text=True,cwd=temp)
            self.assertEqual(proc.returncode,1,proc.stderr)
            self.assertEqual(json.loads(proc.stdout)['summary']['missing_options'],2)
            path.write_text(fenced('kubectl run test --image=busybox'))
            proc=subprocess.run(args,capture_output=True,text=True,cwd=temp)
            self.assertEqual(proc.returncode,0,proc.stderr)
            path.write_text(fenced('echo nothing'))
            proc=subprocess.run(args,capture_output=True,text=True,cwd=temp)
            self.assertEqual(proc.returncode,2)

class GlobalRouting(unittest.TestCase):
    def test_explicit_parent_options_and_payload(self):
        specs=merge_presets(['kubectl-1.35','helm-3.17.3','gh-2.108.0'],load_preset)
        text=fenced('kubectl -n demo get pods --typo','kubectl --context=x rollout -n demo status deployment/foo --typo',
                    'helm --namespace demo upgrade name chart --typo','gh pr -R demo/test list --typo',
                    'gh -R demo/test pr list --typo','kubectl --fake value get pods --typo',
                    'kubectl --namespace --context=x get pods --typo', 'kubectl --namespace=x exec foo -- cat --typo',
                    'kubectl -ndemo get pods --typo','kubectl get pods --typo', 'helm -n demo list --all')
        results,n=source_lint(text,specs,shell_mode='structured')
        self.assertEqual(n,8)
        self.assertEqual([i['line'] for i in results],[2,3,4,5,10,11])
        self.assertEqual(source_lint(text,specs,shell_mode='conservative')[1],1)
    def test_structured_baseline_binds_routes(self):
        spec=load_preset('kubectl-1.35')
        self.assertNotEqual(catalog_scope(spec,'structured')['digest'],catalog_scope(dict(spec),'structured')['digest'])
        self.assertEqual(catalog_scope(spec)['digest'],catalog_scope(dict(spec))['digest'])
