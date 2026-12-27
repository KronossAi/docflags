"""Independent native controls for bounded static Argparse choice contracts."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import argparse

from docflags import normalize_catalog, source_lint, finding_message
from docflags_report import catalog_scope, inspect_document
from docflags_source_catalog import analyze, load_verified

CLI=Path(__file__).parent.parent/'docflags.py'
SOURCE='''import argparse as ap
def main(argv=None):
    p=ap.ArgumentParser(allow_abbrev=False)
    p.add_argument("--format", "-f", choices=["json", "yaml"], type=str)
    p.add_argument("--version", action="version", version="1.0")
    p.add_argument("--count", type=int, choices=[1, 2])
    sub=p.add_subparsers(dest="command", required=True)
    run=sub.add_parser("run", aliases=["r"], allow_abbrev=False)
    run.add_argument("--format", choices=("text", "html"), action="append")
    run.add_argument("--profile", choices=["fast", "slow"], nargs=1)
    run.add_argument("--verbose", "-v", action="store_true")
    return p.parse_args(argv)
'''


def native(argv):
    # Independent controlled parser; no project source is imported/executed.
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--format','-f',choices=['json','yaml'],type=str)
    p.add_argument('--version',action='version',version='1.0')
    p.add_argument('--count',type=int,choices=[1,2])
    subs=p.add_subparsers(dest='command',required=True)
    run=subs.add_parser('run',aliases=['r'],allow_abbrev=False)
    run.add_argument('--format',choices=('text','html'),action='append')
    run.add_argument('--profile',choices=['fast','slow'],nargs=1)
    run.add_argument('--verbose','-v',action='store_true')
    with redirect_stderr(StringIO()),redirect_stdout(StringIO()):
        try:p.parse_args(argv)
        except SystemExit as exc:return exc.code
    return 0


class ArgparseContractTests(unittest.TestCase):
    def test_unknown_before_terminal_action_is_not_proven_rejection(self):
        from docflags_discovery import discover,detection_exit
        for args,expected,code in (('--wrong --version',0,2),('run --wrong --help',0,2),
                                   ('r --wrong -h',0,2),('run -x --help',0,2),
                                   ('run --help --wrong',0,0),('run --wrong --version',2,1),
                                   ('run --wrong -- --help',2,1),('run --format bad --help',2,1),
                                   ('run --format --help',2,1)):
            with self.subTest(args=args):
                self.assertEqual(native(args.split()),expected)
                (self.root/'README.md').write_text('~~~sh\ndemo '+args+'\n~~~')
                report=discover(self.root,interpret=True)
                self.assertEqual(detection_exit(report),code)
                if code==2:
                    self.assertEqual(report['interpretation']['findings'],[])
                    if args.startswith('--'):
                        # Parent dispatch stops before choosing a child parser.
                        self.assertEqual(report['status_counts'],{'source-subcommand-unresolved':1})
                    else:
                        self.assertEqual(report['interpretation']['summary']['parser:early-parser-ambiguity'],1)
                    self.assertEqual(report['resolution_plan']['summary']['unresolved_records'],1)

    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        (self.root/'setup.cfg').write_text('[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n')
        self.source=self.root/'cli.py';self.source.write_text(SOURCE)
        self.snapshot=self.root/'catalog.json'

    def generate(self):
        report,catalog=analyze(self.root)
        self.assertEqual(report['entrypoints'][0]['status'],'exportable-static-subset')
        self.snapshot.write_text(json.dumps(catalog));return catalog,normalize_catalog(self.snapshot)

    def test_native_choices_scopes_aliases_and_early_exit(self):
        catalog,specs=self.generate()
        self.assertEqual(catalog['commands']['demo']['argparse_contract']['literal_choices'],{'--format':['json','yaml'],'-f':['json','yaml']})
        self.assertEqual(catalog['commands']['demo run']['argparse_contract'],catalog['commands']['demo r']['argparse_contract'])
        cases=[
            (['--format','json','run','--format','text','--profile','fast'],None,0),
            (['-f','yaml','r','--format=html','--profile=slow'],None,0),
            (['--format','html','run','--format','text'],'demo',2),
            (['-f=invalid','r'],'demo',2),
            (['run','--format','json'],'demo run',2),
            (['r','--format=invalid'],'demo r',2),
            (['run','--format','text','--format','invalid'],'demo run',2),
            (['run','--profile','invalid'],'demo run',2),
            (['--help','run','--format','invalid'],None,0),
            (['--version','run','--format','invalid'],None,0),
            (['run','--help','--format','invalid'],None,0),
        ]
        for args,scope,code in cases:
            with self.subTest(args=args):
                self.assertEqual(native(args),code)
                doc='```bash\ndemo '+' '.join(args)+'\n```\n'
                found,n=source_lint(doc,specs,shell_mode='structured',strict_options=True)
                self.assertEqual(n,1)
                if scope:
                    self.assertEqual([(x['command'],x['kind']) for x in found],[(scope,'invalid-option-value')]);self.assertNotIn('invalid',found[0]['flag'])
                    self.assertIsNone(found[0]['suggestion'])
                else:self.assertEqual(found,[])
                self.assertFalse(any(f.get('kind')=='invalid-option-value' for f in source_lint(doc,specs,shell_mode='structured')[0]))

    def test_abstention_no_secrets_and_physical_location(self):
        _,specs=self.generate()
        docs='''```bash
 demo run --format "$TOKEN"
demo run --format 'a long value'
demo --count 2 run --format text
demo run --format --profile slow
demo run --profile '<profile>'
demo run -v -- --format invalid
demo run \\
  --format=PRIVATE_TEST_TOKEN
```
```powershell
demo run --format invalid
```
'''
        report=inspect_document(docs,specs,shell_mode='structured',strict_options=True,quoted_variables=True)
        findings=[x for x in report['findings'] if x.get('kind')=='invalid-option-value']
        self.assertEqual(len(findings),1)
        self.assertEqual((findings[0]['flag_line'],findings[0]['column'],findings[0]['end_column']),(9,3,11))
        self.assertNotIn('PRIVATE_TEST_TOKEN',json.dumps(report));self.assertNotIn('PRIVATE_TEST_TOKEN',finding_message(findings[0]))
        self.assertEqual(source_lint('```bash\ndemo run --format [json|yaml]\n```',specs,shell_mode='usage',strict_options=True)[0],[])

    def test_contract_digest_reextract_and_sarif(self):
        catalog,specs=self.generate();digest=catalog_scope(specs,'structured')['digest']
        self.assertEqual(catalog_scope(specs,'structured')['digest'],digest)
        altered=json.loads(json.dumps(catalog));altered['commands']['demo']['argparse_contract']['literal_choices']['--format'].append('invented')
        with self.assertRaises(ValueError):load_verified(self.snapshot,altered)
        self.source.write_text(SOURCE.replace('"json", "yaml"','"json", "xml"'))
        with self.assertRaises(ValueError):normalize_catalog(self.snapshot)
        _,new=self.generate();self.assertNotEqual(catalog_scope(new,'structured')['digest'],digest)
        (self.root/'README.md').write_text('```bash\ndemo --format=yaml run\n```\n')
        output=subprocess.run([sys.executable,str(CLI),'audit','--root',str(self.root),'--workspace-root',str(self.root),'--catalog',str(self.snapshot),'--shell-mode','structured','--strict-options','--format','sarif'],text=True,capture_output=True)
        self.assertEqual(output.returncode,1,output.stderr)
        result=json.loads(output.stdout)['runs'][0]['results'][0]
        self.assertEqual(result['ruleId'],'docflags/invalid-option-value');self.assertNotIn('yaml',json.dumps(result))

    def test_no_contract_on_dynamic_choices_or_shadowed_type(self):
        for source in (SOURCE.replace('choices=["json", "yaml"]','choices=dynamic()'),SOURCE.replace('type=str','type=custom_type'),SOURCE.replace('import argparse as ap','import argparse as ap\nstr=int')):
            self.source.write_text(source)
            self.assertEqual(analyze(self.root)[1]['commands'],{})
        self.source.write_text(SOURCE.replace('"json", "yaml"','"ghp_example", "yaml"'))
        catalog,_=self.generate();self.assertEqual(catalog['commands']['demo']['argparse_contract']['literal_choices'],{})
        self.assertNotIn('ghp_example',json.dumps(catalog))
