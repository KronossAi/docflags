import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags import normalize_catalog, source_lint
from docflags_clap import analyze, scan
from docflags_discovery import discover

CLI=Path(__file__).parent.parent/"docflags.py"
MANIFEST='''[package]
name = "demo-clap"
version = "1.0.0"
edition = "2024"
[[bin]]
name = "demo"
path = "src/main.rs"
[dependencies]
clap = { version = "=4.6.7", features = ["derive"] }
'''
SOURCE='''use clap::{Parser, Subcommand, Args};
#[derive(Parser)]
#[command(name = "demo", version)]
struct Cli {
    #[arg(long, short, global = true)]
    config: Option<String>,
    #[arg(long)]
    quiet: bool,
    #[command(subcommand)]
    command: Commands,
}
#[derive(Subcommand)]
enum Commands {
    #[command(alias = "r")]
    Run(RunArgs),
    Status {
        #[arg(long)]
        verbose: bool,
    },
}
#[derive(Args)]
struct RunArgs {
    #[arg(short, long)]
    output: String,
    #[arg(long)]
    force: bool,
}
fn main() { let _args = Cli::parse(); }
'''
FLAT='''use clap::{Parser, Args, ArgAction};
#[derive(Parser)]
#[command(name = "demo")]
struct Cli {
    #[command(flatten)]
    common: Common,
    #[arg(long, visible_alias = "out", short = 'o')]
    output: Option<String>,
    #[arg(long, action = ArgAction::SetFalse)]
    no_color: bool,
}
#[derive(Args)]
struct Common {
    #[arg(short, long, action = ArgAction::Count)]
    verbose: u8,
    #[arg(long)]
    include: Vec<String>,
}
fn main() { Cli::parse(); }
'''


