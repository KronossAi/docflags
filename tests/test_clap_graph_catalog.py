import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags import normalize_catalog, source_lint
from docflags_clap import analyze
from docflags_clap_builder import evidence
from docflags_discovery import discover

CLI=Path(__file__).parent.parent/"docflags.py"
MANIFEST='''[package]
name = "demo"
version = "1.0.0"
edition = "2024"
[dependencies]
clap = { version = "=4.6.7", features = ["cargo"] }
'''
MAIN='''mod cli;
use crate::cli::build as make;
fn main() { let _matches = make().get_matches(); }
'''
CLI_MODULE='''use clap::{Command, command, arg};
mod options;
use self::options::common;
pub(crate) fn build() -> Command {
    command!().arg(common()).arg(arg!(--quiet "quiet"))
        .subcommand(options::run())
}
'''
OPTIONS='''use clap::{Command, Arg, arg};
pub(crate) fn common() -> Arg {
    arg!(-c --config <FILE> "configuration").global(true)
}
pub(crate) fn run() -> Command {
    Command::new("run").alias("r")
        .arg(arg!(-o --output <FILE> "output").visible_alias("out"))
        .arg(arg!(-v --verbose ... "verbose"))
        .arg(arg!(--"no-color" "plain"))
}
'''


@unittest.skipUnless(sys.version_info >= (3,11),"Cargo TOML discovery requires Python 3.11+")
class GraphTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.put("Cargo.toml",MANIFEST)
        self.put("src/main.rs",MAIN)
        self.put("src/cli.rs",CLI_MODULE)
        self.put("src/cli/options.rs",OPTIONS)

    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);return p

    def test_graph_macro_provenance_and_audit(self):
        r,c=analyze(self.root)
        self.assertEqual(r["builder_discovery"]["summary"],{"command_constructors":2,"argument_constructors":5,"option_spellings":9})
        self.assertEqual(set(c["commands"]),{"demo","demo run","demo r"})
        child=c["commands"]["demo run"]
        self.assertEqual(child["source"]["file"],"src/cli/options.rs")
        self.assertEqual(child["option_sources"]["--config"]["file"],"src/cli/options.rs")
        self.assertEqual(c["commands"]["demo"]["option_sources"]["--quiet"]["file"],"src/cli.rs")
        self.assertEqual({d["file"] for d in child["source_dependencies"]},{"src/main.rs","src/cli.rs","src/cli/options.rs"})
        self.assertEqual(child["options"]["--out"],["--output",True])
        self.assertEqual(child["options"]["--verbose"],["--verbose",False])
        self.assertIn("--no-color",child["options"])
        self.assertEqual(discover(self.root,include_source=True)["rust_source_discovery"],r)
        proc=subprocess.run([sys.executable,str(CLI),"source-catalog","--root",str(self.root),"--format","catalog"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(proc.stdout),c)
        path=self.put("catalog.json",proc.stdout)
        specs=normalize_catalog(path)
        doc="```bash\ndemo --config foo --quiet r --out bar -vv --no-color\ndemo run --config bar -o file\ndemo run --quiet\ndemo run --unknown\n```"
        self.put("README.md",doc)
        findings,count=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(count,4)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(4,"--quiet"),(5,"--unknown")])
        p=subprocess.run([sys.executable,str(CLI),"audit","--workspace-root",str(self.root),"--root",str(self.root),"--catalog",str(path),"--shell-mode","structured","--format","json"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr)
        self.assertEqual(json.loads(p.stdout)["summary"]["findings"],2)

    def test_fingerprints_and_modified_dependency(self):
        _,c=analyze(self.root)
        p=self.put("catalog.json",json.dumps(c))
        normalize_catalog(p)
        c["commands"]["demo run"]["option_sources"]["--config"]["line"]=999
        p.write_text(json.dumps(c))
        with self.assertRaises(ValueError):normalize_catalog(p)
        _,c=analyze(self.root);p.write_text(json.dumps(c))
        self.put("src/cli/options.rs",OPTIONS+"\n// updated")
        with self.assertRaises(ValueError):normalize_catalog(p)

    def test_mod_rs_and_crate_relative_imports(self):
        (self.root/"src/cli.rs").unlink()
        self.put("src/cli/mod.rs",CLI_MODULE.replace("use self::options::common;","use crate::cli::options::{common as cfg, run as go};").replace("common()","cfg()").replace("options::run()","go()"))
        _,c=analyze(self.root)
        self.assertEqual(set(c["commands"]),{"demo","demo run","demo r"})

    def test_macro_cargo_name_version_and_literal_shapes(self):
        self.put("src/main.rs",'''use clap::{Command, arg, crate_name, crate_version};
fn main() {
    Command::new(crate_name!()).version(crate_version!())
        .arg(arg!(x: -x "switch"))
        .arg(arg!(--"file-name" <FILE> ... "file"))
        .get_matches();
}''')
        # Remove unrelated modules; their registrations must not get attached.
        (self.root/"src/cli.rs").unlink();(self.root/"src/cli/options.rs").unlink()
        _,c=analyze(self.root)
        opts=c["commands"]["demo"]["options"]
        self.assertEqual(opts["-x"],["-x",False])
        self.assertEqual(opts["--file-name"],["--file-name",True])
        self.assertIn("--version",opts)
        self.put("Cargo.toml",MANIFEST.replace('features = ["cargo"]','features = []'))
        self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_optional_macro_evidence_not_export(self):
        self.put("src/cli/options.rs",OPTIONS.replace('--config <FILE>','--config [FILE]'))
        r,c=analyze(self.root)
        self.assertEqual(c["commands"],{})
        options=[o for f in r["builder_discovery"]["files"] for a in f["arguments"] for o in a["options"]]
        self.assertIsNone(next(o["takes_value"] for o in options if o["flag"]=="--config"))

    def test_graph_dynamic_unsafe_cases(self):
        cases=[
            ("src/main.rs",MAIN.replace("mod cli;","#[path = \"outside.rs\"] mod cli;")),
            ("src/main.rs",MAIN.replace("mod cli;","#[cfg(unix)] mod cli;")),
            ("src/cli.rs",CLI_MODULE.replace("pub(crate) fn build","fn build")),
            ("src/cli.rs",CLI_MODULE.replace("options::run()","super::make()")),
            ("src/cli.rs",CLI_MODULE.replace("options::run()","other::run()")),
            ("src/cli.rs",CLI_MODULE.replace("command!()","other_macro!()")),
            ("src/cli/options.rs",OPTIONS.replace("pub(crate) fn run()","pub(crate) fn run(x: bool)")),
            ("src/cli/options.rs",OPTIONS+"\nfn unused() -> Arg { arg!(--unused) }"),
            ("src/cli/options.rs",OPTIONS.replace('arg!(-v --verbose ... "verbose")','arg!(--verbose [VALUE])')),
        ]
        originals={"src/main.rs":MAIN,"src/cli.rs":CLI_MODULE,"src/cli/options.rs":OPTIONS}
        for path,v in cases:
            with self.subTest(path=path,v=v):
                self.put(path,v)
                self.assertEqual(analyze(self.root)[1]["commands"],{})
                self.put(path,originals[path])
        self.put("src/cli/mod.rs",CLI_MODULE)
        self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_module_symlink_and_macro_redaction(self):
        p=self.root/"src/cli/options.rs";p.unlink()
        with tempfile.TemporaryDirectory() as external:
            other=Path(external)/"outside.rs";other.write_text(OPTIONS)
            p.symlink_to(other)
            report,c=analyze(self.root)
            self.assertEqual(c["commands"],{})
            self.assertNotIn(str(other),json.dumps(report))
        report=evidence('use clap::arg; fn f(){ let _ = arg!(--actual "help"); let s=r#"arg!(--phantom)"#; /* arg!(--fake) */ }',"x.rs")
        self.assertEqual([o["flag"] for a in report["arguments"] for o in a["options"]],["--actual"])

    def test_native_oracle(self):
        native=os.environ.get("DOCFLAGS_CLAP_GRAPH_NATIVE_DIR")
        if not native:self.skipTest("controlled Clap inter-module fixture missing")
        base=Path(native)
        for path,text in (("src/main.rs",MAIN),("src/cli.rs",CLI_MODULE),("src/cli/options.rs",OPTIONS)):
            self.assertEqual((base/path).read_text(),text)
        for args,ok in [(["--config","foo","--quiet","r","--out","bar","-vv","--no-color"],True),(["run","--config","bar","-o","file"],True),(["run","--quiet"],False),(["run","--unknown"],False),(["--version"],True)]:
            p=subprocess.run([str(base/"target/debug/demo"),*args],capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode==0,ok,p.stderr)
