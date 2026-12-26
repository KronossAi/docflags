import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from docflags import source_lint
from docflags_dockerfile import records,exec_tokens
from docflags_presets import load_preset
from docflags_report import inspect_document
from docflags_documents import format_for_path
from docflags_onboarding import markdown_files

CLI=Path(__file__).parent.parent/'docflags.py'
class DockerfileFormatTests(unittest.TestCase):
    def setUp(self):self.specs=load_preset('gh-2.108.0')
    def test_literal_runs_locations_frontend_flags_heredoc_and_stage_reset(self):
        doc='''FROM alpine
RUN gh pr list --unknown-shell
SHELL ["/bin/sh","-c"]
RUN gh pr list \\
  --bad
RUN ["gh","pr","list","--bad-json"]
RUN --mount=type=cache,target=/tmp gh pr list --bad-mount
RUN --mount=$DYNAMIC gh pr list --not-checked
RUN <<EOF
RUN gh pr list --not-code
EOF
RUN gh pr list --after
FROM other
RUN gh pr list --inherited-not-proven
# docflags:shell=sh
RUN gh pr list --declared
SHELL ["custom","-c"]
# docflags:shell=sh
RUN gh pr list --not-overridden
CMD ["gh","pr","list","--not-command"]
'''
        report=inspect_document(doc,self.specs,shell_mode='structured',document_format='dockerfile')
        self.assertEqual([(x['flag_line'],x['flag']) for x in report['findings']],[(5,'--bad'),(6,'--bad-json'),(7,'--bad-mount'),(12,'--after'),(16,'--declared')])
        self.assertEqual(report['summary'],{'read':10,'checked':5,'uncatalogued':0,'ignored':5,'coverage_percent':50.0})
        reasons=report['coverage_diagnostics']['record_reasons'];self.assertEqual(reasons,{'dockerfile-frontend-flags':1,'dockerfile-heredoc':1,'dockerfile-unverified-shell':3})
        self.assertEqual([x['column'] for x in report['findings']][:3],[3,24,47])
        self.assertEqual(source_lint(doc,self.specs,shell_mode='usage',document_format='dockerfile'),([],0))
        self.assertEqual(source_lint(doc,self.specs,shell_mode='conservative',document_format='dockerfile'),([],0))
    def test_ambiguity_and_exact_json_array(self):
        self.assertEqual(exec_tokens('["gh","pr","list","--search","$LITERAL"]'),['gh','pr','list','--search','$LITERAL'])
        for body in ('["gh",true]','["gh",]','["gh"] bad','["gh","\\u0000"]'):self.assertEqual(exec_tokens(body),[])
        for doc in ('# escape=`\nFROM alpine\nRUN ["gh","pr","list","--typo"]', '# syntax=custom/frontend\nFROM alpine\nRUN ["gh","pr","list","--typo"]', 'FROM alpine\nCOPY <<\'EOF\' /x\nRUN ["gh","pr","list","--not-code"]'):
            self.assertEqual(source_lint(doc,self.specs,shell_mode='structured',document_format='dockerfile'),([],0))
    def test_opt_in_recursive_cli(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);(root/'README.md').write_text('```bash\ngh pr list --state open\n```\n');(root/'Dockerfile').write_text('FROM alpine\nRUN ["gh","pr","list","--typo"]\n');(root/'file.txt').write_text('FROM alpine\nRUN ["gh","pr","list","--typo"]\n')
            self.assertEqual(format_for_path(root/'Dockerfile'),'dockerfile');self.assertEqual([p.name for p in markdown_files([root],True)],['README.md']);self.assertEqual([p.name for p in markdown_files([root],True,include_formats=['dockerfile'])],['Dockerfile','README.md'])
            args=[sys.executable,str(CLI),'audit','--root',work,'--preset','gh-2.108.0','--shell-mode','structured','--include-format','dockerfile','--format','json']
            result=subprocess.run(args,capture_output=True,text=True);self.assertEqual(result.returncode,1,result.stderr);report=json.loads(result.stdout);self.assertEqual(report['summary']['files'],2);self.assertEqual(report['findings'][0]['file'],'Dockerfile')
