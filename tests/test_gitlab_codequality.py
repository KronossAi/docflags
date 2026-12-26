import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from docflags_target_audit import audit_targets
from docflags_report import codequality

ROOT=Path(__file__).parent.parent


class GitLabCodeQualityTests(unittest.TestCase):
    def test_exact_target_conversion_and_baseline_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);doc=root/'README.md'
            old='<!-- docflags:target gh=2.108.0 -->\n```sh\ngh pr list --docflags-absent SECRET_VALUE\n```\n'
            doc.write_text(old)
            before=audit_targets(root);baseline=root/'prior.json';baseline.write_text(json.dumps(before))
            doc.write_text(old+old+old.replace('2.108.0','2.46.0'))
            report=audit_targets(root,baseline=baseline);issues=codequality(report)
            self.assertEqual(len(issues),2);self.assertEqual(len({x['fingerprint'] for x in issues}),2)
            self.assertTrue(issues[0]['description'].startswith('[gh-2.108.0]'))
            self.assertTrue(issues[1]['description'].startswith('[gh-2.46.0]'))
            self.assertEqual(issues[0]['location'],{'path':'README.md','lines':{'begin':7}})
            self.assertNotIn('SECRET_VALUE',json.dumps(issues))
            self.assertEqual(set(issues[0]),{'description','check_name','fingerprint','severity','location'})
            target=root/'report.json';target.write_text(json.dumps(report))
            p=subprocess.run([sys.executable,str(ROOT/'docflags.py'),'codequality','report.json','--workspace-root',str(root)],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),issues)

    def test_ordinary_audit_and_unsafe_report_shapes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);doc=root/'README.md';doc.write_text('```sh\ngh pr list --docflags-absent\n```\n')
            p=subprocess.run([sys.executable,str(ROOT/'docflags.py'),'audit','--root',str(root),'--preset','gh-2.108.0','--shell-mode','structured','--format','json',str(doc)],capture_output=True,text=True)
            self.assertEqual(p.returncode,1,p.stderr);data=json.loads(p.stdout)
            rows=codequality(data);self.assertEqual(len(rows),1);self.assertNotIn('[gh-2.108.0]',rows[0]['description'])
            for path in ('../outside.md','/outside.md','C:\\outside.md','x\ny.md','./relative.md'):
                broken=json.loads(p.stdout);broken['findings'][0]['file']=path
                with self.subTest(path=path),self.assertRaises(ValueError):codequality(broken)
            for field,value in [('fingerprint','bad'),('baseline_state','unknown'),('line',True)]:
                broken=json.loads(p.stdout);broken['findings'][0][field]=value
                if field=='line':broken['findings'][0].pop('flag_line',None)
                with self.assertRaises(ValueError):codequality(broken)
            bad=json.loads(p.stdout);bad['summary']['new_findings']=0
            with self.assertRaises(ValueError):codequality(bad)
            result=subprocess.run([sys.executable,str(ROOT/'docflags.py'),'codequality','../outside.json','--workspace-root',str(root)],capture_output=True,text=True)
            self.assertEqual(result.returncode,2)


if __name__=='__main__':unittest.main()
