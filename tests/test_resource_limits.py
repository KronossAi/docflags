import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from docflags_io import read_text, safe_path_text, report_target, commit_report, validate_document_shape, MAX_DOCUMENT_LINES
from docflags import source_lint
from docflags_presets import load_preset
import docflags_git

class ResourceLimits(unittest.TestCase):
    @unittest.skipUnless(hasattr(os,'mkfifo') and hasattr(os,'O_NONBLOCK'),'requires POSIX FIFO')
    def test_descriptor_check_rejects_fifo_even_after_optimistic_path_check(self):
        with tempfile.TemporaryDirectory() as work:
            path=Path(work)/'pipe';os.mkfifo(path)
            with patch.object(Path,'is_file',return_value=True):
                started=time.monotonic()
                with self.assertRaisesRegex(ValueError,'regular file'):
                    read_text(path)
                self.assertLess(time.monotonic()-started,2)
    def test_control_and_surrogate_paths_rejected(self):
        for path in ('name\u0085.md','name\u2028.md','name\udcff.md'):
            with self.assertRaises(ValueError):safe_path_text(path)
    def test_exact_report_destination_never_overwrites_or_links_inside_directory(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);planned=report_target(root,'reports/a.json');temp=planned.parent/'temporary';temp.write_text('report')
            planned.mkdir()
            with self.assertRaisesRegex(ValueError,'already exists'):
                commit_report(root,'reports/a.json',temp)
            self.assertEqual(list(planned.iterdir()),[])
            planned.rmdir();commit_report(root,'reports/a.json',temp);self.assertEqual(planned.read_text(),'report')
            temp.unlink();temp.write_text('changed')
            with self.assertRaisesRegex(ValueError,'already exists'):
                commit_report(root,'reports/a.json',temp)
            self.assertEqual(planned.read_text(),'report')
            for name in ('reports/a\tb.json','../outside.json','.git/refs/report'):
                with self.assertRaises(ValueError):report_target(root,name)
    def test_logical_continuation_and_document_shape_limits(self):
        catalog=load_preset('gh-2.108.0')
        slash=chr(92);doc='```bash\ngh pr list '+slash+'\n'+(slash+'\n')*700+'--not-a-separate-command\n```\n```bash\ngh pr list --unknown\n```\n'
        for mode in ('conservative','structured'):
            findings,n=source_lint(doc,catalog,shell_mode=mode);self.assertEqual(n,1);self.assertEqual([x['flag'] for x in findings],['--unknown'])
        for separator in ('\n','\u2028'):
            with self.assertRaisesRegex(ValueError,'logical lines'):
                validate_document_shape(separator*(MAX_DOCUMENT_LINES+1))
    def test_comments_and_token_splices_preserve_real_commands(self):
        catalog=load_preset('gh-2.108.0');slash=chr(92)
        for mode in ('structured','conservative'):
            for label,marker in [('bash',slash),('powershell','`')]:
                doc='```'+label+'\ngh pr list --state open # comment '+marker+'\ngh pr list --unknown\n```\n'
                rows,n=source_lint(doc,catalog,shell_mode=mode);self.assertEqual(n,2);self.assertEqual(rows[0]['line'],3)
            doc='```bash\ngh pr list --un'+slash+'\nknown\n```\n';rows,n=source_lint(doc,catalog,shell_mode=mode)
            self.assertEqual(n,1);self.assertEqual(rows[0]['flag'],'--unknown')
            if mode=='structured':self.assertNotIn('end_column',rows[0])

    @unittest.skipIf(os.name=='nt','symlink creation may require privilege')
    def test_report_parent_symlinks_are_rejected_even_inside_checkout(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);(root/'real').mkdir();(root/'alias').symlink_to(root/'real',target_is_directory=True)
            with self.assertRaisesRegex(ValueError,'symlink'):
                report_target(root,'alias/report.json')

    @unittest.skipIf(os.name=='nt','POSIX executable fixture')
    def test_git_output_limit_kills_writer_and_disables_network(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);g=root/'git';g.write_text(f'#!{sys.executable}\nimport os,sys,time\nassert os.environ["GIT_NO_LAZY_FETCH"]=="1"\nassert os.environ["GIT_ALLOW_PROTOCOL"]==""\nassert "protocol.allow=never" in sys.argv\nprint("x"*4096,flush=True)\ntime.sleep(10)\n');g.chmod(0o700)
            with patch.dict(os.environ,{'PATH':str(root)+os.pathsep+os.environ.get('PATH','')}),patch.object(docflags_git,'MAX_GIT_OUTPUT',1024):
                started=time.monotonic()
                with self.assertRaisesRegex(ValueError,'stdout exceeds'):
                    docflags_git._git(root,'rev-parse','HEAD')
                self.assertLess(time.monotonic()-started,4)
