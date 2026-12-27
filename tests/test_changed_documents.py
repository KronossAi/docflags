import json, tempfile, subprocess, sys, os, shutil, unittest
from contextlib import contextmanager
from docflags_git import changed_documents
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

@contextmanager
def git_user_config(path):
    # Restoring all of os.environ deletes unrelated empty Git values on Windows.
    updates={'GIT_CONFIG_GLOBAL':str(path),'GIT_CONFIG_NOSYSTEM':'1'}
    previous={key:os.environ.get(key) for key in updates}
    try:
        os.environ.update(updates)
        yield
    finally:
        for key,value in previous.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value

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

    def test_worktree_crlf_and_attributes_preserve_real_changes(self):
        config=self.root/'.git'/'user-config'
        config.write_bytes(b'[core]\n autocrlf = input\n')
        with git_user_config(config):
            self.write('.gitattributes','raw.md -text\nnormalized.md text eol=lf\n')
            files=['automatic.md','raw.md','normalized.md']
            for name in files:(self.root/name).write_bytes(b'text\r\n')
            self.commit()
            for name in files:
                path=self.root/name
                stamp=path.stat().st_mtime-60
                os.utime(path,(stamp,stamp))
            def selected():
                paths,scope=changed_documents(self.root,'HEAD',paths=[self.root/x for x in files],worktree=True)
                return [p.name for p in paths],scope['worktree_line_endings']
            self.assertEqual(selected(),([], 'user-autocrlf'))
            (self.root/'raw.md').write_bytes(b'text\n')
            (self.root/'automatic.md').write_bytes(b'changed\r\n')
            self.assertEqual(selected(),(['automatic.md','raw.md'],'user-autocrlf'))
            self.git('config','core.autocrlf','input')
            config.write_bytes(b'[core]\n autocrlf = false\n')
            (self.root/'automatic.md').write_bytes(b'text\r\n')
            self.assertEqual(selected(),(['raw.md'],'repository'))

    def test_user_includes_and_invalid_modes_do_not_enter_git_diff(self):
        config=self.root/'.git'/'user-config'
        with git_user_config(config):
            for value in (b'[include]\n path = not-read\n',b'[core]\n autocrlf = unsupported\n'):
                config.write_bytes(value)
                with self.assertRaisesRegex(ValueError,'worktree'):
                    changed_documents(self.root,'HEAD',worktree=True)
                self.assertEqual(changed_documents(self.root,'HEAD')[0],[])
    @unittest.skipIf(os.name=='nt','POSIX sentinel executable fixture')
    def test_git_external_diff_and_fsmonitor_not_executed(self):
        self.write('new.md','```bash\ngh pr list --reviewers\n```');self.commit()
        sentinel=self.root/'sentinel';script=self.root/'untrusted-helper.sh';script.write_text('#!/bin/sh\ntouch '+str(sentinel)+'\nexit 0\n');script.chmod(0o755)
        self.git('config','diff.external',str(script));self.git('config','core.fsmonitor',str(script))
        p=self.audit();self.assertEqual(p.returncode,1,p.stderr);self.assertFalse(sentinel.exists())
