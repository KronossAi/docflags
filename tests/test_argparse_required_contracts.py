"""Native controls for closed subcommand and required option contracts."""
import argparse
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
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
    p.add_argument("--account", "-a", required=True)
    p.add_argument("--version", action="version", version="1.0")
    children=p.add_subparsers(dest="command", required=True)
    run=children.add_parser("run", aliases=["r"], allow_abbrev=False)
    run.add_argument("--output", "-o", required=True)
    run.add_argument("--feature", action=ap.BooleanOptionalAction, required=True)
    nested=run.add_subparsers(dest="task", required=True)
    task=nested.add_parser("task", aliases=["t"])
    return p.parse_args(argv)
'''


def native(args):
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--account','-a',required=True)
    p.add_argument('--version',action='version',version='1.0')
    run=p.add_subparsers(dest='command',required=True).add_parser('run',aliases=['r'],allow_abbrev=False)
    run.add_argument('--output','-o',required=True)
    run.add_argument('--feature',action=argparse.BooleanOptionalAction,required=True)
    run.add_subparsers(dest='task',required=True).add_parser('task',aliases=['t'])
    with redirect_stderr(StringIO()),redirect_stdout(StringIO()):
        try:p.parse_args(args)
        except SystemExit as exc:return exc.code
    return 0


class RequiredContractTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        (self.root/'setup.cfg').write_text('[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n')
        self.source=self.root/'cli.py';self.source.write_text(SOURCE)
        self.path=self.root/'catalog.json'

    def generate(self):
        r,c=analyze(self.root);self.assertEqual(r['entrypoints'][0]['status'],'exportable-static-subset')
        self.path.write_text(json.dumps(c));return c,normalize_catalog(self.path)

    def test_native_missing_and_unknown_subcommands_and_option_requirements(self):
        catalog,specs=self.generate()
        self.assertEqual(catalog['commands']['demo']['argparse_contract']['required_options'],[{'flag':'--account','aliases':['--account','-a']}])
        self.assertEqual(catalog['commands']['demo r']['argparse_contract']['required_options'][0],{'flag':'--feature','aliases':['--feature','--no-feature']})
        cases=[
            (['-a','ac','r','-o','file','--no-feature','t'],None,None,0),
            (['--account=ac','run','--output=file','--feature','task'],None,None,0),
            (['--account','ac'],'missing-subcommand','demo',2),
            (['--account','ac','typo'],'unknown-subcommand','demo',2),
            (['--account','ac','run','--feature','task'],'missing-required-option','demo run',2),
            (['--account','ac','run','--output','file','task'],'missing-required-option','demo run',2),
            (['run','--output','file','--no-feature','task'],'missing-required-option','demo',2),
            (['--account','ac','run','--output','file','--feature'],'missing-subcommand','demo run',2),
            (['--account','ac','r','--output','file','--feature','unknown'],'unknown-subcommand','demo r',2),
            (['--help'],None,None,0),
            (['--version'],None,None,0),
            (['run','--help'],None,None,0),
            (['run','task','--help'],None,None,0),
        ]
        for args,kind,scope,code in cases:
            with self.subTest(args=args):
                self.assertEqual(native(args),code)
                doc='```bash\ndemo '+' '.join(args)+'\n```\n'
                found,n=source_lint(doc,specs,shell_mode='structured',strict_options=True)
                self.assertEqual(n,1)
                if kind:self.assertEqual([(x['kind'],x['command']) for x in found],[(kind,scope)])
                else:self.assertEqual(found,[])
                self.assertFalse(any(f.get('kind') in ('unknown-subcommand','missing-subcommand','missing-required-option') for f in source_lint(doc,specs,shell_mode='structured')[0]))

    def test_physical_position_no_token_leak_and_uncertain_cases(self):
        _,specs=self.generate()
        doc='''```bash
demo --account "$SECRET"
demo --account ac <subcommand>
demo --account ac --
demo --account ac COMMAND
demo --account ac -z unknown
demo --account ac \\
  long-private-value
```
```powershell
demo --account ac
```
'''
        report=inspect_document(doc,specs,shell_mode='structured',strict_options=True,quoted_variables=True)
        contract=[x for x in report['findings'] if x.get('kind') in ('unknown-subcommand','missing-subcommand','missing-required-option')]
        self.assertEqual(len(contract),1);finding=contract[0]
        self.assertEqual((finding['kind'],finding['flag_line'],finding['column'],finding['end_column']),('unknown-subcommand',8,3,21))
        self.assertNotIn('long-private-value',json.dumps(report));self.assertNotIn('SECRET',json.dumps(report))
        self.assertEqual(source_lint('```bash\ndemo [--account ACCOUNT]\n```',specs,shell_mode='usage',strict_options=True)[0],[])

    def test_terminator_does_not_discharge_parent_or_child_requirements(self):
        from docflags_discovery import discover, discover_projects, detection_exit
        self.source.write_text(SOURCE.replace('    return p.parse_args(argv)',
                                              '    task.add_argument("paths", nargs="*")\n    return p.parse_args(argv)'))
        for args,code in (('-a ac r -o file --no-feature t -- --invented',0),
                          ('r -o file --feature t -- --account ac',2),
                          ('-a ac run --feature task -- --output file',2),
                          ('-a ac run -o file task -- --feature',2),
                          ('-a ac run -o file --feature -- task',2),
                          ('-a ac run --help -- ignored',0),
                          ('-a ac run --output -- ignored',1)):
            with self.subTest(args=args):
                (self.root/'README.md').write_text('~~~sh\ndemo '+args+'\n~~~\n')
                report=discover(self.root,interpret=True)
                self.assertEqual(detection_exit(report),code)
                self.assertEqual(discover_projects(self.root)['exit_code'],code)
                if code==2:
                    self.assertEqual(report['interpretation']['findings'],[])
                    self.assertEqual(report['resolution_plan']['summary']['unresolved_records'],1)

    def test_optional_or_indeterminate_subparser_abstains_and_snapshot_rechecked(self):
        self.source.write_text(SOURCE.replace('dest="command", required=True','dest="command", required=False'))
        _,specs=self.generate()
        self.assertEqual(source_lint('```bash\ndemo --account ac unknown\n```',specs,shell_mode='structured',strict_options=True)[0],[])
        self.source.write_text(SOURCE.replace('dest="command", required=True','dest="command", required=dynamic()'))
        self.assertEqual(analyze(self.root)[1]['commands'],{})
        self.source.write_text(SOURCE.replace('children=p.add_subparsers','p.add_argument("input",nargs="?")\n    children=p.add_subparsers'))
        self.assertEqual(analyze(self.root)[1]['commands'],{})
        self.source.write_text(SOURCE);self.generate()
        self.source.write_text(SOURCE.replace('"--account", "-a", required=True','"--account", "-a", required=False'))
        with self.assertRaises(ValueError):normalize_catalog(self.path)

    def test_sarif_distinct_rules_and_occurrence_locations(self):
        self.generate();(self.root/'README.md').write_text('''```bash
demo --account ac unknown
demo --account ac
demo run --output file --feature task
```
''')
        p=subprocess.run([sys.executable,str(CLI),'audit','--root',str(self.root),'--workspace-root',str(self.root),'--catalog',str(self.path),'--shell-mode','structured','--strict-options','--format','sarif'],text=True,capture_output=True)
        self.assertEqual(p.returncode,1,p.stderr);results=json.loads(p.stdout)['runs'][0]['results']
        self.assertEqual([x['ruleId'] for x in results],['docflags/unknown-subcommand','docflags/missing-subcommand','docflags/missing-required-option'])
        self.assertEqual(results[0]['locations'][0]['physicalLocation']['region']['startColumn'],19)
