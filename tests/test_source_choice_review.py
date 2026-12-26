import argparse
from pathlib import Path
import tempfile
import unittest
import json
import subprocess
import sys
from contextlib import redirect_stderr
from io import StringIO
from docflags_source_catalog import analyze
from docflags import normalize_catalog,source_lint
from docflags_review import review_source_choices
CLI=Path(__file__).parent.parent/'docflags.py'
SOURCE='''import argparse as ap
def main(argv=None):
    p=ap.ArgumentParser(allow_abbrev=False)
    p.add_argument("--format",choices=["json","yaml"])
    p.add_argument("--mode",choices=["Fast","FAST"])
    sub=p.add_subparsers(required=True)
    run=sub.add_parser("run",aliases=["r"],allow_abbrev=False)
    run.add_argument("--output", "-o", choices=["text","html"])
    run.add_argument("--token")
    return p.parse_args(argv)
'''

class SourceChoiceReview(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        (self.root/'setup.cfg').write_text('[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n');(self.root/'cli.py').write_text(SOURCE)
        _,c=analyze(self.root);self.path=self.root/'catalog.json';self.path.write_text(json.dumps(c));self.specs=normalize_catalog(self.path)

    def test_native_pairs_and_exact_scopes(self):
        p=argparse.ArgumentParser(allow_abbrev=False);p.add_argument('--format',choices=['json','yaml']);p.add_argument('--mode',choices=['Fast','FAST']);r=p.add_subparsers(required=True).add_parser('run',aliases=['r']);r.add_argument('--output','-o',choices=['text','html']);r.add_argument('--token')
        cases=[('demo --format JSON run --output text','demo --format json run --output text'),('demo r -o HTML','demo r -o html'),('demo run --output=TEXT','demo run --output=text')]
        for original,new in cases:
            with self.subTest(original=original):
                with redirect_stderr(StringIO()):
                    with self.assertRaises(SystemExit) as exc:p.parse_args(original.split()[1:])
                    self.assertEqual(exc.exception.code,2);p.parse_args(new.split()[1:])
                doc='```bash\n'+original+'\n```\n';report,preview=review_source_choices(doc,self.specs)
                self.assertEqual(report['preview_edits'],1);self.assertEqual(report['findings'][0]['preview_status'],'strict-static-recheck-passed');self.assertEqual(preview,doc.replace(original,new))

    def test_no_guessing_or_partial_repair(self):
        cases=[('demo --mode fast run','no-unique-case-match'),('demo run --output txet','no-unique-case-match'),('demo run --output "TEXT"','unverified-literal-span'),('demo run --output TEXT --unknown','strict-static-recheck-rejected'),('demo run --output TEXT --output HTML','strict-static-recheck-rejected'),('demo run --output TEXT --help','strict-static-recheck-rejected')]
        for original,status in cases:
            with self.subTest(original=original):
                doc='```bash\n'+original+'\n```';report,preview=review_source_choices(doc,self.specs);self.assertEqual(preview,doc);self.assertEqual(report['preview_edits'],0);self.assertEqual(report['findings'][0]['preview_status'],status)
        doc='```powershell\ndemo run --output TEXT\n```';report,_=review_source_choices(doc,self.specs);self.assertEqual(report['reviewed_examples'],0)

    def test_positions_privacy_and_cli_does_not_write(self):
        doc='```bash\ndemo run --token PRIVATE_SENTINEL \\\n    --output=TEXT; demo --format YAML run\n```\n';file=self.root/'README.md';file.write_text(doc)
        report,preview=review_source_choices(doc,self.specs);self.assertEqual(report['preview_edits'],2);self.assertEqual([(x['value_line'],x['value_column'],x['preview_replacement']) for x in report['findings']],[(3,14,'text'),(3,34,'yaml')]);self.assertNotIn('PRIVATE_SENTINEL',json.dumps(report));self.assertNotIn('TEXT',json.dumps(report))
        cmd=[sys.executable,str(CLI),'review','--root',str(self.root),'--catalog','catalog.json','--format','json','README.md'];result=subprocess.run(cmd,capture_output=True,text=True,check=True);value=json.loads(result.stdout);self.assertEqual(value['preview_edits'],2);self.assertFalse(value['patch_included']);self.assertNotIn('PRIVATE_SENTINEL',result.stdout);self.assertEqual(file.read_text(),doc)
        cmd[cmd.index('json')]='diff';result=subprocess.run(cmd,capture_output=True,text=True,check=True);self.assertIn('--output=text',result.stdout);self.assertEqual(file.read_text(),doc)

    def test_tampered_catalog_is_rejected(self):
        raw=json.loads(self.path.read_text());raw['commands']['demo']['argparse_contract']['literal_choices']['--format'].append('toml');self.path.write_text(json.dumps(raw));(self.root/'README.md').write_text('```bash\ndemo run\n```')
        result=subprocess.run([sys.executable,str(CLI),'review','--root',str(self.root),'--catalog','catalog.json','README.md'],capture_output=True,text=True);self.assertEqual(result.returncode,2);self.assertIn('stale',result.stderr)
