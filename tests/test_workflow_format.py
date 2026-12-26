import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from docflags_workflows import blocks
from docflags_report import inspect_document
from docflags_presets import load_preset
from docflags_documents import format_for_path
from docflags_onboarding import markdown_files
from docflags_config import select_files

CLI=Path(__file__).parent.parent/'docflags.py'
@unittest.skipUnless(importlib.util.find_spec('yaml'),'optional workflow parser unavailable')
class WorkflowFormatTests(unittest.TestCase):
    def setUp(self):self.specs=load_preset('gh-2.108.0')
    def test_scoped_run_shell_precedence_positions_and_abstention(self):
        doc='''name: Demo
on: push
env:
  run: gh pr list --not-executed
defaults:
  run:
    shell: bash
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/example@v1
        with:
          run: gh pr list --not-code
      - run: gh pr list --bad
      - run: |-
          gh pr list --bad-block
          gh pr list --state open
      - run: "gh pr list --bad-quoted"
      - run: gh pr list --state ${{ inputs.state }}
      - run: >
          gh pr list --folded
  b:
    runs-on: windows-latest
    defaults:
      run:
        shell: cmd
    steps:
      - run: gh pr list --bad-cmd
      - run: gh pr list --bad-pwsh
        shell: pwsh
      - run: gh pr list --bad-custom
        shell: python
'''
        report=inspect_document(doc,self.specs,shell_mode='structured',document_format='github-workflow')
        self.assertEqual([(i['flag_line'],i['flag']) for i in report['findings']],[(15,'--bad'),(17,'--bad-block'),(19,'--bad-quoted'),(29,'--bad-cmd'),(30,'--bad-pwsh')])
        for finding in report['findings']:
            self.assertEqual(doc.splitlines()[finding['flag_line']-1][finding['column']-1:].split()[0].rstrip('"'),finding['flag'])
        self.assertEqual(report['summary'],{'read':9,'checked':6,'uncatalogued':0,'ignored':3,'coverage_percent':66.67})
    def test_yaml_unsafe_constructs_and_unknown_shell(self):
        for doc in ('jobs: {a: &x {steps: [{run: gh pr list --typo}]}, b: *x}', 'jobs: {a: {steps: [{run: !custom gh pr list --typo}]}}', 'jobs: {a: {steps: [{run: gh pr list --typo, run: gh pr list --other}]}}','---\njobs: {}\n---\njobs: {}'):
            report=inspect_document(doc,self.specs,shell_mode='structured',document_format='github-workflow');self.assertEqual(report['findings'],[]);self.assertEqual(report['coverage_diagnostics']['scope_events']['workflow-ambiguous-yaml'],1)
        doc='jobs:\n  a:\n    runs-on: ${{ matrix.os }}\n    steps:\n      - run: gh pr list --unknown\n'
        report=inspect_document(doc,self.specs,shell_mode='structured',document_format='github-workflow');self.assertEqual(report['summary']['ignored'],1);self.assertEqual(report['coverage_diagnostics']['record_reasons'],{'workflow-unverified-shell':1})
    def test_missing_optional_parser_fails_closed(self):
        from unittest.mock import patch
        with patch.dict(sys.modules,{'yaml':None}):
            with self.assertRaisesRegex(ValueError,r'docflags\[workflows\]'):
                list(blocks('jobs: {}'))

    def test_recursive_opt_in_and_explicit_selection(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);d=root/'.github'/'workflows';d.mkdir(parents=True);file=d/'ci.yml';file.write_text('jobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: gh pr list --typo\n');(root/'README.md').write_text('```bash\ngh pr list --state open\n```\n');(root/'.github'/'PRIVATE.md').write_text('```bash\ngh pr list --not-code\n```');(root/'other.yml').write_text(file.read_text())
            self.assertEqual(format_for_path(file),'github-workflow');self.assertEqual([x.name for x in markdown_files([root],True)],['README.md']);self.assertEqual(sorted(x.name for x in markdown_files([root],True,include_formats=['github-workflow'])),['README.md','ci.yml'])
            args=[sys.executable,str(CLI),'audit','--root',work,'--preset','gh-2.108.0','--shell-mode','structured','--include-format','github-workflow','--format','json']
            result=subprocess.run(args,capture_output=True,text=True);self.assertEqual(result.returncode,1,result.stderr);report=json.loads(result.stdout);self.assertEqual(report['summary']['files'],2);self.assertEqual(report['findings'][0]['file'],'.github/workflows/ci.yml')
            config=root/'.docflags.json';config.write_text(json.dumps({'schema':'docflags-project/v1','presets':['gh-2.108.0'],'paths':['.'],'include_formats':['github-workflow'],'shell_mode':'structured'}));self.assertEqual(select_files(config,[str(root)],[str(file)]),[str(file)])
