"""Bound aggregate file discovery, analysis and preview output, fail closed."""
from contextlib import redirect_stdout,redirect_stderr
from io import StringIO
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

from docflags import main
from docflags_onboarding import markdown_files
from docflags_report import inspect_document

ROOT=Path(__file__).resolve().parents[1]
VALID='```sh\ngh pr list --state open\n```\n'
INVALID='```sh\ngh pr list --docflags-absent\n```\n'


class AggregateBudgets(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8');return p
    def call(self,args):
        out=StringIO();err=StringIO()
        with redirect_stdout(out),redirect_stderr(err):code=main(args)
        return code,out.getvalue(),err.getvalue()
    def audit(self,*extra):return self.call(['audit','--root',str(self.root),'--preset','gh-2.108.0','--shell-mode','structured','--format','json',*extra])
    def test_selection_bounds_include_excluded_entries_and_preserve_order(self):
        self.put('z.md',VALID);self.put('a.md',VALID);self.put('b/x.md',VALID);self.put('a/y.md',VALID);self.put('ignored/no.txt','ignored')
        self.assertEqual([x.relative_to(self.root).as_posix() for x in markdown_files([self.root],True)],['a.md','z.md','a/y.md','b/x.md'])
        with patch('docflags_onboarding.MAX_SELECTION_ENTRIES',2):
            with self.assertRaisesRegex(ValueError,'directory entry budget'):markdown_files([self.root],True,exclusions=['*'])
        with patch('docflags_onboarding.MAX_SELECTION_FILES',1):
            with self.assertRaisesRegex(ValueError,'document selection budget'):markdown_files([self.root],True)
        self.assertEqual(self.audit()[0],0)

    def test_audit_hit_cannot_bypass_any_aggregate_limit(self):
        self.put('a.md',INVALID);self.put('b.md',INVALID)
        for name,value,message in [('MAX_SCAN_FILES',1,'document count budget'),('MAX_SCAN_BYTES',len(INVALID.encode()),'total input byte budget'),('MAX_SCAN_RECORDS',1,'record budget'),('MAX_SCAN_FINDINGS',1,'finding budget')]:
            with self.subTest(name=name),patch('docflags_io.'+name,value):
                cached=self.audit();uncached=self.audit('--no-cache')
                self.assertEqual(cached,uncached);self.assertEqual(cached[0],2);self.assertEqual(cached[1],'');self.assertIn(message,cached[2])
        self.assertEqual(self.audit()[0],1)

    def test_plain_lint_streaming_budget_and_usage_multiple_findings(self):
        a=self.put('a.md',VALID+VALID)
        with patch('docflags_io.MAX_SCAN_RECORDS',1):
            r=self.call(['--preset','gh-2.108.0','--shell-mode','structured','--format','json',str(a)])
            self.assertEqual(r[:2],(2,''));self.assertIn('record budget',r[2])
        a.write_text('```bash\ngh pr list [--absent-one] [--absent-two]\n```\n')
        with patch('docflags_io.MAX_SCAN_FINDINGS',1):
            r=self.call(['--preset','gh-2.108.0','--shell-mode','usage','--format','json',str(a)])
            self.assertEqual(r[:2],(2,''));self.assertIn('finding budget',r[2])

    def test_script_entrypoint_actually_reuses_identical_document(self):
        self.put('a.md',INVALID);self.put('b.md',INVALID)
        with patch('docflags_report.inspect_document',wraps=inspect_document) as observed,patch.object(sys,'argv',[str(ROOT/'docflags.py'),'audit','--root',str(self.root),'--preset','gh-2.108.0','--shell-mode','structured','--format','json']),redirect_stdout(StringIO()),redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as ex:runpy.run_path(str(ROOT/'docflags.py'),run_name='__main__')
        self.assertEqual(ex.exception.code,1);self.assertEqual(observed.call_count,1)

    def test_review_and_migration_limits_and_preview_abstention(self):
        a=self.put('a.md','```sh\ngh repo list --public\n```\n'+VALID)
        review=['review','--root',str(self.root),'--preset','gh-2.108.0']
        with patch('docflags_io.MAX_SCAN_RECORDS',1):
            r=self.call(review+['--format','json']);self.assertEqual(r[:2],(2,''));self.assertIn('record budget',r[2])
            migrate=self.call(['migrate','--root',str(self.root),'--from-preset','gh-2.108.0','--to-preset','gh-2.46.0','--format','json'])
            self.assertEqual(migrate[:2],(2,''));self.assertIn('record budget',migrate[2])
        # Large identical context never goes through a fuzzy diff. Only
        # the narrow changed line and bounded context belong in the patch.
        from docflags_review import unified_patch
        import subprocess
        original='same line\n'*10000+'old\n'+('same line\n'*10000)+'tail'
        candidate=original.replace('old\n','new\n').replace('tail','end')
        patch_text=''.join(unified_patch(original,candidate,'large.txt'))
        self.assertLess(len(patch_text),400);self.assertEqual(patch_text.count('@@ -'),2)
        self.assertIn('No newline at end of file',patch_text)
        if __import__('shutil').which('git'):
            self.put('large.txt',original)
            checked=subprocess.run(['git','-C',str(self.root),'apply','--check','-'],input=patch_text.encode(),capture_output=True)
            self.assertEqual(checked.returncode,0,checked.stderr)
        with self.assertRaisesRegex(ValueError,'physical line count'):list(unified_patch('a\nb\n','a\n','a.md'))
        with patch('docflags_review.MAX_PATCH_BYTES',12):
            r=self.call(review+['--format','diff']);self.assertEqual(r[:2],(2,''));self.assertIn('diff preview byte budget',r[2])

if __name__=='__main__':unittest.main()
