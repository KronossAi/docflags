import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags import normalize_catalog, source_lint
from docflags_source_catalog import analyze, load_verified


CLI = Path(__file__).parent.parent/"docflags.py"


class StaticSourceCatalogTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)

    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding="utf-8");return p

    def fixture(self):
        self.put("setup.cfg","[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n")
        return self.put("src/cli.py",'''import argparse as ap
# Analyzed as text only.
def main():
    parser = ap.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--global-option")
    subs = parser.add_subparsers(dest="command")
    run = subs.add_parser("run", aliases=["r"], allow_abbrev=True)
    group = run.add_argument_group("options")
    group.add_argument("-o", "--output")
    run.add_argument("--feature", action=ap.BooleanOptionalAction)
    run.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    return args
''')

    def test_export_and_real_audit_scopes(self):
        self.fixture()
        report,catalog=analyze(self.root)
        self.assertEqual(report["entrypoints"][0]["status"],"exportable-static-subset")
        self.assertEqual(sorted(catalog["commands"]),["demo","demo r","demo run"])
        from docflags_discovery import discover
        self.assertEqual(discover(self.root,include_source=True)["source_discovery"],report)
        self.assertEqual(catalog["commands"]["demo run"]["options"]["--no-feature"],["--no-feature",False])
        generated=subprocess.run([sys.executable,str(CLI),"source-catalog","--root",str(self.root),"--format","catalog"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(generated.stdout),catalog)
        path=self.put("source-catalog.json",generated.stdout)
        specs=normalize_catalog(path)
        doc="```bash\ndemo --global-option x run --output out --no-feature\ndemo r --out out\ndemo run --global-option x\ndemo run --bogus\ndemo unknown --payload\ndemo --glob x\n```\n"
        self.put("README.md",doc)
        findings,n=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(n,6)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(4,"--global-option"),(5,"--bogus"),(7,"--glob")])
        p=subprocess.run([sys.executable,str(CLI),"audit","--workspace-root",str(self.root),"--root",str(self.root),"--catalog",str(path),"--shell-mode","structured","--format","json"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr)
        self.assertEqual(json.loads(p.stdout)["summary"]["findings"],3)

    def test_stale_and_forged_catalog(self):
        path=self.fixture();_,catalog=analyze(self.root)
        snapshot=self.put("catalog.json",json.dumps(catalog))
        altered=json.loads(json.dumps(catalog));altered["commands"]["demo"]["options"]["--invented"]=["--invented",False]
        with self.assertRaises(ValueError):load_verified(snapshot,altered)
        path.write_text(path.read_text()+"\n# source changed\n")
        with self.assertRaises(ValueError):normalize_catalog(snapshot)

    def test_direct_parser_does_not_bypass_module_or_package_proof(self):
        code="import argparse\ndef main(argv=None):\n    p=argparse.ArgumentParser()\n    p.add_argument('--flag',action='store_true')\n    return p.parse_args(argv)\n"
        self.put("setup.cfg","[options.entry_points]\nconsole_scripts =\n  demo = pkg.cli:main\n")
        file=self.put("pkg/cli.py",code)
        init=self.put("pkg/__init__.py",'"""Inert package."""\n')
        report,catalog=analyze(self.root)
        self.assertEqual(report["entrypoints"][0]["construction"],"closed-direct-parser")
        self.assertEqual({row["file"] for row in catalog["commands"]["demo"]["source_dependencies"]},{"pkg/cli.py","pkg/__init__.py"})
        snapshot=self.put("catalog.json",json.dumps(catalog));normalize_catalog(snapshot)
        init.write_text('"""Changed package."""\n')
        with self.assertRaises(ValueError):normalize_catalog(snapshot)
        # The source reader never executes this sentinel even though the
        # registration itself remains visible as positive evidence.
        init.write_text('raise RuntimeError("MUST NEVER RUN")')
        report,catalog=analyze(self.root)
        self.assertEqual(catalog["commands"],{})
        self.assertEqual(report["entrypoints"][0]["status"],"partial-evidence")
        self.assertIn("--flag",json.dumps(report))
        init.write_text('')
        shadow=self.put("argparse.py","raise RuntimeError('not stdlib')")
        r,c=analyze(self.root);self.assertEqual(c["commands"],{})
        self.assertIn("local-argparse-shadow",r["entrypoints"][0]["issues"])
        shadow.unlink()
        for variant in (
            'raise RuntimeError("MUST NEVER RUN")\n'+code,
            'import unknown_dependency\n'+code,
            code.replace('return p.parse_args(argv)','argv=["fixed"]\n    return p.parse_args(argv)'),
            code.replace('return p.parse_args(argv)','argv="fixed"\n    return p.parse_args(argv)'),
            code.replace('return p.parse_args(argv)','return p.parse_args(p)'),
            code.replace('def main(argv=None)','def main(argv=[])'),
        ):
            with self.subTest(variant=variant):
                file.write_text(variant);r,c=analyze(self.root)
                self.assertEqual(c["commands"],{})
                self.assertEqual(r["entrypoints"][0]["status"],"partial-evidence")

    def test_dynamic_arity_and_parser_mutation_not_exported(self):
        self.put("setup.cfg","[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n")
        for code in (
            'p = argparse.ArgumentParser(add_help=dynamic)\n    p.add_argument("--name")',
            'p = argparse.ArgumentParser()\n    p.add_argument("--name", action=dynamic)',
            'p = argparse.ArgumentParser()\n    p.add_argument("--name", nargs="*")',
            'p = argparse.ArgumentParser()\n    add_external_options(p)\n    p.add_argument("--name")',
            'p = argparse.ArgumentParser()\n    if condition:\n        p.add_argument("--conditional")\n    p.add_argument("--name")',
        ):
            self.put("cli.py","import argparse\ndef main():\n    "+code+"\n    p.parse_args()\n")
            report,catalog=analyze(self.root)
            self.assertEqual(catalog["commands"],{},code)
            self.assertEqual(report["entrypoints"][0]["status"],"partial-evidence")
        self.put("cli.py","from argparse import ArgumentParser as AP\ndef main():\n    p = argparse.ArgumentParser()\n    p.add_argument('--fake')\n    p.parse_args()\n")
        self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_click_evidence_and_wrapper(self):
        self.put("setup.cfg","[options.entry_points]\nconsole_scripts =\n  demo = cli:wrapper\n")
        self.put("cli.py",'''import click
@click.command(context_settings={"help_option_names":["-h","--help"]})
@click.option("-n","--name",type=str)
@click.option("--color/--no-color",is_flag=True)
@click.option("--custom",type=make_custom_type())
@click.version_option()
def main(): raise RuntimeError("never run")
def wrapper():
    main()
''')
        report,catalog=analyze(self.root)
        r=report["entrypoints"][0];self.assertEqual(r["framework"],"click")
        self.assertEqual(r["status"],"partial-evidence");self.assertEqual(catalog["commands"],{})
        flags={x["flag"]:x["takes_value"] for x in r["scopes"][0]["options"]}
        self.assertEqual(flags,{"-h":False,"--help":False,"-n":True,"--name":True,"--color":False,"--no-color":False,"--custom":None,"--version":False})

    def test_limits_fail_closed(self):
        from unittest.mock import patch
        self.fixture()
        with patch("docflags_source_catalog.MAX_TOTAL_OPTIONS",1):
            report,catalog=analyze(self.root)
        self.assertEqual(catalog["commands"],{})
        self.assertIn("source-discovery-limit",report["manifest_issues"])

    def test_symlink_and_invalid_target(self):
        self.put("setup.cfg","[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n  bad = ../../secret.py:main\n")
        with tempfile.TemporaryDirectory() as external:
            path=Path(external)/"outside.py";path.write_text("SECRET_VALUE")
            try:(self.root/"cli.py").symlink_to(path)
            except OSError:self.skipTest("symlink unavailable")
            report,catalog=analyze(self.root)
            self.assertEqual(catalog["commands"],{})
            self.assertNotIn("SECRET_VALUE",json.dumps(report))
            self.assertNotIn("secret.py",json.dumps(report))

    def click_fixture(self):
        self.put("setup.cfg","[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n")
        return self.put("cli.py",'''from click import group, option
@group(context_settings={"help_option_names":["-h","--help"]})
@option("--global-mode")
def main(global_mode):
    pass
@main.group("admin")
def admin():
    pass
@admin.command("run")
@option("-o","--output",type=str)
@option("--color/--no-color")
@option("-v","--verbose",count=True)
def run(output,color,verbose):
    pass
@main.command("show",add_help_option=False)
@option("--format",default="text")
def show(format):
    pass
''')

    def test_click_closed_group_export_and_audit(self):
        self.click_fixture()
        report,catalog=analyze(self.root)
        self.assertEqual(report["entrypoints"][0]["status"],"exportable-static-subset")
        commands=catalog["commands"]
        self.assertEqual(set(commands),{"demo","demo admin","demo admin run","demo show"})
        self.assertEqual(commands["demo admin run"]["options"],{
            "-h":["--help",False],"--help":["--help",False],"-o":["--output",True],"--output":["--output",True],
            "--color":["--color",False],"--no-color":["--no-color",False],"-v":["--verbose",False],"--verbose":["--verbose",False]})
        self.assertEqual(commands["demo show"]["options"],{"--format":["--format",True]})
        path=self.put("source.json",json.dumps(catalog))
        specs=normalize_catalog(path)
        doc='''```bash
demo --global-mode x admin run --output result --no-color -v
demo admin run --global-mode x
demo admin run --out result
demo show --help
demo admin unknown --not-a-known-option
demo admin run -h
```'''
        findings,n=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(n,6)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(3,"--global-mode"),(4,"--out"),(5,"--help")])
        self.assertEqual(load_verified(path,catalog)["demo","admin","run"]["--no-color"],("--no-color",False))

    def test_click_complete_single_command(self):
        self.put("setup.cfg","[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n")
        self.put("cli.py",'''import click as c
@c.command
@c.option("--name")
@c.option("--quiet",is_flag=True)
@c.version_option(version="1.0")
def main(name,quiet):
    pass
''')
        r,c=analyze(self.root)
        self.assertEqual(r["entrypoints"][0]["status"],"exportable-static-subset")
        self.assertEqual(c["commands"]["demo"]["options"],{"--help":["--help",False],"--name":["--name",True],"--quiet":["--quiet",False],"--version":["--version",False]})

    def test_click_dynamic_registrations_fail_closed(self):
        p=self.click_fixture()
        source=p.read_text()
        variants=[
            source+"\nmain.add_command(plugin)\n",
            source.replace("def main(global_mode):\n    pass","def main(global_mode):\n    install_plugins()"),
            source.replace('@option("--format",default="text")','@option("--format",type=make_type())'),
            source.replace('@main.command("show",add_help_option=False)','@main.command("show",context_settings={"ignore_unknown_options":True})'),
            source.replace('@main.command("show",add_help_option=False)','@main.command("show",cls=CustomCommand)'),
            source.replace('@option("--format",default="text")','@option("--format",callback=dynamic)'),
            source+"\ndef helper(x=mutate(main)):pass\n",
            source.replace('from click import group, option','from click import group, option\noption = replacement'),
            source.replace('@option("--global-mode")','@option("--global-mode",nargs=2)'),
            source.replace('@option("--global-mode")','@option("--global-mode",count=True,multiple=True)'),
            source.replace('@option("--global-mode")','@option("--global-mode",flag_value="x",is_flag=False)'),
            source.replace('@admin.command("run")','@admin.command("run")\n@custom_decorator'),
        ]
        for variant in variants:
            with self.subTest(variant=variant):
                p.write_text(variant)
                self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_click_and_typer_package_initialization_and_shadowing(self):
        fixtures=(
            ("click",'''import click
@click.command()
@click.option("--name")
def main(name):
    pass
''',"main"),
            ("typer",'''import typer
app=typer.Typer(add_completion=False)
@app.command()
def main(name: str=typer.Option("x")):
    pass
''',"app"),
        )
        for name,source,target in fixtures:
            with self.subTest(framework=name):
                self.put("setup.cfg",f"[options.entry_points]\nconsole_scripts =\n  demo = pkg.cli:{target}\n")
                self.put("pkg/cli.py",source)
                init=self.put("pkg/__init__.py",'"""Inert package."""\n')
                r,c=analyze(self.root)
                self.assertEqual(r["entrypoints"][0]["status"],"exportable-static-subset")
                self.assertIn("pkg/__init__.py",{row["file"] for row in c["commands"]["demo"]["source_dependencies"]})
                catalog=self.put("catalog.json",json.dumps(c));normalize_catalog(catalog)
                init.write_text('"""Changed."""\n')
                with self.assertRaises(ValueError):normalize_catalog(catalog)
                init.write_text('raise RuntimeError("MUST NEVER RUN")')
                r,c=analyze(self.root);self.assertEqual(c["commands"],{})
                self.assertIn("active-package-initializer",r["entrypoints"][0]["issues"])
                init.write_text('')
                shadow=self.put(name+".py",'raise RuntimeError("SHADOW")')
                r,c=analyze(self.root);self.assertEqual(c["commands"],{})
                self.assertIn("local-framework-shadow",r["entrypoints"][0]["issues"])
                shadow.unlink()

    def test_click_native_help_and_arity_oracle(self):
        # Only execute our controlled test fixture, never a scanned repository.
        try:
            import click
            from click.testing import CliRunner
        except ImportError:
            self.skipTest("optional native Click oracle not installed")
        p=self.click_fixture()
        ns={}
        exec(compile(p.read_text(),"<controlled test fixture>","exec"),ns)
        _,catalog=analyze(self.root)
        for prefix,item in catalog["commands"].items():
            cmd=ns["main"]
            context=click.Context(cmd,info_name="demo",**cmd.context_settings)
            for name in prefix.split()[1:]:
                cmd=cmd.get_command(context,name)
                child=cmd.context_class(cmd,info_name=name,parent=context,**cmd.context_settings)
                context=child
            actual={}
            for parameter in cmd.get_params(context):
                if isinstance(parameter,click.Option):
                    actual.update({flag:not (parameter.is_flag or parameter.count) for flag in [*parameter.opts,*parameter.secondary_opts]})
            self.assertEqual({flag:value[1] for flag,value in item["options"].items()},actual,prefix)
        runner=CliRunner()
        self.assertEqual(runner.invoke(ns["main"],["--global-mode","x","admin","run","--output","result","--no-color","-v"]).exit_code,0)
        self.assertNotEqual(runner.invoke(ns["main"],["admin","run","--global-mode","x"]).exit_code,0)

    def test_click_literal_types_and_script_guard(self):
        self.put("setup.cfg","[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n")
        p=self.put("cli.py",'''import click
@click.command()
@click.option("--mode",type=click.Choice(["fast","slow"],case_sensitive=False))
@click.option("--size",type=click.IntRange(1,10))
@click.option("--file",type=click.Path(exists=True,dir_okay=False))
@click.option("--color",type=click.BOOL)
def main(mode,size,file,color):
    pass
if __name__ == "__main__":
    main()
''')
        r,c=analyze(self.root)
        self.assertEqual(r["entrypoints"][0]["status"],"exportable-static-subset")
        self.assertEqual(c["commands"]["demo"]["options"],{"--help":["--help",False],**{f:[f,True] for f in ("--mode","--size","--file","--color")}})
        for old,new in (('["fast","slow"]','choices'),('1,10','1,max_size'),('exists=True','exists=check()'),('main()\n','main("--mode")\n')):
            orig=p.read_text();p.write_text(orig.replace(old,new));self.assertEqual(analyze(self.root)[1]["commands"],{});p.write_text(orig)

    def typer_source(self,code,target="app"):
        self.put("setup.cfg",f"[options.entry_points]\nconsole_scripts =\n  demo = cli:{target}\n")
        return self.put("cli.py",code)

    def test_typer_flatten_and_catalog(self):
        self.typer_source('''import typer as t
from typing import Annotated, Optional
app=t.Typer(add_completion=False,context_settings={"help_option_names":["-h","--help"]})
@app.command("ignored-name")
def run(path: str, force: bool=False, qty: int=1, output: Annotated[str,t.Option("-o","--output")]="x", limit: Optional[int]=None, debug: bool=t.Option(False,"--debug"), mode: str=t.Option("normal","--mode")):
    pass
''')
        r,c=analyze(self.root)
        self.assertEqual(r["entrypoints"][0]["framework"],"typer")
        self.assertEqual(r["entrypoints"][0]["status"],"exportable-static-subset")
        self.assertEqual(set(c["commands"]),{"demo"})
        self.assertEqual(c["commands"]["demo"]["options"],{
            "--help":["--help",False],"-h":["--help",False],"--force":["--force",False],"--no-force":["--no-force",False],
            "--qty":["--qty",True],"-o":["--output",True],"--output":["--output",True],
            "--limit":["--limit",True],"--debug":["--debug",False],"--mode":["--mode",True]})
        path=self.put("catalog.json",json.dumps(c))
        specs=normalize_catalog(path)
        findings,n=source_lint("```bash\ndemo input --output result --no-force\ndemo input --out result\n```",specs,shell_mode="structured")
        self.assertEqual(n,2)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(3,"--out")])

    def typer_group_fixture(self):
        return self.typer_source('''import typer
from typing import Annotated
app=typer.Typer(add_completion=False,context_settings={"help_option_names":["-h","--help"]})
admin=typer.Typer()
@app.callback()
def root(ctx: typer.Context, verbose: bool=False):
    pass
@app.command("show")
def show(format: str="text"):
    pass
@admin.command("run")
def run(name: Annotated[str,typer.Option("-n","--name")], enabled: bool=typer.Option(True,"--enable/--disable"), repeats: int=typer.Option(0,"-v",count=True), tags: Annotated[list[str],typer.Option("--tag")]=[]):
    pass
app.add_typer(admin,name="admin")
def main():
    app()
''',"main")

    def test_typer_nested_group_wrapper_and_oracle(self):
        p=self.typer_group_fixture()
        report,c=analyze(self.root)
        self.assertEqual(report["entrypoints"][0]["status"],"exportable-static-subset")
        self.assertEqual(set(c["commands"]),{"demo","demo show","demo admin","demo admin run"})
        self.assertEqual(c["commands"]["demo admin run"]["options"],{
            "-h":["--help",False],"--help":["--help",False],
            "-n":["--name",True],"--name":["--name",True],"--enable":["--enable",False],"--disable":["--disable",False],"-v":["-v",False],"--tag":["--tag",True]})
        path=self.put("catalog.json",json.dumps(c));specs=normalize_catalog(path)
        doc="```bash\ndemo --verbose admin run --name x --disable -v\ndemo admin run --verbose\ndemo admin run --not-real\n```"
        findings,n=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(n,3)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(3,"--verbose"),(4,"--not-real")])
        p.write_text(p.read_text()+"\n# source edited\n")
        with self.assertRaises(ValueError):normalize_catalog(path)

    def test_typer_direct_run_wrapper(self):
        self.typer_source('''import typer
def run(path: str, count: int=3, force: bool=False):
    pass
def main():
    typer.run(run)
''',"main")
        r,c=analyze(self.root)
        self.assertEqual(r["entrypoints"][0]["status"],"exportable-static-subset")
        self.assertEqual(c["commands"]["demo"]["options"],{"--help":["--help",False],"--count":["--count",True],"--force":["--force",False],"--no-force":["--no-force",False]})

    def test_typer_dynamic_and_completion_fail_closed(self):
        p=self.typer_group_fixture();original=p.read_text()
        variants=[
            original.replace("add_completion=False,",""),
            original.replace("def root(ctx: typer.Context, verbose: bool=False):\n    pass","def root(ctx: typer.Context, verbose: bool=False):\n    mutate()"),
            original.replace('name="admin"','name=dynamic'),
            original.replace('format: str="text"','format: tuple[str,int]=("text",2)'),
            original.replace('format: str="text"','format: str=typer.Option("text",callback=custom)'),
            original.replace('format: str="text"','format: str=dynamic()'),
            original+'\napp.command()(external)\n',
            original+'\nadmin.add_typer(app,name="cycle")\n',
            original.replace('app=typer.Typer(','app=typer.Typer(cls=Custom,'),
            original.replace('def main():\n    app()','def main():\n    configure()\n    app()'),
        ]
        for variant in variants:
            with self.subTest(variant=variant):
                p.write_text(variant)
                self.assertEqual(analyze(self.root)[1]["commands"],{})
        p.write_text(variants[0]);r,_=analyze(self.root)
        self.assertEqual(r["entrypoints"][0]["status"],"partial-evidence")
        self.assertIn("typer-completion-arity-unresolved",r["entrypoints"][0]["issues"])

    def test_typer_native_oracle(self):
        try:
            import typer
            from typer.main import get_command
            from typer.testing import CliRunner
        except ImportError:
            self.skipTest("optional native Typer oracle not installed")
        p=self.typer_group_fixture()
        ns={};exec(compile(p.read_text(),"<controlled test fixture>","exec"),ns)
        _,catalog=analyze(self.root)
        root=get_command(ns["app"])
        for prefix,item in catalog["commands"].items():
            cmd=root;ctx=cmd.context_class(cmd,info_name="demo",**cmd.context_settings)
            for name in prefix.split()[1:]:
                cmd=cmd.get_command(ctx,name)
                ctx=cmd.context_class(cmd,info_name=name,parent=ctx,**cmd.context_settings)
            actual={}
            for parameter in cmd.get_params(ctx):
                if hasattr(parameter, "is_flag"):
                    actual.update({flag:not (parameter.is_flag or parameter.count) for flag in [*parameter.opts,*parameter.secondary_opts]})
            self.assertEqual({flag:value[1] for flag,value in item["options"].items()},actual,prefix)
        runner=CliRunner()
        self.assertEqual(runner.invoke(ns["app"],["--verbose","admin","run","--name","x","--disable","-v"]).exit_code,0)
        self.assertNotEqual(runner.invoke(ns["app"],["admin","run","--verbose"]).exit_code,0)
