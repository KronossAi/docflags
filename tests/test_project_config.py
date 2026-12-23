import json, tempfile, subprocess, sys, os, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/'docflags.py'
class ConfigTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.outside=self.root.parent/(self.root.name+'-outside');self.outside.write_text('FLAGS\n  --foo  Bar\n')
        self.addCleanup(self.outside.unlink)
        (self.root/'README.md').write_text('```bash\ngh pr list --reviewers\n```')
    def write(self, data, path='.docflags.json'):
        (self.root/path).parent.mkdir(parents=True,exist_ok=True)
        (self.root/path).write_text(json.dumps(data))
    def check(self,*args):
        return subprocess.run([sys.executable,str(CLI),'check',*args],cwd=self.root,capture_output=True,text=True)
    def conf(self,**changes):
        return {'schema':'docflags-project/v1','presets':['gh-2.108.0'],'paths':['README.md'],**changes}
    def test_init_and_check(self):
        c=[sys.executable,str(CLI),'init-config','--preset','gh-2.108.0']
        r=subprocess.run(c,cwd=self.root,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
        r=subprocess.run(c,cwd=self.root,capture_output=True,text=True);self.assertEqual(r.returncode,2)
        r=self.check('--format','json');self.assertEqual(r.returncode,1,r.stderr);self.assertEqual(json.loads(r.stdout)['findings'][0]['flag'],'--reviewers')
        r=self.check('--format','github');self.assertEqual(r.returncode,1,r.stderr);self.assertIn('file=README.md,line=2',r.stdout)
    def test_nested_config_workspace_root_file_coordinates(self):
        (self.root/'docs').mkdir();(self.root/'docs'/'README.md').write_text('```bash\ngh pr list --reviewers\n```')
        self.write(self.conf(),'docs/.docflags.json')
        r=self.check('--config','docs/.docflags.json','--workspace-root',str(self.root),'--format','github')
        self.assertEqual(r.returncode,1,r.stderr);self.assertIn('file=docs/README.md,line=2',r.stdout)
    def test_unknown_key_absolute_traversal_symlink_and_duplicate(self):
        for cfg in [self.conf(arbitrary=5),self.conf(paths=['../'+self.outside.name]),self.conf(paths=[str(self.outside)]),self.conf(require_match='false')]:
            with self.subTest(cfg=cfg):
                self.write(cfg);r=self.check();self.assertEqual(r.returncode,2,r.stdout+r.stderr)
        (self.root/'link.md').symlink_to(self.outside);self.write(self.conf(paths=['link.md']));r=self.check();self.assertEqual(r.returncode,2);self.assertIn('outside the project',r.stderr)
        (self.root/'.docflags.json').write_text('{"schema":"docflags-project/v1","presets":["gh-2.108.0"],"presets":["kubectl-1.35"]}')
        r=self.check();self.assertEqual(r.returncode,2);self.assertIn('duplicate JSON key',r.stderr)
    def test_catalog_external_help_references_rejected(self):
        self.write({'schema':'docflags-project/v1','catalog':'catalog.json','paths':['README.md']})
        for reference in (str(self.outside),'../'+self.outside.name,'escape.txt'):
            if reference=='escape.txt':(self.root/reference).symlink_to(self.outside)
            self.write({'gh pr list':reference},'catalog.json');r=self.check();self.assertEqual(r.returncode,2,r.stdout+r.stderr)
        (self.root/'help.txt').write_text('FLAGS\n  --state string  State\n')
        self.write({'gh pr list':'help.txt'},'catalog.json');r=self.check('--format','json');self.assertEqual(r.returncode,1,r.stderr)
    def test_action_config_and_report(self):
        self.write(self.conf())
        env={**os.environ,'DOCFLAGS_ACTION':str(ROOT),'DOCFLAGS_CONFIG':'.docflags.json','DOCFLAGS_FILES':'','DOCFLAGS_PRESET':'','DOCFLAGS_CATALOG':''}
        p=subprocess.run(['bash',str(ROOT/'action.sh')],cwd=self.root,env=env,capture_output=True,text=True);self.assertEqual(p.returncode,1,p.stderr);self.assertIn('file=README.md,line=2',p.stdout)
        env.update(DOCFLAGS_REPORT_FORMAT='sarif',DOCFLAGS_REPORT_PATH='audit.sarif')
        p=subprocess.run(['bash',str(ROOT/'action.sh')],cwd=self.root,env=env,capture_output=True,text=True);self.assertEqual(p.returncode,1,p.stderr)
        self.assertEqual(len(json.loads((self.root/'audit.sarif').read_text())['runs'][0]['results']),1)
        env['DOCFLAGS_FILES']='README.md';p=subprocess.run(['bash',str(ROOT/'action.sh')],cwd=self.root,env=env,capture_output=True,text=True);self.assertEqual(p.returncode,2);self.assertIn('config cannot be combined',p.stderr)
    def test_explicit_files_intersect_policy(self):
        self.write(self.conf(paths=['docs'],exclude=['generated/**']))
        (self.root/'docs'/'generated').mkdir(parents=True)
        (self.root/'docs'/'good.md').write_text('```bash\ngh pr list --reviewers\n```')
        (self.root/'docs'/'generated'/'skip.md').write_text('```bash\ngh pr list --reviewers\n```')
        r=self.check('--format','json','--','README.md','docs/good.md','docs/generated/skip.md')
        self.assertEqual(r.returncode,1,r.stderr);self.assertEqual([x['file'] for x in json.loads(r.stdout)['findings']],['docs/good.md'])
        r=self.check('--format','json','--','README.md','docs/generated/skip.md');self.assertEqual(r.returncode,0,r.stderr)
        report=json.loads(r.stdout);self.assertEqual(report['summary']['files'],0);self.assertTrue(report['checks']['skipped_empty_changed_scope'])
