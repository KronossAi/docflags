import argparse
from contextlib import redirect_stderr,redirect_stdout
from io import StringIO
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from docflags import normalize_catalog,source_lint
from docflags_source_catalog import analyze
from docflags_report import inspect_document

CLI=Path(__file__).parent.parent/'docflags.py'
SOURCE='''import argparse as ap
def main(argv=None):
    p=ap.ArgumentParser(allow_abbrev=False)
    p.add_argument("--count", "-c", type=int, choices=[-2, 0, 10])
    p.add_argument("--limit", type=int)
    p.add_argument("--ratio", type=float, action="append")
    p.add_argument("--range", type=float, choices=[1.0, 2.0])
    p.add_argument("--bool", type=bool)
    return p.parse_args(argv)
'''


def native(argv):
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--count','-c',type=int,choices=[-2,0,10]);p.add_argument('--limit',type=int)
    p.add_argument('--ratio',type=float,action='append');p.add_argument('--range',type=float,choices=[1.0,2.0]);p.add_argument('--bool',type=bool)
    with redirect_stderr(StringIO()),redirect_stdout(StringIO()):
        try:p.parse_args(argv)
        except SystemExit as exc:return exc.code
    return 0


class NumericContractsTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        (self.root/'setup.cfg').write_text('[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n');self.source=self.root/'cli.py';self.source.write_text(SOURCE);self.path=self.root/'catalog.json'

    def generate(self):
        r,c=analyze(self.root);self.assertEqual(r['entrypoints'][0]['status'],'exportable-static-subset')
        self.path.write_text(json.dumps(c));return c,normalize_catalog(self.path)

    def test_native_bounded_integer_float_and_integer_choices(self):
        catalog,specs=self.generate();contract=catalog['commands']['demo']['argparse_contract']
        self.assertEqual(contract['numeric_types'],{'--count':'int','-c':'int','--limit':'int','--ratio':'float','--range':'float'})
        self.assertEqual(contract['integer_choices']['--count'],[-2,0,10]);self.assertEqual(contract['unverified_numeric_choices'],['--range'])
        cases=[
            (['--limit','1_000'],None,0),(['-c=+10'],None,0),(['--count=-2'],None,0),(['--count','00'],None,0),
            (['--ratio','1e-3','--ratio=NaN','--ratio=-infinity'],None,0),(['--bool','not-a-number'],None,0),
            (['--count','9'],'invalid-option-value',2),(['--count','1e1'],'invalid-option-type',2),
            (['--ratio','notnum'],'invalid-option-type',2),(['--ratio','0x10'],'invalid-option-type',2),
            (['--limit','0x10'],'invalid-option-type',2),(['--limit=-abc'],'invalid-option-type',2),
            (['--count','-2'],None,0),(['--help','--count','x'],None,0),
            (['--limit'],'missing-option-value',2),(['--limit','--ratio','1.0'],'missing-option-value',2),
            (['--limit','--help'],'missing-option-value',2),(['--limit','--'],'missing-option-value',2),
        ]
        for args,kind,code in cases:
            with self.subTest(args=args):
                self.assertEqual(native(args),code)
                doc='```bash\ndemo '+' '.join(args)+'\n```'
                found,n=source_lint(doc,specs,shell_mode='structured',strict_options=True);self.assertEqual(n,1)
                if kind:self.assertEqual([x['kind'] for x in found],[kind])
                else:self.assertEqual(found,[])
                self.assertFalse(any(f.get('kind') in ('invalid-option-value','invalid-option-type','missing-option-value') for f in source_lint(doc,specs,shell_mode='structured')[0]))

    def test_abstention_explicit_and_no_value_leakage(self):
        _,specs=self.generate();doc='''```bash
demo --range 3
demo --ratio '<number>'
demo --count "$TOKEN"
demo --limit=PRIVATE_TEST_TOKEN
```
'''
        self.assertEqual(native(['--range','3']),2)
        report=inspect_document(doc,specs,shell_mode='structured',strict_options=True,quoted_variables=True)
        self.assertEqual(report['coverage_diagnostics']['check_outcomes'],{'contract-abstained':3,'invalid-option-type':1})
        self.assertEqual(report['findings'][0]['expected_type'],'integer');self.assertNotIn('PRIVATE_TEST_TOKEN',json.dumps(report));self.assertNotIn('TOKEN',json.dumps(report))
        (self.root/'README.md').write_text(doc)
        p=subprocess.run([sys.executable,str(CLI),'audit','--root',str(self.root),'--workspace-root',str(self.root),'--catalog',str(self.path),'--shell-mode','structured','--strict-options','--format','sarif'],text=True,capture_output=True)
        self.assertEqual(p.returncode,1,p.stderr);result=json.loads(p.stdout)['runs'][0]['results'][0]
        self.assertEqual(result['ruleId'],'docflags/invalid-option-type');self.assertIn('integer',result['message']['text']);self.assertNotIn('PRIVATE_TEST_TOKEN',json.dumps(result))

    def test_unsupported_numeric_callback_is_not_exported(self):
        self.source.write_text(SOURCE.replace('type=int, choices','type=dynamic_type, choices'))
        self.assertEqual(analyze(self.root)[1]['commands'],{})
        self.source.write_text(SOURCE.replace('import argparse as ap','import argparse as ap\nint=str'))
        self.assertEqual(analyze(self.root)[1]['commands'],{})
