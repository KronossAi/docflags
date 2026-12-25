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
raise RuntimeError("MUST NEVER RUN")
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
