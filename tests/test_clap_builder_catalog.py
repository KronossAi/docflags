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
name = "demo-builder"
version = "1.0.0"
edition = "2024"
[[bin]]
name = "demo"
path = "src/main.rs"
[dependencies]
clap = "=4.6.7"
'''
SOURCE='''use clap::{Command, Arg, ArgAction};

fn common() -> Arg {
    Arg::new("config").short('c').long("config").global(true)
}

fn run() -> Command {
    let output = Arg::new("output").short('o').long("output").visible_alias("out");
    Command::new("run").alias("r").args([
        output,
        Arg::new("force").long("force").action(ArgAction::SetTrue),
    ])
}

fn build() -> Command {
    let mut cmd = Command::new("demo").version("1.0").arg(common());
    cmd = cmd.arg(Arg::new("quiet").long("quiet").action(ArgAction::SetTrue));
    cmd.subcommands([
        run(),
        Command::new("status").arg(Arg::new("verbose").short('v').long("verbose").action(ArgAction::Count)),
    ])
}

fn main() {
    let _matches = build().get_matches();
}
'''
DISABLED='''use clap::{Command, Arg, ArgAction};
fn main() {
    Command::new("demo").version("1.0").disable_help_flag(true).disable_version_flag(true).disable_help_subcommand(true)
        .arg(Arg::new("verbose").long("verbose").action(ArgAction::SetTrue))
        .subcommand(Command::new("run").version("2.0"))
        .get_matches();
}
'''


@unittest.skipUnless(sys.version_info >= (3,11),"Cargo TOML discovery requires Python 3.11+")
class BuilderTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.put("Cargo.toml",MANIFEST)
        self.put("src/main.rs",SOURCE)

    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);return p

    def test_closed_factory_graph_and_audit(self):
        report,catalog=analyze(self.root)
        self.assertEqual(report["builder_discovery"]["summary"],{"command_constructors":3,"argument_constructors":5,"option_spellings":9})
        self.assertEqual(set(catalog["commands"]),{"demo","demo run","demo r","demo status"})
        self.assertEqual(catalog["commands"]["demo run"]["options"]["--out"],["--output",True])
        self.assertEqual(catalog["commands"]["demo status"]["options"]["-v"],["--verbose",False])
        self.assertNotIn("--quiet",catalog["commands"]["demo run"]["options"])
        self.assertEqual(discover(self.root,include_source=True)["rust_source_discovery"],report)
        proc=subprocess.run([sys.executable,str(CLI),"source-catalog","--root",str(self.root),"--format","catalog"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(proc.stdout),catalog)
        path=self.put("catalog.json",proc.stdout)
        specs=normalize_catalog(path)
        doc="```bash\ndemo --config foo --quiet r --out bar --force\ndemo run --config bar -o file\ndemo run --quiet\ndemo run --unknown\ndemo status -vv\n```"
        self.put("README.md",doc)
        findings,count=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(count,5)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(4,"--quiet"),(5,"--unknown")])
        p=subprocess.run([sys.executable,str(CLI),"audit","--workspace-root",str(self.root),"--root",str(self.root),"--catalog",str(path),"--shell-mode","structured","--format","json"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr)
        self.assertEqual(json.loads(p.stdout)["summary"]["findings"],2)

    def test_fingerprints_and_tamper(self):
        _,catalog=analyze(self.root)
        path=self.put("catalog.json",json.dumps(catalog))
        normalize_catalog(path)
        catalog["commands"]["demo"]["options"]["--fake"]=["--fake",False]
        path.write_text(json.dumps(catalog))
        with self.assertRaises(ValueError):normalize_catalog(path)
        _,catalog=analyze(self.root);path.write_text(json.dumps(catalog))
        self.put("src/main.rs",SOURCE+"\n// updated")
        with self.assertRaises(ValueError):normalize_catalog(path)

    def test_import_alias_and_fully_qualified(self):
        s=SOURCE.replace("use clap::{Command, Arg, ArgAction};","use clap::{Command as C, Arg as A, ArgAction as Act};").replace("-> Command","-> C").replace("-> Arg","-> A").replace("Command::new","C::new").replace("Arg::new","clap::Arg::new").replace("ArgAction::","Act::")
        self.put("src/main.rs",s)
        self.assertEqual(len(analyze(self.root)[1]["commands"]),4)

    def test_inherited_disable_settings(self):
        self.put("src/main.rs",DISABLED)
        _,catalog=analyze(self.root)
        self.assertEqual(catalog["commands"]["demo run"]["options"],{})
        self.assertEqual(catalog["commands"]["demo"]["options"],{"--verbose":["--verbose",False]})
        self.put("src/main.rs",DISABLED.replace('Command::new("run").version("2.0")','Command::new("run").version("2.0").disable_help_flag(false)'))
        self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_dynamic_and_unsafe_shapes_fail_closed(self):
        for v in (
            SOURCE.replace("fn run() -> Command","fn run(value: bool) -> Command"),
            SOURCE.replace(".global(true)",".global(is_active())"),
            SOURCE.replace(".visible_alias(\"out\")",".visible_alias(dynamic)"),
            SOURCE.replace(".action(ArgAction::SetTrue)",".num_args(0..=1)"),
            SOURCE.replace(".version(\"1.0\")",".allow_external_subcommands(true)"),
            SOURCE.replace("run(),","build(),"),
            SOURCE.replace("run(),","run(), run(),"),
            SOURCE.replace("output,","output, output,"),
            SOURCE.replace("cmd = cmd.arg","let shadow = cmd.arg"),
            SOURCE.replace("build().get_matches()","build().try_get_matches_from(args)"),
            SOURCE.replace("build().get_matches()","build().get_matches(); println!(\"x\")"),
            SOURCE.replace('long("force")','long("config")'),
            SOURCE.replace('fn common() -> Arg','#[cfg(unix)]\nfn common() -> Arg'),
            SOURCE+"\nfn unused() -> Arg { Arg::new(\"unused\").long(\"unused\") }",
            SOURCE.replace('.long("quiet")','.long("help")'),
        ):
            with self.subTest(v=v):
                self.put("src/main.rs",v)
                self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_unrelated_receivers_and_opaque_literals(self):
        s='''use clap::Arg as A;
