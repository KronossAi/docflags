import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags import normalize_catalog, source_lint
from docflags_yargs import analyze, VERIFIED
from docflags_discovery import discover

CLI=Path(__file__).parent.parent/"docflags.py"
SOURCE='''import yargs from "yargs/yargs";
import { hideBin } from "yargs/helpers";
yargs(hideBin(process.argv))
  .strict()
  .option("config-file", { alias: "c", type: "string", requiresArg: true })
  .option("quiet", { type: "boolean", global: false })
  .command(["run", "r"], "run something", (y) => y
    .option("output-file", { alias: "o", type: "string", requiresArg: true })
    .option("force", { type: "boolean" }), () => {})
  .parse();
'''
OBJECT='''import yargs from "yargs";
import { hideBin as args } from "yargs/helpers";
const cli = yargs(args(process.argv))
    .strictOptions()
    .parserConfiguration({"camel-case-expansion":false,"boolean-negation":false})
    .help(false)
    .version(false)
    .options({"config-file":{alias:"c",type:"string",requiresArg:true}})
    .command({command:"run",aliases:["r"],describe:"run",builder:{verbose:{count:true}},handler:()=>{}});
cli.parse();
'''


def metadata(version="18.2.1",bin_file="cli.mjs",module_type="module"):
    package={"name":"demo","version":"1.0.0","type":module_type,"bin":bin_file,"dependencies":{"yargs":version}}
    yh,pv,ph=VERIFIED[version]
    lock={"lockfileVersion":3,"packages":{"":{"dependencies":{"yargs":version}},"node_modules/yargs":{"version":version,"integrity":yh,"resolved":f"https://registry.npmjs.org/yargs/-/yargs-{version}.tgz"},"node_modules/yargs-parser":{"version":pv,"integrity":ph,"resolved":f"https://registry.npmjs.org/yargs-parser/-/yargs-parser-{pv}.tgz"}}}
    return package,lock


class YargsTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.manifest()
        self.put("cli.mjs",SOURCE)

    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);return p

    def manifest(self,version="18.2.1",bin_file="cli.mjs",module_type="module"):
        package,lock=metadata(version,bin_file,module_type)
        self.put("package.json",json.dumps(package))
        self.put("package-lock.json",json.dumps(lock))

    def test_strict_graph_camel_negation_and_audit(self):
        r,c=analyze(self.root)
        self.assertEqual(r["summary"],{"files":1,"scopes":2,"option_spellings":8,"exportable_prefixes":3})
        self.assertEqual(set(c["commands"]),{"demo","demo run","demo r"})
        flags=c["commands"]["demo run"]["options"]
        self.assertEqual(flags["--configFile"],["--config-file",True])
        self.assertEqual(flags["--no-configFile"],["--config-file",False])
        self.assertEqual(flags["--o"],["--output-file",True])
        self.assertEqual(flags["--no-output-file"],["--output-file",False])
        self.assertEqual(flags["--no-help"],["--help",False])
        self.assertNotIn("--quiet",flags)
        self.assertEqual(discover(self.root,include_source=True)["yargs_source_discovery"],r)
        proc=subprocess.run([sys.executable,str(CLI),"source-catalog","--root",str(self.root),"--format","catalog"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(proc.stdout),c)
        path=self.put("catalog.json",proc.stdout)
        specs=normalize_catalog(path)
        doc="```bash\ndemo --configFile foo r --outputFile bar --no-force\ndemo run --config-file bar --o file\ndemo --quiet run --output-file bar\ndemo run --quiet\ndemo run --no-output-file\ndemo run --made-up\n```"
        self.put("README.md",doc)
        findings,count=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(count,6)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(4,"--quiet"),(5,"--quiet"),(7,"--made-up")])
        p=subprocess.run([sys.executable,str(CLI),"audit","--workspace-root",str(self.root),"--root",str(self.root),"--catalog",str(path),"--shell-mode","structured","--format","json"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr)
        self.assertEqual(json.loads(p.stdout)["summary"]["findings"],3)

    def test_documented_source_observations_require_literal_bin_identity(self):
        self.put("README.md","```bash\ndemo r --output-file PRIVATE_VALUE --force\n```\n")
        s=discover(self.root,include_source=True)["source_observations"]
        self.assertEqual({(r["framework"],r["command"],r["flag"]) for r in s["observations"]},{("yargs","demo run","--output-file"),("yargs","demo run","--force")})
        self.assertNotIn("PRIVATE_VALUE",json.dumps(s))
        self.put("cli.mjs",SOURCE.replace('requiresArg: true','requiresArg: false'))
        s=discover(self.root,include_source=True)["source_observations"]
        self.assertEqual({r["flag"] for r in s["observations"]},{"--output-file"})
        self.assertEqual(s["stop_reasons"],{"uncertain-value-arity":1})
        self.put("cli.mjs",SOURCE)
        self.manifest("18.2.1","bin.mjs")
        self.put("bin.mjs",'import run from "./cli.mjs"; run();')
        s=discover(self.root,include_source=True)["source_observations"]
        self.assertEqual({r["flag"] for r in s["observations"]},{"--output-file","--force"})
        self.assertEqual({r["source_scope_status"] for r in s["observations"]},{"partial-evidence"})
        self.put("bin.mjs",'console.log("not the CLI");')
        s=discover(self.root,include_source=True)["source_observations"]
        self.assertEqual(s["observations"],[])

    def test_object_builder_and_parser_configuration(self):
        self.put("cli.mjs",OBJECT)
        _,c=analyze(self.root)
        flags=c["commands"]["demo r"]["options"]
        self.assertEqual(flags["--verbose"],["--verbose",False])
        for no in ("--configFile","--no-config-file","--help","--version","--no-verbose"):self.assertNotIn(no,flags)

    def test_commonjs_supported_only_for_17(self):
        s=SOURCE.replace('import yargs from "yargs/yargs";','const yargs=require("yargs/yargs");').replace('import { hideBin } from "yargs/helpers";','const {hideBin}=require("yargs/helpers");')
        self.manifest("17.7.2","cli.cjs","commonjs")
        self.put("cli.cjs",s)
        self.assertEqual(len(analyze(self.root)[1]["commands"]),3)
        self.manifest("18.2.1","cli.cjs","commonjs")
        self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_dynamic_and_incomplete_fail_closed(self):
        for v in (
            SOURCE.replace(".strict()",".strict(false)"),
            SOURCE.replace(".strict()",""),
            SOURCE.replace("requiresArg: true","requiresArg: false"),
            SOURCE.replace('type: "boolean", global: false','type: "array", global: false'),
            SOURCE.replace('type: "boolean" }),','type: "boolean", coerce: dynamic }),'),
            SOURCE.replace('type: "boolean" }), () => {})','type: "boolean" }), () => { mutate(); })'),
            SOURCE.replace('.strict()','.strict().parserConfiguration({"dot-notation":false})'),
            SOURCE.replace('["run", "r"]','"run <file>"'),
            SOURCE.replace('alias: "o"','alias: "c"'),
            SOURCE.replace('.parse();','.parse(custom);'),
            SOURCE.replace('.parse();','.parse(); other()'),
            SOURCE.replace('type: "string", requiresArg: true','type: "string", boolean: true, requiresArg: true'),
        ):
            with self.subTest(v=v):
                self.put("cli.mjs",v);self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_lock_staleness_and_forgery(self):
        _,c=analyze(self.root);p=self.put("catalog.json",json.dumps(c))
        normalize_catalog(p)
        c["commands"]["demo"]["options"]["--fake"]=["--fake",False]
        p.write_text(json.dumps(c))
        with self.assertRaises(ValueError):normalize_catalog(p)
        _,c=analyze(self.root);p.write_text(json.dumps(c))
        package,lock=metadata()
        lock["packages"]["node_modules/yargs-parser"]["integrity"]="sha512-fake"
        self.put("package-lock.json",json.dumps(lock))
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        with self.assertRaises(ValueError):normalize_catalog(p)

    def test_complex_imported_module_evidence(self):
        self.put("cli.mjs",'import run from "./lib/main.js"; run();')
        self.put("lib/main.js",'''
import yargs from "yargs";
import {hideBin} from "yargs/helpers";
const spread={type:"string",array:true};
export default () => yargs(hideBin(process.argv))
    .command("$0","default",(y)=>{y.usage("usage");})
    .option("b",{alias:"branches",...spread})
    .option("dry-run",{type:"boolean"})
    .strict(false).parse();
''')
        r,c=analyze(self.root)
        self.assertEqual(c["commands"],{})
        self.assertEqual(r["summary"]["option_spellings"],4)
        self.assertEqual(r["files"][0]["scopes"][0]["name"],"demo")
        self.assertEqual(r["files"][0]["literal_bin_imports"][0]["source"]["file"],"cli.mjs")

    def test_comments_and_symlinks(self):
        self.put("cli.mjs","/* yargs(hideBin(process.argv)).option('phantom',{type:'boolean'}) */\n"+SOURCE)
        r,c=analyze(self.root);self.assertTrue(c["commands"]);self.assertNotIn("phantom",json.dumps(r))
        p=self.root/"cli.mjs";p.unlink()
        with tempfile.TemporaryDirectory() as external:
            other=Path(external)/"outside.mjs";other.write_text(SOURCE)
            p.symlink_to(other)
            self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_native_oracles(self):
        raw=os.environ.get("DOCFLAGS_YARGS_NATIVE_DIRS","")
        if not raw:self.skipTest("controlled Yargs fixtures missing")
        for location in raw.split(os.pathsep):
            base=Path(location)
            self.assertEqual((base/"cli.mjs").read_text(),SOURCE)
            self.assertEqual((base/"object.mjs").read_text(),OBJECT)
            for args,ok in [(["--configFile","foo","r","--outputFile","bar","--no-force"],True),(["run","--config-file","bar","--o","file"],True),(["--quiet","run"],False),(["run","--quiet"],False),(["run","--no-output-file"],True),(["run","--no-c"],True),(["run","--no-help"],True),(["run","--made-up"],False)]:
                p=subprocess.run(["node",str(base/"cli.mjs"),*args],capture_output=True,text=True,timeout=10)
                self.assertEqual(p.returncode==0,ok,p.stderr)
            for args,ok in [(["--config-file","foo","r","--verbose"],True),(["--configFile","foo","r","--verbose"],False),(["run","--no-verbose"],False),(["run","--help"],False)]:
                p=subprocess.run(["node",str(base/"object.mjs"),*args],capture_output=True,text=True,timeout=10)
                self.assertEqual(p.returncode==0,ok,p.stderr)
