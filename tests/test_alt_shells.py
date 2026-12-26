import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from docflags import source_lint
from docflags_alt_shells import tokens
from docflags_presets import load_preset
from docflags_report import inspect_document

CMD_CASES=[('--name plain',['--name','plain']),('--path "C:\\Program Files\\Demo"',['--path','C:\\Program Files\\Demo']),('--path="C:\\Program Files\\Demo" --count 5',['--path=C:\\Program Files\\Demo','--count','5']),('--output ""',['--output','']),('--file C:\\tmp\\demo.txt',['--file','C:\\tmp\\demo.txt'])]

class AlternateShellTests(unittest.TestCase):
    def test_literal_subsets(self):
        for raw,expected in CMD_CASES:self.assertEqual(tokens('tool '+raw,'cmd')[1:],expected)
        self.assertEqual(tokens('tool --format="hello world" --empty \'\'','fish'),['tool','--format=hello world','--empty',''])
        for raw in ('tool --path %TEMP%','tool --path !TEMP!','tool ^--typo','tool --x & tool --y','for %i in (*) do tool --typo','tool --path "C:\\some\\"','tool --x \'value\'','tool --x "bad"concat'):
            self.assertEqual(tokens(raw,'cmd'),[],raw)
        for raw in ('tool --x $VAR','tool --path (pwd)','tool --x *.txt','and tool --x','tool --x escaped\\ word','tool --x; tool --y','exec tool --x'):
            self.assertEqual(tokens(raw,'fish'),[],raw)

    def test_document_coordinates_and_control_flow_abstention(self):
        specs=load_preset('gh-2.108.0')
        doc='''```fish
gh pr list --state open --typo
# comment
if true
  gh pr list --not-independent
end
```
```cmd
REM comment
gh pr list --state open --typo
if 1==1 (
  gh pr list --not-independent
)
```
```batch
gh pr list --state %MODE% --unknown
```
'''
        report=inspect_document(doc,specs,shell_mode='structured');self.assertEqual([(i['flag_line'],i['column'],i['flag']) for i in report['findings']],[(2,25,'--typo'),(10,25,'--typo')]);self.assertEqual(report['summary']['checked'],2)
        self.assertEqual(source_lint(doc,specs,shell_mode='conservative'),([],0))
        self.assertEqual(source_lint(doc,specs,shell_mode='usage'),([],0))
        self.assertEqual(source_lint('.. code-block:: cmd\n\n   gh pr list --typo\n',specs,shell_mode='structured',document_format='rst')[0][0]['column'],15)

    @unittest.skipUnless(os.name=='nt','Windows native command processor unavailable')
    def test_native_cmd_literal_argv(self):
        with tempfile.TemporaryDirectory() as work:
            probe=Path(work)/'probe.py';probe.write_text('import sys,json; print(json.dumps(sys.argv[1:]))\n')
            base=subprocess.list2cmdline([sys.executable,str(probe)])
            cmd=os.environ['COMSPEC']
            for raw,expected in CMD_CASES:
                with self.subTest(raw=raw):
                    # No inspected project command is executed: only the local probe.
                    command=f'"{cmd}" /d /v:off /s /c "{base} {raw}"'
                    result=subprocess.run(command,cwd=work,capture_output=True,text=True,timeout=10)
                    self.assertEqual(result.returncode,0,result.stderr)
                    self.assertEqual(json.loads(result.stdout),expected)
                    self.assertEqual(tokens('tool '+raw,'cmd')[1:],expected)

    @unittest.skipUnless(os.name=='nt','Windows native metadata unavailable')
    def test_native_windows_cli_metadata(self):
        from tools.capture_windows_shell_proof import capture
        proof=capture()
        self.assertEqual(proof['schema'],'docflags-windows-native-proof/v1')
        print('DOCFLAGS_WINDOWS_NATIVE_PROOF='+json.dumps(proof,sort_keys=True,separators=(',',':')),flush=True)
