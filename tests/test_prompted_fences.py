import json, tempfile, subprocess, sys, unittest
from pathlib import Path
from docflags import source_lint
from docflags_mcp import lint_document_with_presets
from docflags_presets import load_preset
ROOT=Path(__file__).resolve().parents[1]
TEXT='''```
rg --not-a-command
$ rg --unknown
rg --not-a-command
```
```text
$ rg --bad
output
```
```python
$ rg --not-a-command
```
> ```
> $ rg --bad-blockquote
> ```
'''
class PromptedFencesTests(unittest.TestCase):
    def test_only_literal_shell_prompts_and_original_lines(self):
        p=load_preset('ripgrep-15.2.0')
        self.assertEqual(source_lint(TEXT,p,shell_mode='structured'),([],0))
        items,count=source_lint(TEXT,p,shell_mode='structured',prompted_fences=True)
        self.assertEqual(count,3)
        self.assertEqual([(i['line'],i['flag']) for i in items],[(3,'--unknown'),(7,'--bad'),(14,'--bad-blockquote')])
    def test_mcp_prompted(self):
        self.assertEqual(lint_document_with_presets(TEXT,'markdown',['ripgrep-15.2.0'],prompted_fences=True).finding_count,3)
    def test_audit_baselines_bound_to_prompt_mode(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'example.md';p.write_text(TEXT)
            cmd=[sys.executable,str(ROOT/'docflags.py'),'audit','--root',temp,'--preset','ripgrep-15.2.0','--format','json','--prompted-fences']
            r=subprocess.run(cmd,cwd=temp,capture_output=True,text=True)
            self.assertEqual(r.returncode,1,r.stderr)
            data=json.loads(r.stdout);self.assertEqual(data['summary']['checked'],3)
            b=Path(temp)/'baseline.json';b.write_text(r.stdout)
            r=subprocess.run(cmd+['--baseline',str(b)],cwd=temp,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
            cmd.remove('--prompted-fences')
            r=subprocess.run(cmd+['--baseline',str(b)],cwd=temp,capture_output=True,text=True);self.assertEqual(r.returncode,2)
            self.assertIn('prompted fence mode differs',r.stderr)
