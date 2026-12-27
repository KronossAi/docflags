import argparse
from contextlib import redirect_stderr,redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags import normalize_catalog,source_lint,finding_message
from docflags_source_catalog import analyze
from docflags_report import inspect_document

CLI=Path(__file__).parent.parent/'docflags.py'
SOURCE='''import argparse as ap
def main(argv=None):
    p=ap.ArgumentParser(allow_abbrev=False)
    outer=p.add_mutually_exclusive_group()
    outer.add_argument("--json", "-j", action="store_true")
    outer.add_argument("--yaml", "-y", action="store_true")
    sub=p.add_subparsers(dest="command", required=True)
    run=sub.add_parser("run", aliases=["r"], allow_abbrev=False)
    grp=run.add_mutually_exclusive_group(required=True)
    grp.add_argument("--fast", "-f", action="store_true")
    grp.add_argument("--slow", "-s", action="store_false")
    run.add_argument("--file")
    return p.parse_args(argv)
'''


def native(args):
    p=argparse.ArgumentParser(allow_abbrev=False)
    outer=p.add_mutually_exclusive_group();outer.add_argument('--json','-j',action='store_true');outer.add_argument('--yaml','-y',action='store_true')
    run=p.add_subparsers(dest='command',required=True).add_parser('run',aliases=['r'],allow_abbrev=False)
    grp=run.add_mutually_exclusive_group(required=True);grp.add_argument('--fast','-f',action='store_true');grp.add_argument('--slow','-s',action='store_false')
    run.add_argument('--file')
    with redirect_stderr(StringIO()),redirect_stdout(StringIO()):
        try:p.parse_args(args)
        except SystemExit as exc:return exc.code
    return 0


class ExclusiveContractTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        (self.root/'setup.cfg').write_text('[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n');self.source=self.root/'cli.py';self.source.write_text(SOURCE);self.path=self.root/'catalog.json'

    def generate(self):
        r,c=analyze(self.root);self.assertEqual(r['entrypoints'][0]['status'],'exportable-static-subset')
        self.path.write_text(json.dumps(c));return c,normalize_catalog(self.path)

    def test_native_mutual_exclusion_required_and_aliases(self):
        catalog,specs=self.generate();self.assertEqual(catalog['commands']['demo run']['argparse_contract']['exclusive_groups'],[{'required':True,'actions':[{'flag':'--fast','aliases':['--fast','-f']},{'flag':'--slow','aliases':['--slow','-s']}]}])
        cases=[
            (['run','--fast'],None,None,0),
            (['-j','r','-s'],None,None,0),
            (['--json','-j','r','--fast','-f'],None,None,0),
            (['--json','--yaml','run','--fast'],'conflicting-options','demo',2),
            (['run','--fast','-s'],'conflicting-options','demo run',2),
            (['r','-s','-f'],'conflicting-options','demo r',2),
            (['run'],'missing-required-option-group','demo run',2),
            (['--yaml','r','--file','example'],'missing-required-option-group','demo r',2),
            (['run','--help'],None,None,0),
            (['run','--fast','--help','--slow'],None,None,0),
            (['--help','run','--fast','--slow'],None,None,0),
        ]
        for args,kind,scope,code in cases:
            with self.subTest(args=args):
                self.assertEqual(native(args),code)
                doc='```bash\ndemo '+' '.join(args)+'\n```'
                found,n=source_lint(doc,specs,shell_mode='structured',strict_options=True);self.assertEqual(n,1)
                if kind:
                    self.assertEqual([(x['kind'],x['command']) for x in found],[(kind,scope)])
                    self.assertTrue(found[0]['related_options']);self.assertIn(found[0]['related_options'][0],finding_message(found[0]))
                else:self.assertEqual(found,[])
                self.assertFalse(any(f.get('kind') in ('conflicting-options','missing-required-option-group') for f in source_lint(doc,specs,shell_mode='structured')[0]))

    def test_required_group_must_be_satisfied_before_terminator(self):
        _,specs=self.generate()
        for args,expected in (('r -- --fast','contract-abstained'),
                              ('run -s -- --fast','explicit-end-of-options'),
                              ('run -s -f -- payload','conflicting-options')):
            states=[]
            source_lint('~~~sh\ndemo '+args+'\n~~~',specs,shell_mode='structured',
                        strict_options=True,on_check_status=lambda _,state:states.append(state))
            self.assertEqual(states,[expected])

    def test_groups_with_uncertain_semantics_remain_spelling_only(self):
        variants=(SOURCE.replace('"--fast", "-f", action="store_true"','"--fast", "-f", action="store_true", default=True'),
                  SOURCE.replace('run.add_argument("--file")','run.set_defaults(fast=True)\n    run.add_argument("--file")'),
                  SOURCE.replace('"--slow", "-s", action="store_false"','"--slow", "-s"'))
        for source in variants:
            self.source.write_text(source);catalog,specs=self.generate()
            self.assertNotIn('exclusive_groups',catalog['commands']['demo run']['argparse_contract'])
            self.assertEqual(source_lint('```bash\ndemo run\n```',specs,shell_mode='structured',strict_options=True)[0],[])
        self.source.write_text(SOURCE.replace('grp=run.add_mutually_exclusive_group(required=True)','grp=run.add_argument_group("regular")'))
        catalog,specs=self.generate();self.assertNotIn('exclusive_groups',catalog['commands']['demo run']['argparse_contract'])
        self.assertEqual(source_lint('```bash\ndemo run --fast --slow\n```',specs,shell_mode='structured',strict_options=True)[0],[])

    def test_no_guessing_from_opaque_or_positional_and_report(self):
        _,specs=self.generate();docs='''```bash
demo run --file "$TOKEN"
demo run -- --fast
demo run -fs
demo run --unknown
demo run --fast \\
    --slow
```
'''
        report=inspect_document(docs,specs,shell_mode='structured',strict_options=True,quoted_variables=True)
        found=[f for f in report['findings'] if f.get('kind') in ('conflicting-options','missing-required-option-group')];self.assertEqual(len(found),1)
        self.assertEqual((found[0]['flag_line'],found[0]['column'],found[0]['related_options']),(7,5,['--fast']))
        self.assertNotIn('TOKEN',json.dumps(report))
        (self.root/'README.md').write_text('```bash\ndemo run --fast --slow\ndemo run\n```')
        p=subprocess.run([sys.executable,str(CLI),'audit','--root',str(self.root),'--workspace-root',str(self.root),'--catalog',str(self.path),'--shell-mode','structured','--strict-options','--format','sarif'],text=True,capture_output=True)
        self.assertEqual(p.returncode,1,p.stderr);results=json.loads(p.stdout)['runs'][0]['results']
        self.assertEqual([x['ruleId'] for x in results],['docflags/conflicting-options','docflags/missing-required-option-group'])
        self.assertIn('--fast',results[0]['message']['text'])