use std::process::Command;
fn f() {
    let v = Command::new("external");
    let a = A::new("actual").short('a').long("actual").alias("alternate").action(clap::ArgAction::SetTrue);
    let s = r#"A::new("phantom").long("phantom")"#;
    /* nested /* A::new("fake") */ .long("fake") */
}
'''
        r=evidence(s,"src/main.rs")
        self.assertEqual(r["commands"],[])
        self.assertEqual({o["flag"] for a in r["arguments"] for o in a["options"]},{"-a","--actual","--alternate"})
        self.assertNotIn("phantom",json.dumps(r));self.assertNotIn("fake",json.dumps(r))

    def test_dynamic_builder_positive_evidence(self):
        self.put("src/main.rs",'''
use clap::{Command, Arg, ArgAction};
pub fn build(interactive: bool) -> Command {
    Command::new(crate_name!()).arg(Arg::new("plain").long("plain").short('p').action(ArgAction::Count))
        .arg(Arg::new("out").long("output").num_args(0..=1))
        .subcommand(Command::new("cache").arg(Arg::new("clear").long("clear").action(ArgAction::SetTrue)))
}
''')
        r,c=analyze(self.root)
        self.assertEqual(c["commands"],{})
        self.assertEqual(r["builder_discovery"]["summary"],{"command_constructors":2,"argument_constructors":3,"option_spellings":4})
        row=r["builder_discovery"]["files"][0]["arguments"][1]
        self.assertIsNone(row["options"][0]["takes_value"])

    def test_lockfile_without_derive(self):
        from docflags_clap import VERIFIED
        self.put("Cargo.toml",MANIFEST.replace("=4.6.7","4.6.1"))
        self.assertFalse(analyze(self.root)[1]["commands"])
        lock='''version = 4
[[package]]
name = "demo-builder"
version = "1.0.0"
dependencies = ["clap"]
'''
        hashes={"clap":VERIFIED["4.6.7"],"clap_builder":"ec0797fb7aeb1406c84efac526901f7ec3ead2124f946b494e72879d4b54704d"}
        for n,h in hashes.items():
            lock+=f'\n[[package]]\nname = "{n}"\nversion = "4.6.7"\nsource = "registry+https://github.com/rust-lang/crates.io-index"\nchecksum = "{h}"\n'
        self.put("Cargo.lock",lock)
        self.assertTrue(analyze(self.root)[1]["commands"])
        self.put("Cargo.lock",lock.replace(hashes["clap_builder"],"0"*64))
        self.assertFalse(analyze(self.root)[1]["commands"])

    def test_native_oracles(self):
        base=os.environ.get("DOCFLAGS_CLAP_BUILDER_NATIVE_DIR")
        if not base:self.skipTest("controlled Clap Builder native fixtures missing")
        base=Path(base)
        self.assertEqual((base/"src/main.rs").read_text(),SOURCE)
        binary=base.parent/"dfclap-native/target-builder/debug/demo"
        for args,ok in [(["--config","foo","--quiet","r","--out","bar","--force"],True),(["run","--config","bar","-o","file"],True),(["run","--quiet"],False),(["run","--unknown"],False),(["status","-vv"],True)]:
            p=subprocess.run([str(binary),*args],capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode==0,ok,p.stderr)
        disabled=base.parent/"dfclapbuilder-native-disable"
        self.assertEqual((disabled/"src/main.rs").read_text(),DISABLED)
        binary=base.parent/"dfclap-native/target-disable/debug/demo"
        for args in (["--help"],["run","--help"],["run","--version"]):
            p=subprocess.run([str(binary),*args],capture_output=True,text=True,timeout=10)
            self.assertNotEqual(p.returncode,0)
