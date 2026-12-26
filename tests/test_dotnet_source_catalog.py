import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags import normalize_catalog, source_lint
from docflags_dotnet import analyze, VERIFIED
from docflags_discovery import discover

CLI=Path(__file__).parent.parent/"docflags.py"
PROJECT='''<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><AssemblyName>demo</AssemblyName></PropertyGroup>
  <ItemGroup><PackageReference Include="System.CommandLine" Version="2.0.16" /></ItemGroup>
</Project>
'''
SOURCE='''using System.CommandLine;
var root = new RootCommand("demo");
var config = new Option<string>("--config", "-c") { Recursive = true, Arity = ArgumentArity.ExactlyOne };
var quiet = new Option<bool>("--quiet");
root.Options.Add(config);
root.Options.Add(quiet);
var run = new Command("run", "run");
run.Aliases.Add("r");
Option<string> output = new("--output", "-o") { Arity = ArgumentArity.ExactlyOne };
run.Options.Add(output);
run.Options.Add(new Option<bool>("--force"));
root.Subcommands.Add(run);
root.SetAction(_ => 0);
run.SetAction(_ => 0);
return root.Parse(args).Invoke();
'''


class DotnetTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.put("demo.csproj",PROJECT)
        self.put("Program.cs",SOURCE)

    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);return p

    def test_strict_graph_and_audit(self):
        r,c=analyze(self.root)
        self.assertEqual(r["summary"],{"files":1,"command_constructors":2,"option_constructors":4,"option_spellings":6,"exportable_prefixes":3})
        self.assertEqual(set(c["commands"]),{"demo","demo run","demo r"})
        flags=c["commands"]["demo run"]["options"]
        self.assertEqual(flags["-c"],["--config",True])
        self.assertEqual(flags["--force"],["--force",False])
        self.assertIn("-?",flags)
        self.assertNotIn("--version",flags)
        self.assertNotIn("--quiet",flags)
        self.assertEqual(discover(self.root,include_source=True)["dotnet_source_discovery"],r)
        proc=subprocess.run([sys.executable,str(CLI),"source-catalog","--root",str(self.root),"--format","catalog"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(proc.stdout),c)
        path=self.put("catalog.json",proc.stdout)
        specs=normalize_catalog(path)
        doc="```bash\ndemo --config foo --quiet r -o bar --force\ndemo run --config bar -o file\ndemo run --quiet\ndemo run --version\ndemo run --no-force\ndemo run '-?'\n```"
        self.put("README.md",doc)
        findings,count=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(count,6)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(4,"--quiet"),(5,"--version"),(6,"--no-force")])
        p=subprocess.run([sys.executable,str(CLI),"audit","--workspace-root",str(self.root),"--root",str(self.root),"--catalog",str(path),"--shell-mode","structured","--format","json"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr)
        self.assertEqual(json.loads(p.stdout)["summary"]["findings"],3)

    def test_verified_versions_and_aliases(self):
        self.put("demo.csproj",PROJECT.replace("2.0.16","3.0.1"))
        self.put("Program.cs",SOURCE.replace('new("--output", "-o") { Arity = ArgumentArity.ExactlyOne }','new("--output") { Aliases = {"-o","--out"}, Arity = new ArgumentArity(1,1) }'))
        _,c=analyze(self.root)
        self.assertEqual(c["commands"]["demo run"]["options"]["--out"],["--output",True])

    def test_dynamic_and_incomplete_require_partial(self):
        for v in (
            SOURCE.replace("Recursive = true","Recursive = getSetting()"),
            SOURCE.replace("Arity = ArgumentArity.ExactlyOne","Arity = ArgumentArity.ZeroOrMore"),
            SOURCE.replace('new Option<bool>("--force")','new Option<bool>("--force") { DefaultValueFactory = _ => true }'),
            SOURCE.replace('run.SetAction(_ => 0);','run.SetAction(_ => DoSomething());'),
            SOURCE.replace('root.Parse(args).Invoke()','root.Parse(custom).Invoke()'),
            SOURCE.replace('root.Subcommands.Add(run);','root.Subcommands.Add(run); root.Subcommands.Add(run);'),
            SOURCE.replace('new Option<bool>("--quiet")','new Option<bool>("--help")'),
            SOURCE.replace('run.Options.Add(output);','run.Options.Add(config); run.Options.Add(output);'),
            SOURCE.replace('new Option<string>("--config", "-c")','new Option<string>(new[] {"--config","-c"})'),
            SOURCE.replace('new RootCommand("demo")','new RootCommand("demo") { TreatUnmatchedTokensAsErrors = false }'),
        ):
            with self.subTest(v=v):
                self.put("Program.cs",v);self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_real_style_field_evidence(self):
        self.put("Program.cs",'''using System.CommandLine;
class Options {
    public static readonly Option<string> Events = new("--events", "-e") { Description = @"Event descriptions" };
    public static readonly Option<FileInfo> Output = new("--output", "-o") { DefaultValueFactory = _ => new FileInfo("out") };
    public static Command Get() {
        var cmd = new Command("run");
        cmd.Options.Add(Events); cmd.Options.Add(Output);
        return cmd;
    }
    string ignore = $"some {Get()} text";
    string fake = """new Option<string>("--phantom")""";
    // new Option<bool>("--fake")
}
''')
        r,c=analyze(self.root)
        self.assertEqual(c["commands"],{})
        self.assertEqual(r["summary"]["option_spellings"],4)
        self.assertEqual(r["summary"]["command_constructors"],1)
        self.assertNotIn("phantom",json.dumps(r));self.assertNotIn("--fake",json.dumps(r))

    def test_stale_catalog_and_lock(self):
        lock={"version":1,"dependencies":{"net10.0":{"System.CommandLine":{"type":"Direct","requested":"[2.0.16, )","resolved":"2.0.16","contentHash":VERIFIED["2.0.16"]}}}}
        self.put("packages.lock.json",json.dumps(lock))
        _,c=analyze(self.root)
        p=self.put("catalog.json",json.dumps(c))
        normalize_catalog(p)
        lock["dependencies"]["net10.0"]["System.CommandLine"]["contentHash"]="forged"
        self.put("packages.lock.json",json.dumps(lock))
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        with self.assertRaises(ValueError):normalize_catalog(p)
        (self.root/"packages.lock.json").unlink()
        _,c=analyze(self.root);p.write_text(json.dumps(c))
        self.put("Program.cs",SOURCE+"\n// updated")
        with self.assertRaises(ValueError):normalize_catalog(p)

    def test_csproj_metadata_and_symlink(self):
        self.put("demo.csproj",PROJECT.replace("2.0.16","2.0.15"))
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        self.put("demo.csproj",'<!DOCTYPE Project [<!ENTITY x SYSTEM "file:///etc/passwd">]>'+PROJECT)
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        self.put("demo.csproj",PROJECT)
        self.put("Directory.Build.props","<Project/>")
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        (self.root/"Directory.Build.props").unlink()
        p=self.root/"Program.cs";p.unlink()
        with tempfile.TemporaryDirectory() as external:
            other=Path(external)/"outside.cs";other.write_text(SOURCE)
            p.symlink_to(other)
            self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_native_oracles(self):
        raw=os.environ.get("DOCFLAGS_DOTNET_NATIVE_DIRS","")
        dotnet=os.environ.get("DOCFLAGS_DOTNET_BINARY","")
        if not raw or not dotnet:self.skipTest("controlled .NET fixtures unavailable")
        for location in raw.split(os.pathsep):
            base=Path(location);self.assertEqual((base/"Program.cs").read_text(),SOURCE)
            dll=base/"bin/Debug/net10.0/demo.dll"
            for args,ok in [(["--config","foo","--quiet","r","-o","bar","--force"],True),(["run","--config","bar","-o","file"],True),(["run","--quiet"],False),(["run","--version"],False),(["run","--no-force"],False),(["run","-?"],True),(["run","--force","false"],True)]:
                p=subprocess.run([dotnet,str(dll),*args],capture_output=True,text=True,timeout=15)
                self.assertEqual(p.returncode==0,ok,p.stderr)