@unittest.skipUnless(sys.version_info >= (3,11),"Cargo TOML discovery requires Python 3.11+")
class ClapTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.put("Cargo.toml",MANIFEST)
        self.put("src/main.rs",SOURCE)

    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);return p

    def test_graph_and_audit(self):
        report,catalog=analyze(self.root)
        self.assertEqual(report["summary"],{"files":1,"declarations":3,"option_spellings":7,"exportable_prefixes":4})
        self.assertEqual(set(catalog["commands"]),{"demo","demo run","demo r","demo status"})
        self.assertEqual(set(catalog["commands"]["demo run"]["options"]),{"-c","--config","--output","-o","--force","-h","--help"})
        self.assertEqual(discover(self.root,include_source=True)["rust_source_discovery"],report)
        proc=subprocess.run([sys.executable,str(CLI),"source-catalog","--root",str(self.root),"--format","catalog"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(proc.stdout),catalog)
        path=self.put("catalog.json",proc.stdout)
        specs=normalize_catalog(path)
        doc="```bash\ndemo --config foo --quiet r -o out --force\ndemo run --config foo --output out\ndemo run --quiet --output out\ndemo run --made-up --output out\n```"
        self.put("README.md",doc)
        findings,count=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(count,4)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(4,"--quiet"),(5,"--made-up")])
        p=subprocess.run([sys.executable,str(CLI),"audit","--workspace-root",str(self.root),"--root",str(self.root),"--catalog",str(path),"--shell-mode","structured","--format","json"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr)
        self.assertEqual(json.loads(p.stdout)["summary"]["findings"],2)

    def test_flatten_alias_and_count(self):
        self.put("src/main.rs",FLAT)
        report,catalog=analyze(self.root)
        options=catalog["commands"]["demo"]["options"]
        self.assertEqual(options["--out"],["--output",True])
        self.assertEqual(options["-v"],["--verbose",False])
        self.assertEqual(options["--no-color"],["--no-color",False])
        self.assertEqual(options["--include"],["--include",True])

    def test_no_execution_dynamic_cases(self):
        for v in (
            SOURCE.replace("global = true","global = setting()"),
            SOURCE.replace("global = true","global = true, num_args = 0..=1"),
            SOURCE.replace("quiet: bool","quiet: Option<Option<String>>"),
            SOURCE.replace("#[arg(long)]\n    quiet", '#[cfg(feature = "quiet")]\n    #[arg(long)]\n    quiet'),
            SOURCE.replace('name = "demo", version','name = "demo", disable_help_flag = true'),
            SOURCE.replace("let _args = Cli::parse();","let _args = Cli::parse_from(args);"),
            SOURCE.replace("Run(RunArgs)","Run(ExternalArgs)"),
            SOURCE.replace("quiet: bool","quiet: bool").replace("long)]\n    quiet",'long = "help")]\n    quiet'),
            SOURCE+"\nfn main() { Cli::parse(); }",
            SOURCE.replace("use clap::{Parser, Subcommand, Args};","use clap::{Parser Subcommand, Args};"),
            SOURCE.replace("struct Cli","struct Cli<T>"),
        ):
            with self.subTest(v=v):
                self.put("src/main.rs",v)
                self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_complex_real_style_evidence_only(self):
        self.put("src/main.rs","mod cli; fn main() { let opts = cli::Cli::parse(); run(opts); }")
        self.put("src/cli.rs",'''
use clap::{Parser, ArgAction};
use std::path::PathBuf;
#[derive(Parser)]
#[command(name="demo", args_override_self=true)]
struct Cli {
    #[arg(long, short='H', help="description", default_value_ifs([("a", P::IsPresent, Some("false"))]))]
    hidden: bool,
    #[cfg(unix)]
    #[arg(long, action=ArgAction::SetTrue)]
    no_hidden: (),
    #[arg(long="file", short='f')]
    path: PathBuf,
}
''')
        r,c=analyze(self.root)
        self.assertEqual(c["commands"],{})
        self.assertEqual(r["summary"]["option_spellings"],5)
        self.assertNotIn("description",json.dumps(r))

    def test_comments_raw_strings_and_stale(self):
        s='/* nested /* #[derive(Parser)] */ struct Bogus {} */\n'+SOURCE.replace('#[arg(long)]\n    quiet','#[doc = r###"#[arg(long = "phantom")]"###]\n    #[arg(long)]\n    quiet')
        self.put("src/main.rs",s)
        r,c=analyze(self.root)
        self.assertNotIn("phantom",json.dumps(r))
        self.assertTrue(c["commands"])
        path=self.put("catalog.json",json.dumps(c))
        normalize_catalog(path)
        self.put("src/main.rs",s+"\n// updated")
        with self.assertRaises(ValueError):normalize_catalog(path)

    def test_lock_and_manifest_fail_closed(self):
        from docflags_clap import VERIFIED
        self.put("Cargo.toml",MANIFEST.replace("=4.6.7","4.6.1"))
        self.assertFalse(analyze(self.root)[1]["commands"])
        lock='''version = 4
[[package]]
name = "demo-clap"
version = "1.0.0"
dependencies = ["clap"]
'''
        hashes={"clap":VERIFIED["4.6.7"],"clap_builder":"ec0797fb7aeb1406c84efac526901f7ec3ead2124f946b494e72879d4b54704d","clap_derive":"f9c751b79415d4e559e3d1fcf128e09e720eb673a06d26cf6f392d37d75b66e0"}
        for n,h in hashes.items():
            lock+=f'\n[[package]]\nname = "{n}"\nversion = "4.6.7"\nsource = "registry+https://github.com/rust-lang/crates.io-index"\nchecksum = "{h}"\n'
        self.put("Cargo.lock",lock)
        self.assertTrue(analyze(self.root)[1]["commands"])
        self.put("Cargo.lock",lock.replace(hashes["clap"],"0"*64))
        self.assertFalse(analyze(self.root)[1]["commands"])
        self.put("Cargo.lock",lock)
        self.put("build.rs","fn main() {}")
        self.assertFalse(analyze(self.root)[1]["commands"])

    def test_symlink_does_not_read_external_source(self):
        p=self.root/"src/main.rs";p.unlink()
        with tempfile.TemporaryDirectory() as external:
            other=Path(external)/"outside.rs";other.write_text(SOURCE)
            p.symlink_to(other)
            report,catalog=analyze(self.root)
            self.assertEqual(report["summary"]["option_spellings"],0)
            self.assertEqual(catalog["commands"],{})

    def test_native_oracles(self):
        base=os.environ.get("DOCFLAGS_CLAP_NATIVE_DIR")
        if not base:self.skipTest("controlled Clap native fixtures missing")
        base=Path(base)
        self.assertEqual((base/"src/main.rs").read_text(),SOURCE)
        for args,ok in [(["--config","foo","--quiet","r","-o","out","--force"],True),(["run","--config","foo","--output","out"],True),(["run","--quiet","--output","out"],False),(["run","--made-up","--output","out"],False)]:
            p=subprocess.run([str(base/"target/debug/demo"),*args],capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode==0,ok,p.stderr)
        flat=base.parent/"dfclap-native-flat"
        self.assertEqual((flat/"src/main.rs").read_text(),FLAT)
        p=subprocess.run([str(base/"target-flat/debug/demo"),"-vv","--include","one","--include","two","--out","a","--no-color"],capture_output=True,text=True,timeout=10)
        self.assertEqual(p.returncode,0,p.stderr)
