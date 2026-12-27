import json, tempfile, subprocess, sys, os, unittest
from pathlib import Path
from docflags_io import read_text, MAX_DOCUMENT_BYTES
ROOT=Path(__file__).resolve().parents[1]
class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.base=Path(d.name);self.root=self.base/'repo';self.root.mkdir()
        self.outside=self.base/'outside.md';self.outside.write_text('```bash\ngh pr list --reviewers\n```')
        (self.root/'doc.md').write_text('```bash\ngh pr list --state open\n```')
    def action(self,**changes):
        env={**os.environ,'DOCFLAGS_ACTION':str(ROOT),'DOCFLAGS_FILES':'doc.md','DOCFLAGS_PRESET':'gh-2.108.0','DOCFLAGS_CATALOG':'',**changes}
        return subprocess.run(['bash',str(ROOT/'action.sh')],cwd=self.root,env=env,capture_output=True,text=True)
    def test_action_rejects_outside_documents_and_symlinks(self):
        (self.root/'sneaky.md').symlink_to(self.outside)
        for path in (str(self.outside),'../outside.md','sneaky.md'):
            with self.subTest(path=path):
                r=self.action(DOCFLAGS_FILES=path);self.assertEqual(r.returncode,2,r.stderr);self.assertIn('outside the workspace',r.stderr)
                self.assertNotIn('--reviewers',r.stdout)
    def test_action_catalog_and_baseline_confinement(self):
        outside=self.base/'help.txt';outside.write_text('FLAGS\n  --state string  State\n')
        (self.root/'catalog.json').write_text(json.dumps({'gh pr list':'../help.txt'}))
        r=self.action(DOCFLAGS_PRESET='',DOCFLAGS_CATALOG='catalog.json');self.assertEqual(r.returncode,2,r.stderr)
        self.assertIn('outside the workspace',r.stderr)
        (self.root/'help.txt').write_text(outside.read_text())
        (self.root/'sub').mkdir();(self.root/'sub'/'catalog.json').write_text(json.dumps({'gh pr list':'../help.txt'}))
        r=self.action(DOCFLAGS_PRESET='',DOCFLAGS_CATALOG='sub/catalog.json');self.assertEqual(r.returncode,0,r.stderr)
        r=self.action(DOCFLAGS_REPORT_FORMAT='json',DOCFLAGS_REPORT_PATH='audit.json',DOCFLAGS_BASELINE=str(self.outside));self.assertEqual(r.returncode,2,r.stderr)
        self.assertIn('outside the workspace',r.stderr)
    def test_bounded_utf8_regular_file_and_control_paths(self):
        path=self.root/'large.md';path.write_bytes(b'abc')
        with self.assertRaisesRegex(ValueError,'exceeds'):read_text(path,2)
        path.write_bytes(b'\xff');
        with self.assertRaisesRegex(ValueError,'UTF-8'):read_text(path)
        # Reject the raw path before checking existence. Win32 cannot create it.
        with self.assertRaisesRegex(ValueError,'control characters'):read_text(self.root/'line\n::error.md')
        strange=self.root/'line\u2028error.md';strange.write_text('x')
        with self.assertRaisesRegex(ValueError,'control characters'):read_text(strange)
        with self.assertRaisesRegex(ValueError,'regular file'):read_text(self.root)
    def test_duplicate_catalog_keys_not_silently_overwritten(self):
        (self.root/'catalog.json').write_text('{"gh pr list":"first.txt","gh pr list":"second.txt"}')
        r=subprocess.run([sys.executable,str(ROOT/'docflags.py'),'--catalog','catalog.json','doc.md'],cwd=self.root,capture_output=True,text=True)
        self.assertEqual(r.returncode,2,r.stderr);self.assertIn('duplicate JSON key',r.stderr)
