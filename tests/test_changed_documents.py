import json, tempfile, subprocess, sys, os, shutil, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
@unittest.skipUnless(shutil.which('git'),'Git required')
class ChangedDocsTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name)
        self.git('init','-q');self.git('config','user.email','test@example.invalid');self.git('config','user.name','DocFlags test')
        self.write('unchanged.md','```bash\ngh pr list --reviewers\n```')
        self.write('changed.md','```bash\ngh pr list --state open\n```')
        self.write('delete.md','```bash\ngh pr list --reviewers\n```')
        self.git('add','.');self.git('commit','-qm','base');self.base=self.git('rev-parse','HEAD').strip()
    def git(self,*args):return subprocess.check_output(['git',*args],cwd=self.root,text=True,stderr=subprocess.STDOUT)
    def write(self,name,data):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(data)
    def audit(self,*extra):
        cmd=[sys.executable,str(ROOT/'docflags.py'),'audit','--root',str(self.root),'--preset','gh-2.108.0','--changed-since',self.base,'--format','json','--require-match',*extra]
        return subprocess.run(cmd,cwd=self.root,capture_output=True,text=True)
    def commit(self):self.git('add','-A');self.git('commit','-qm','change')
    def test_select_changed_only_and_formats(self):
        self.write('changed.md','```bash\ngh pr list --reviewers\n```');self.write('new.rst','.. code-block:: bash\n\n   gh pr list --reviewers\n');self.write('code.py','print(1)');self.write('generated/skip.md','```bash\ngh pr list --reviewers\n```');(self.root/'delete.md').unlink();self.commit()
        p=self.audit('--exclude','generated/**','--include-format','rst');self.assertEqual(p.returncode,1,p.stderr)
        report=json.loads(p.stdout);self.assertEqual([x['file'] for x in report['findings']],['changed.md','new.rst']);self.assertEqual(report['scan_scope']['selected_documents'],2)
        self.assertNotIn('unchanged.md',p.stdout)
    def test_no_docs_changed_and_worktree_opt_in(self):
        self.write('code.py','x=1');self.commit()
        p=self.audit();self.assertEqual(p.returncode,0,p.stderr);self.assertTrue(json.loads(p.stdout)['checks']['skipped_empty_changed_scope'])
        self.write('untracked.md','```bash\ngh pr list --reviewers\n```');self.write('changed.md','```bash\ngh pr list --reviewers\n```')
        p=self.audit();self.assertEqual(json.loads(p.stdout)['summary']['files'],0)
        p=self.audit('--worktree');self.assertEqual(p.returncode,1,p.stderr);self.assertEqual(json.loads(p.stdout)['summary']['files'],2)
    def test_action_and_config_and_safe_revision(self):
        self.write('new.md','```bash\ngh pr list --reviewers\n```');self.commit()
        env={**os.environ,'DOCFLAGS_ACTION':str(ROOT),'DOCFLAGS_PRESET':'gh-2.108.0','DOCFLAGS_CATALOG':'','DOCFLAGS_FILES':'','DOCFLAGS_CHANGED_SINCE':self.base}
        p=subprocess.run(['bash',str(ROOT/'action.sh')],cwd=self.root,env=env,capture_output=True,text=True);self.assertEqual(p.returncode,1,p.stderr);self.assertIn('file=new.md',p.stdout);self.assertNotIn('unchanged.md',p.stdout)
        p=self.audit('--changed-since=--help');self.assertEqual(p.returncode,2);self.assertIn('literal commit',p.stderr)
        self.write('.docflags.json',json.dumps({'schema':'docflags-project/v1','presets':['gh-2.108.0']}));env.update(DOCFLAGS_CONFIG='.docflags.json',DOCFLAGS_PRESET='')
        p=subprocess.run(['bash',str(ROOT/'action.sh')],cwd=self.root,env=env,capture_output=True,text=True);self.assertEqual(p.returncode,1,p.stderr);self.assertIn('file=new.md',p.stdout)
    @unittest.skipIf(os.name=='nt','POSIX sentinel executable fixture')
    def test_git_external_diff_and_fsmonitor_not_executed(self):
        self.write('new.md','```bash\ngh pr list --reviewers\n```');self.commit()
        sentinel=self.root/'sentinel';script=self.root/'untrusted-helper.sh';script.write_text('#!/bin/sh\ntouch '+str(sentinel)+'\nexit 0\n');script.chmod(0o755)
        self.git('config','diff.external',str(script));self.git('config','core.fsmonitor',str(script))
        p=self.audit();self.assertEqual(p.returncode,1,p.stderr);self.assertFalse(sentinel.exists())
