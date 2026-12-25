import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags import normalize_catalog, source_lint
from docflags_commander import analyze
from docflags_discovery import discover

CLI=Path(__file__).parent.parent/"docflags.py"
SOURCE="""const { Command } = require('commander');
const program = new Command();
program.name('demo').version('1.0').option('-c, --config <file>').option('--no-color');
program.command('run').alias('r').option('--force').option('-o, --output <file>').action(() => {});
program.parse(process.argv);
"""
MANIFEST={"name":"demo","bin":"cli.cjs","dependencies":{"commander":"14.0.3"}}


class CommanderTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.put("package.json",json.dumps(MANIFEST))
        self.put("cli.cjs",SOURCE)

    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);return p

    def test_exact_native_shape_and_audit(self):
        report,catalog=analyze(self.root)
        self.assertEqual(report["summary"]["exportable_prefixes"],3)
        self.assertEqual(set(catalog["commands"]),{"demo","demo run","demo r"})
        flags=catalog["commands"]["demo run"]["options"]
        self.assertEqual(set(flags),{"-c","--config","--no-color","--version","-V","--help","-h","-o","--output","--force"})
        self.assertEqual(flags["-o"],["--output",True])
        self.assertEqual(discover(self.root,include_source=True)["javascript_source_discovery"],report)
        proc=subprocess.run([sys.executable,str(CLI),"source-catalog","--root",str(self.root),"--format","catalog"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(proc.stdout),catalog)
        path=self.put("source-catalog.json",proc.stdout)
        specs=normalize_catalog(path)
        doc="\x60\x60\x60bash\ndemo --config foo r --force\ndemo run --config foo --output bar\ndemo run --made-up\ndemo run --version\n\x60\x60\x60"
        self.put("README.md",doc)
        findings,count=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(count,4)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(4,"--made-up")])
        p=subprocess.run([sys.executable,str(CLI),"audit","--workspace-root",str(self.root),"--root",str(self.root),"--catalog",str(path),"--shell-mode","structured","--format","json"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr)
        self.assertEqual(json.loads(p.stdout)["summary"]["findings"],1)

    def test_stale_and_forged_catalog(self):
        _,catalog=analyze(self.root)
        f=self.put("catalog.json",json.dumps(catalog))
        normalize_catalog(f)
        catalog["commands"]["demo"]["options"]["--fake"]=["--fake",False]
        f.write_text(json.dumps(catalog))
        with self.assertRaises(ValueError):normalize_catalog(f)
        _,catalog=analyze(self.root);f.write_text(json.dumps(catalog))
        self.put("cli.cjs",SOURCE+"// changed\n")
        with self.assertRaises(ValueError):normalize_catalog(f)

    def test_esm_multiple_aliases_and_asi(self):
        self.put("package.json",json.dumps(MANIFEST|{"bin":"cli.mjs","type":"module"}))
        self.put("cli.mjs",SOURCE.replace("const { Command } = require('commander');","import { Command as C } from 'commander'").replace("new Command()","new C()").replace(".alias('r')",".aliases(['r','go'])").replace(";",""))
        report,catalog=analyze(self.root)
        self.assertEqual(set(catalog["commands"]),{"demo","demo run","demo r","demo go"},report)

    def test_separate_command_registration(self):
        self.put("cli.cjs",SOURCE.replace("program.command('run').alias('r').option('--force').option('-o, --output <file>').action(() => {});","const run = new Command('run').alias('r').option('--force').option('-o, --output <file>').action(() => {});\nprogram.addCommand(run);"))
        report,cat=analyze(self.root)
        self.assertEqual(set(cat["commands"]),{"demo","demo run","demo r"},report)
        self.assertIn("--config",cat["commands"]["demo run"]["options"])

    def test_partial_and_dynamic_cases(self):
        for variant in (
            SOURCE.replace("--config <file>","--config [file]"),
            SOURCE.replace("--config <file>","--config <file...>"),
            SOURCE.replace(".alias('r')",".alias(dynamic)"),
            SOURCE.replace(".command('run')",".command('run','external')"),
            SOURCE.replace(".option('--force')",".allowUnknownOption().option('--force')"),
            SOURCE.replace(".action(() => {})",".action(() => { modify(); })"),
            SOURCE.replace("program.parse(process.argv)","program.parse(args)"),
            SOURCE.replace("program.parse(process.argv)","program.parse(process.argv); program.option('--late')"),
            SOURCE.replace(".option('--force')",".option('--config')"),
            SOURCE.replace(".option('--force')",".option('--help')"),
            SOURCE.replace("program.parse(process.argv)","if (active) program.parse(process.argv)"),
        ):
            with self.subTest(variant=variant):
                self.put("cli.cjs",variant)
                self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_comments_strings_supplemental_and_redaction(self):
        self.put("cli.cjs","""const {program}=require('commander');
const desc = "program.option('--phantom')";
const pkg = require('./package');
program.option('-a, --actual', 'description');
// program.option('--fake');
program.option('--also [file]', `description`);
program.parse();
""")
        r,c=analyze(self.root)
        self.assertEqual(c["commands"],{})
        self.assertEqual({x["flag"] for x in r["entrypoints"][0]["supplemental_literal_options"]},{"-a","--actual","--also"})
        self.assertNotIn("--phantom",json.dumps(r));self.assertNotIn("--fake",json.dumps(r))

    def test_declared_version_and_nested_package_fail_closed(self):
        self.put("package.json",json.dumps(MANIFEST|{"dependencies":{"commander":"^14.0.3"}}))
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        self.put("package.json",json.dumps(MANIFEST|{"bin":"bin/cli.cjs"}))
        self.put("bin/cli.cjs",SOURCE);self.put("bin/package.json","{}")
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        self.put("package.json",json.dumps(MANIFEST|{"overrides":{"commander":"1.0.0"}}))
        self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_symlink_and_duplicate_json(self):
        self.put("package.json",'{"name":"demo","bin":"cli.cjs","dependencies":{"commander":"14.0.3","commander":"15.1.0"}}')
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        self.put("package.json",json.dumps(MANIFEST))
        with tempfile.TemporaryDirectory() as external:
            p=Path(external)/"outside.cjs";p.write_text(SOURCE)
            (self.root/"cli.cjs").unlink()
            (self.root/"cli.cjs").symlink_to(p)
            self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_lockfile_exact_integrity_and_staleness(self):
        from docflags_commander import VERIFIED_INTEGRITIES
        self.put("package.json",json.dumps(MANIFEST|{"dependencies":{"commander":"^14.0.0"}}))
        lock={"lockfileVersion":3,"packages":{"":{"dependencies":{"commander":"^14.0.0"}},"node_modules/commander":{"version":"14.0.3","resolved":"https://registry.npmjs.org/commander/-/commander-14.0.3.tgz","integrity":VERIFIED_INTEGRITIES["14.0.3"]}}}
        self.put("package-lock.json",json.dumps(lock))
        _,cat=analyze(self.root)
        self.assertTrue(cat["commands"])
        f=self.put("catalog.json",json.dumps(cat))
        normalize_catalog(f)
        lock["packages"]["node_modules/commander"]["integrity"]="sha512-invalid"
        self.put("package-lock.json",json.dumps(lock))
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        with self.assertRaises(ValueError):normalize_catalog(f)

    def test_native_oracles(self):
        # Only the controlled fixture and independently installed exact
        # Commander versions are ever executed, never a scanned repository.
        locations=os.environ.get("DOCFLAGS_COMMANDER_NATIVE_DIRS","").split(os.pathsep)
        if not locations[0]:self.skipTest("native Commander fixtures not installed")
        for location in locations:
            base=Path(location)
            self.assertEqual((base/"cli.cjs").read_text(),SOURCE)
            version=json.loads((base/"node_modules/commander/package.json").read_text())["version"]
            self.put("package.json",json.dumps(MANIFEST|{"dependencies":{"commander":version}}))
            catalog=analyze(self.root)[1]
            self.assertTrue(catalog["commands"])
            for args,ok in [(["--config","foo","r","--force"],True),(["run","--config","foo","--force"],True),(["run","--version"],True),(["run","--made-up"],False)]:
                run=subprocess.run(["node",str(base/"cli.cjs"),*args],capture_output=True,text=True,timeout=10)
                self.assertEqual(run.returncode==0,ok,run.stderr)
