import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags import normalize_catalog, parse_help, source_lint
from docflags_cobra import analyze
from docflags_discovery import discover

CLI=Path(__file__).parent.parent/"docflags.py"
SOURCE='''package main
import "github.com/spf13/cobra"
func main() {
 root := &cobra.Command{Use: "demo"}
 run := &cobra.Command{Use: "run", Aliases: []string{"r"}, Run: func(cmd *cobra.Command,args []string) {}}
 root.PersistentFlags().StringP("config","c","","config")
 root.Flags().Bool("quiet",false,"quiet")
 run.Flags().StringP("output","o","","output")
 run.Flags().Bool("force",false,"force")
 root.AddCommand(run)
 root.Execute()
}
'''
MANIFEST='module example.com/demo\ngo 1.22\nrequire github.com/spf13/cobra v1.9.1\n'


class CobraSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.put("go.mod",MANIFEST)

    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding="utf-8");return p

    def test_strict_export_and_real_audit(self):
        self.put("main.go",SOURCE)
        report,catalog=analyze(self.root)
        self.assertEqual(report["summary"],{"files":1,"commands":2,"option_spellings":6,"exportable_prefixes":3})
        self.assertEqual(set(catalog["commands"]),{"demo","demo run","demo r"})
        flags=catalog["commands"]["demo run"]["options"]
        self.assertEqual(flags,{"--config":["--config",True],"-c":["--config",True],"--force":["--force",False],
                                "--help":["--help",False],"-h":["--help",False],"--output":["--output",True],"-o":["--output",True]})
        self.assertEqual(discover(self.root,include_source=True)["go_source_discovery"],report)
        proc=subprocess.run([sys.executable,str(CLI),"source-catalog","--root",str(self.root),"--format","catalog"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(proc.stdout),catalog)
        path=self.put("catalog.json",proc.stdout)
        specs=normalize_catalog(path)
        doc="```bash\ndemo --config x r --output y --force\ndemo run --quiet\ndemo run --made-up\ndemo run -c x --output y\ndemo unknown --payload\n```"
        self.put("README.md",doc)
        findings,n=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(n,5)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(3,"--quiet"),(4,"--made-up")])
        p=subprocess.run([sys.executable,str(CLI),"audit","--workspace-root",str(self.root),"--root",str(self.root),"--catalog",str(path),"--shell-mode","structured","--format","json"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr)
        self.assertEqual(json.loads(p.stdout)["summary"]["findings"],2)

    def test_alias_import_comments_strings_and_stale_catalog(self):
        source=SOURCE.replace('import "github.com/spf13/cobra"','import c "github.com/spf13/cobra"').replace("cobra.Command","c.Command")
        p=self.put("main.go",source.replace('root :=','// root.Flags().Bool("fake",false,"")\n root :=').replace('Use: "demo"','Use: "demo", Long: `run.Flags().Bool("phantom",false,"")`'))
        _,cat=analyze(self.root);self.assertEqual(len(cat["commands"]),3)
        self.assertNotIn("--fake",json.dumps(cat))
        self.assertNotIn("--phantom",json.dumps(cat))
        path=self.put("catalog.json",json.dumps(cat))
        normalize_catalog(path)
        forged=json.loads(json.dumps(cat));forged["commands"]["demo"]["options"]["--fake"]=["--fake",False]
        path.write_text(json.dumps(forged))
        with self.assertRaises(ValueError):normalize_catalog(path)
        path.write_text(json.dumps(cat));p.write_text(p.read_text()+"\n// updated\n")
        with self.assertRaises(ValueError):normalize_catalog(path)

    def test_cross_file_global_evidence_not_export(self):
        self.put("main.go",'package main\nimport "example.com/demo/cmd"\nfunc main(){cmd.Execute()}')
        self.put("cmd/root.go",'''package cmd
import "github.com/spf13/cobra"
var (
 root=&cobra.Command{Use:"demo"}
)
func init(){
 root.AddCommand(run)
 root.PersistentFlags().BoolP("verbose","v",false,"verbose")
}
''')
        self.put("cmd/run.go",'''package cmd
import "github.com/spf13/cobra"
var run=&cobra.Command{Use:"run",Run:func(cmd *cobra.Command,args []string){external()}}
func init(){run.Flags().StringVarP(&setting,"file","f","","file")}
''')
        r,c=analyze(self.root)
        self.assertEqual(c["commands"],{})
        self.assertEqual(r["summary"]["commands"],2)
        self.assertEqual(r["summary"]["option_spellings"],4)
        self.assertEqual([(x["parent"],x["child"]) for x in r["links"]],[("demo","run")])
        self.assertEqual(r["links"][0]["child_file"],"cmd/run.go")

    def test_dynamic_and_unsafe_shapes_fail_closed(self):
        p=self.put("main.go",SOURCE)
        for variant in (
            SOURCE.replace('root.AddCommand(run)','if enabled {root.AddCommand(run)}'),
            SOURCE.replace('root.AddCommand(run)','root.AddCommand(factory())'),
            SOURCE.replace('root.Execute()','root.SetArgs(args)\nroot.Execute()'),
            SOURCE.replace('Use: "run"','Use: "run", DisableFlagParsing:true'),
            SOURCE.replace('Use: "demo"','Use: "demo", Version:"1.0"'),
            SOURCE.replace('root.Flags().Bool("quiet",false,"quiet")','root.Flags().Bool("help",false,"help")'),
            SOURCE.replace('run.Flags().Bool("force",false,"force")','run.Flags().Bool("config",false,"force")'),
            SOURCE.replace('run.Flags().Bool("force",false,"force")','run.Flags().Bool(dynamic,false,"force")'),
            SOURCE.replace('run.Flags().Bool("force",false,"force")','run.Flags().Bool("force",dynamic(),"force")'),
            SOURCE.replace('root.AddCommand(run)','root.AddCommand(run)\nrun.AddCommand(root)'),
            "//go:build linux\n"+SOURCE,
            SOURCE.replace('Use: "demo"','Use: "different"'),
            SOURCE.replace('Run: func(cmd *cobra.Command,args []string) {}','Run: func(cmd *cobra.Command,args []string) {modify()}'),
        ):
            with self.subTest(variant=variant):
                p.write_text(variant);self.assertEqual(analyze(self.root)[1]["commands"],{})
        p.write_text(SOURCE)
        self.put("extra.go","package main\nfunc init(){}")
        self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_manifest_replacement_and_symlinks(self):
        self.put("main.go",SOURCE)
        self.put("go.mod",MANIFEST+"replace github.com/spf13/cobra => ../other\n")
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        self.put("go.mod",MANIFEST)
        with tempfile.TemporaryDirectory() as external:
            path=Path(external)/"outside.go";path.write_text("SECRET_VALUE")
            try:(self.root/"outside.go").symlink_to(path)
            except OSError:self.skipTest("symlink unavailable")
            r,c=analyze(self.root)
            self.assertEqual(c["commands"],{})
            self.assertNotIn("SECRET_VALUE",json.dumps(r))

    def test_unverified_version_and_mixed_repo_discovery(self):
        self.put("main.go",SOURCE)
        self.put("go.mod",MANIFEST.replace("v1.9.1","v9.9.9"))
        r,c=analyze(self.root)
        self.assertEqual(c["commands"],{})
        self.assertIn("unverified-cobra-version",r["issues"])
        self.assertEqual(r["summary"]["commands"],2)
        self.put("go.mod",MANIFEST)
        self.put("pyproject.toml","[project]\nname='example'\n")
        result=subprocess.run([sys.executable,str(CLI),"source-catalog","--root",str(self.root),"--language","go","--format","catalog"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(result.stdout)["schema"],"docflags-go-source-catalog/v1")
        self.assertIn("go_source_discovery",discover(self.root,include_source=True))
        self.put("pkg/cmd/add.go", 'package cmd\nimport "github.com/spf13/cobra"\nvar add=&cobra.Command{Use:"add"}')
        report,_=analyze(self.root)
        self.assertEqual(report["summary"]["commands"],3)

    def test_native_help_oracle(self):
        # The optional binary is built only from the controlled SOURCE above.
        binary=os.environ.get("DOCFLAGS_COBRA_TEST_BINARY")
        if not binary:self.skipTest("optional controlled Cobra binary not built")
        self.put("main.go",SOURCE)
        _,catalog=analyze(self.root)
        for key in ("demo","demo run","demo r"):
            proc=subprocess.run([binary,*key.split()[1:],"--help"],capture_output=True,text=True,check=True)
            actual=parse_help(proc.stdout,"cobra")
            self.assertEqual({name:tuple(spec) for name,spec in catalog["commands"][key]["options"].items()},actual,key)
        proc=subprocess.run([binary,"--config","x","r","--output","y","--force"],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        proc=subprocess.run([binary,"run","--quiet"],capture_output=True,text=True)
        self.assertIn("unknown flag: --quiet",proc.stderr)
