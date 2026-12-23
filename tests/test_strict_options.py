import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from unittest.mock import patch
from docflags import command_records, source_lint
from docflags_mcp import lint_markdown_with_presets
from docflags_presets import load_preset
from docflags_report import audit_files, catalog_scope

ROOT=Path(__file__).resolve().parents[1]

def fenced(*lines):
    return '```bash\n'+'\n'.join(lines)+'\n```\n'

class StrictOptionsTests(unittest.TestCase):
    def test_strict_is_opt_in_and_does_not_guess_arity(self):
        specs=load_preset('kubectl-1.35')
        text=fenced('kubectl get pods --output', 'kubectl get pods -o',
                    'kubectl get pods -Ao', 'kubectl get pods --output=',
                    'kubectl get pods --output --', 'kubectl get pods --output -foo',
                    'kubectl get pods -Z', 'kubectl get pods -1',
                    'kubectl get pods -Zx', 'kubectl exec pod -- cat -Z')
        self.assertEqual(source_lint(text,specs,shell_mode='structured')[0],[])
        findings,count=source_lint(text,specs,shell_mode='structured',strict_options=True)
        self.assertEqual(count,10)
        self.assertEqual([(i['line'],i['kind'],i['flag']) for i in findings],[(2,'missing-option-value','--output'),(3,'missing-option-value','-o'),(4,'missing-option-value','-o'),(8,'unknown-short-option','-Z')])

    def test_no_payload_or_optional_value_false_positive(self):
        specs=load_preset('docker-27.5.1')
        text=fenced('docker run --rm image -Z','docker run --rm image --env', 'docker ps --all')
        self.assertEqual(source_lint(text,specs,shell_mode='structured',strict_options=True)[0],[])

    def test_mcp_strict_options(self):
        r=lint_markdown_with_presets(fenced('kubectl get pods --output'),['kubectl-1.35'],strict_options=True)
        self.assertEqual(r.finding_count,1)
        self.assertEqual(r.findings[0].kind,'missing-option-value')

    def test_audit_parse_once_and_baseline_rule_mode(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'sample.md';path.write_text(fenced('kubectl get pods --output','kubectl get pods -Z','kubectl get pods --bad'))
            spec=load_preset('kubectl-1.35')
            calls=0
            def counting(*a,**kw):
                nonlocal calls
                calls+=1
                yield from command_records(*a,**kw)
            report=audit_files([path],Path(temp),spec,source_lint,counting,Counter(),'structured',catalog_scope(spec,'structured'),True)
            self.assertEqual(calls,1)
            self.assertEqual(report['summary']['checked'],3)
            self.assertEqual(report['summary']['findings'],3)
            cmd=[sys.executable,str(ROOT/'docflags.py'),'audit','--preset','kubectl-1.35','--root',temp,'--strict-options','--shell-mode','structured']
            r=subprocess.run(cmd+['--format','sarif'],capture_output=True,text=True,cwd=temp)
            self.assertEqual(r.returncode,1,r.stderr)
            sarif=json.loads(r.stdout)['runs'][0]
            self.assertEqual([x['ruleId'] for x in sarif['results']],['docflags/missing-option-value','docflags/unknown-short-option','docflags/unknown-cli-option'])
            self.assertTrue(all(sarif['tool']['driver']['rules'][x['ruleIndex']]['id']==x['ruleId'] for x in sarif['results']))
            r=subprocess.run(cmd+['--format','json'],capture_output=True,text=True,cwd=temp)
            baseline=Path(temp)/'baseline.json';baseline.write_text(r.stdout)
            r=subprocess.run(cmd+['--baseline',str(baseline),'--format','json'],capture_output=True,text=True,cwd=temp)
            self.assertEqual(r.returncode,0,r.stderr)
            cmd.remove('--strict-options')
            r=subprocess.run(cmd+['--baseline',str(baseline),'--format','json'],capture_output=True,text=True,cwd=temp)
            self.assertEqual(r.returncode,2)
            self.assertIn('strict option mode differs',r.stderr)

    def test_action_strict_input_real(self):
        import os
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'sample.md';p.write_text(fenced('kubectl get pods --output'))
            env={**os.environ,'DOCFLAGS_ACTION':str(ROOT),'DOCFLAGS_CATALOG':'','DOCFLAGS_PRESET':'kubectl-1.35','DOCFLAGS_FILES':'sample.md','DOCFLAGS_STRICT_OPTIONS':'true','DOCFLAGS_REQUIRE_MATCH':'true','DOCFLAGS_SHELL_MODE':'structured'}
            run=subprocess.run(['bash',str(ROOT/'action.sh')],cwd=temp,env=env,capture_output=True,text=True)
            self.assertEqual(run.returncode,1,run.stderr)
            self.assertIn('missing value for --output',run.stdout)
            env['DOCFLAGS_REPORT_FORMAT']='sarif';env['DOCFLAGS_REPORT_PATH']='report.sarif'
            run=subprocess.run(['bash',str(ROOT/'action.sh')],cwd=temp,env=env,capture_output=True,text=True)
            self.assertEqual(run.returncode,1,run.stderr)
            self.assertEqual(json.loads((Path(temp)/'report.sarif').read_text())['runs'][0]['results'][0]['ruleId'],'docflags/missing-option-value')
