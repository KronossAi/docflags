import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags import normalize_catalog, source_lint
from docflags_discovery import discover
from docflags_source_catalog import analyze

CLI=Path(__file__).parent.parent/"docflags.py"
CLI_SOURCE='''from .parser import build_parser
def main(argv=None):
    parser=build_parser()
    return parser.parse_args(argv)
'''
PARSER='''import argparse as ap
from .options import add_common
def build_parser():
    p=ap.ArgumentParser(allow_abbrev=False)
    add_common(p)
    subs=p.add_subparsers(dest="command")
    run=subs.add_parser("run",aliases=["r"],allow_abbrev=False)
    add_common(run)
    run.add_argument("--force",action=ap.BooleanOptionalAction)
    return p
'''
OPTIONS='''def add_common(parser):
    parser.add_argument("-o","--output")
    parser.add_argument("--quiet",action="store_true")
'''


class ArgparseFactoryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.put("setup.cfg","[options.entry_points]\nconsole_scripts =\n  demo = pkg.cli:main\n")
        self.put("src/pkg/__init__.py",'"""Demo package."""\n')
        self.put("src/pkg/cli.py",CLI_SOURCE)
        self.put("src/pkg/parser.py",PARSER)
        self.put("src/pkg/options.py",OPTIONS)

    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding="utf-8");return p

    def test_cross_module_export_audit_and_provenance(self):
        r,c=analyze(self.root)
        row=r["entrypoints"][0]
        self.assertEqual(row["status"],"exportable-static-subset")
        self.assertEqual(row["construction"],"local-factory-graph")
        self.assertEqual({x["file"] for x in row["source_dependencies"]},{"src/pkg/__init__.py","src/pkg/cli.py","src/pkg/parser.py","src/pkg/options.py"})
        self.assertEqual(set(c["commands"]),{"demo","demo run","demo r"})
        self.assertEqual(c["commands"]["demo run"]["source"]["file"],"src/pkg/parser.py")
        option=next(o for o in row["scopes"][1]["options"] if o["flag"]=="--output")
        self.assertEqual(option["source"]["file"],"src/pkg/options.py")
        self.assertEqual(discover(self.root,include_source=True)["source_discovery"],r)
        p=subprocess.run([sys.executable,str(CLI),"source-catalog","--root",str(self.root),"--format","catalog"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(p.stdout),c)
        path=self.put("catalog.json",p.stdout);specs=normalize_catalog(path)
        doc="```bash\ndemo --output x r --no-force\ndemo run --out x\ndemo run --missing\n```"
        self.put("README.md",doc)
        findings,n=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(n,3)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(3,"--out"),(4,"--missing")])
        p=subprocess.run([sys.executable,str(CLI),"audit","--workspace-root",str(self.root),"--root",str(self.root),"--catalog",str(path),"--shell-mode","structured","--format","json"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr)
        self.assertEqual(json.loads(p.stdout)["summary"]["findings"],2)
        self.put("src/pkg/options.py",OPTIONS+"\n# source changed\n")
        with self.assertRaises(ValueError):normalize_catalog(path)

    def test_same_module_factory_and_delegated_parse(self):
        self.put("src/pkg/cli.py",'''from argparse import ArgumentParser
def add_flags(p):
    p.add_argument("--count",type=int)
    p.add_argument("--quiet",action="store_true")
def create():
    p=ArgumentParser()
    add_flags(p)
    return p
def parse(p):
    return p.parse_args()
def main():
    return parse(create())
'''.replace("return parse(create())","p=create()\n    return parse(p)"))
        r,c=analyze(self.root)
        self.assertEqual(r["entrypoints"][0]["status"],"exportable-static-subset")
        self.assertEqual(c["commands"]["demo"]["options"],{"--help":["--help",False],"-h":["--help",False],"--count":["--count",True],"--quiet":["--quiet",False]})

    def test_nested_factory_and_local_parser_import(self):
        self.put("src/pkg/cli.py",'''def construct():
    import argparse as ap
    return ap.ArgumentParser(add_help=False)
def configure():
    p=construct()
    p.add_argument("--name")
    return p
def main():
    return configure().parse_args()
''')
        r,c=analyze(self.root)
        self.assertEqual(r["entrypoints"][0]["status"],"exportable-static-subset")
        self.assertEqual(c["commands"]["demo"]["options"],{"--name":["--name",True]})

    def test_factory_unsafe_graphs_fail_closed(self):
        parser=self.root/"src/pkg/parser.py";options=self.root/"src/pkg/options.py"
        for variant in (
            PARSER.replace("add_common(p)","if condition:\n        add_common(p)"),
            PARSER.replace("add_common(p)","dynamic(p)"),
            PARSER.replace("return p","return build_parser()"),
            PARSER.replace("return p","return p.parse_args()"),
            PARSER.replace("p=ap.ArgumentParser","p=ap.ArgumentParser").replace("add_common(p)","add_common(p)\n    p=other()"),
            PARSER.replace('action=ap.BooleanOptionalAction','action=make_action()'),
            PARSER.replace('allow_abbrev=False','allow_abbrev=dynamic',1),
            PARSER.replace("def build_parser():","def build_parser(x=dynamic()):"),
            "import external\n"+PARSER,
            PARSER+"\nap.ArgumentParser=malicious\n",
        ):
            with self.subTest(variant=variant):
                parser.write_text(variant)
                self.assertEqual(analyze(self.root)[1]["commands"],{})
        parser.write_text(PARSER)
        options.write_text(OPTIONS+"\n    escape(parser)\n")
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        options.write_text(OPTIONS)
        self.put("src/pkg/__init__.py","run_arbitrary_code()\n")
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        self.put("src/pkg/__init__.py","")
        self.put("src/pkg/cli.py",CLI_SOURCE.replace("return parser.parse_args(argv)","args=parser.parse_args(argv)\n    parser.add_argument('--late')\n    return args"))
        self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_parameterized_factory_literal_arguments_and_native_oracle(self):
        self.put("src/pkg/parser.py",'''import argparse as ap
from .options import register
def build_parser():
    p=ap.ArgumentParser(allow_abbrev=False)
    prefix="--shared"
    register(p,prefix,"store")
    subs=p.add_subparsers(dest="command")
    run=subs.add_parser("run",allow_abbrev=False)
    register(run,"--force","store_true")
    register(run,"--count","append")
    return p
''')
        self.put("src/pkg/options.py",'''def declare(p,name,action):
    p.add_argument(name,action=action)
def register(p,name,action):
    declare(p,name,action)
''')
        report,catalog=analyze(self.root)
        self.assertEqual(report["entrypoints"][0]["status"],"exportable-static-subset")
        expected={"demo":{"--shared":True,"-h":False,"--help":False},
                  "demo run":{"--force":False,"--count":True,"-h":False,"--help":False}}
        self.assertEqual({name:{flag:shape[1] for flag,shape in row["options"].items()} for name,row in catalog["commands"].items()},expected)
        script='''import argparse,json
from pkg.parser import build_parser
p=build_parser()
sub=next(a for a in p._actions if isinstance(a,argparse._SubParsersAction))
def flags(parser): return {f:a.nargs!=0 for a in parser._actions for f in a.option_strings}
print(json.dumps({"demo":flags(p),"demo run":flags(sub.choices["run"])}))
'''
        import os
        env={**os.environ,"PYTHONPATH":str(self.root/"src"),"PYTHONDONTWRITEBYTECODE":"1"}
        p=subprocess.run([sys.executable,"-c",script],cwd=self.root,env=env,capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(p.stdout),expected)
        snapshot=self.put("catalog.json",json.dumps(catalog))
        found,checked=source_lint("```bash\ndemo --shared x run --force --count 1\ndemo run --invented\n```",normalize_catalog(snapshot),shell_mode="structured")
        self.assertEqual(checked,2)
        self.assertEqual([x["flag"] for x in found],["--invented"])

    def test_parameterized_factory_fail_closed(self):
        template='''import argparse
def reg(p,name,action):
    p.add_argument(name,action=action)
def main(argv=None):
    p=argparse.ArgumentParser()
    name="--yes"
    reg(p,name,"store_true")
    return p.parse_args(argv)
'''
        p=self.put("src/pkg/cli.py",template)
        self.assertTrue(analyze(self.root)[1]["commands"])
        variants=[
            template.replace('reg(p,name,"store_true")','reg(p,other(),"store_true")'),
            template.replace('reg(p,name,"store_true")','name="--no"\n    reg(p,name,"store_true")'),
            template.replace('reg(p,name,"store_true")','reg(p,name,action="store_true")'),
            template.replace('reg(p,name,"store_true")','reg(p,*args)'),
            template.replace('p.add_argument(name,action=action)','name="--different"\n    p.add_argument(name,action=action)'),
            template.replace('return p.parse_args(argv)','argv="fixed"\n    return p.parse_args(argv)'),
            template.replace('return p.parse_args(argv)','return p.parse_args(name)'),
        ]
        for variant in variants:
            with self.subTest(variant=variant):
                p.write_text(variant)
                self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_import_alias_and_stale_initializer(self):
        self.put("src/pkg/cli.py","import pkg.parser as local\ndef main():\n    return local.build_parser().parse_args()\n")
        _,c=analyze(self.root)
        self.assertEqual(set(c["commands"]),{"demo","demo run","demo r"})
        path=self.put("catalog.json",json.dumps(c))
        normalize_catalog(path)
        self.put("src/pkg/__init__.py",'"""Changed."""\n')
        with self.assertRaises(ValueError):normalize_catalog(path)

    def test_split_package_roots_and_reserved_module_binding(self):
        (self.root/"src/pkg/cli.py").unlink()
        self.put("pkg/cli.py",CLI_SOURCE)
        self.put("pkg/__init__.py","")
        # A regular package cannot silently merge its root and src copies.
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        (self.root/"pkg/cli.py").unlink()
        (self.root/"pkg/__init__.py").unlink()
        self.put("src/pkg/cli.py",CLI_SOURCE)
        self.put("src/pkg/__init__.py",'__name__="__main__"\n')
        self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_controlled_native_argparse_oracle(self):
        # Only execute the controlled fixture authored above, in a fresh
        # interpreter. Scanning any other repository remains read-only.
        code='''import json,argparse
from pkg.parser import build_parser
p=build_parser()
def extract(parser):
    return {flag:not isinstance(a,(argparse._HelpAction,argparse._StoreTrueAction,argparse.BooleanOptionalAction)) for a in parser._actions for flag in a.option_strings}
sub=next(a for a in p._actions if isinstance(a,argparse._SubParsersAction))
print(json.dumps({"demo":extract(p),"demo run":extract(sub.choices["run"]),"demo r":extract(sub.choices["r"])}))
'''
        import os
        env={**os.environ,"PYTHONPATH":str(self.root/"src"),"PYTHONDONTWRITEBYTECODE":"1"}
        p=subprocess.run([sys.executable,"-c",code],cwd=self.root,env=env,capture_output=True,text=True,check=True)
        _,catalog=analyze(self.root)
        expected={k:{flag:spec[1] for flag,spec in v["options"].items()} for k,v in catalog["commands"].items()}
        self.assertEqual(json.loads(p.stdout),expected)
        p=subprocess.run([sys.executable,"-c","from pkg.cli import main; main(['--output','x','r','--no-force'])"],cwd=self.root,env=env,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
