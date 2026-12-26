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
MANIFEST='module example.com/demo\ngo 1.22\nrequire github.com/spf13/cobra v1.9.1\n'
MAIN='''package main
import "example.com/demo/cmd"
func main(){ cmd.Execute() }
'''
ROOT='''package cmd
import "github.com/spf13/cobra"
import "example.com/demo/cmd/child"
func NewRoot() *cobra.Command {
 root := &cobra.Command{Use:"demo"}
 root.PersistentFlags().StringP("config","c","","config")
 root.Flags().Bool("quiet",false,"quiet")
 root.AddCommand(child.NewRun())
 return root
}
func Execute() { NewRoot().Execute() }
'''
CHILD='''package child
import c "github.com/spf13/cobra"
func NewRun() *c.Command {
 cmd := &c.Command{Use:"run",Aliases:[]string{"r"},Run:func(cmd *c.Command,args []string){}}
 flags := cmd.Flags()
 flags.StringP("output","o","","output")
 flags.Bool("force",false,"force")
 return cmd
}
'''


class CobraFactoryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.put("go.mod",MANIFEST)
        self.put("main.go",MAIN)
        self.put("cmd/root.go",ROOT)
        self.put("cmd/child/run.go",CHILD)

    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding="utf-8");return p

    def test_cross_package_factory_export(self):
        r,c=analyze(self.root)
        self.assertEqual(r["factory_discovery"]["summary"],{"factories":2,"links":1,"option_spellings":6,"exportable_prefixes":3})
        self.assertEqual(set(c["commands"]),{"demo","demo run","demo r"})
        self.assertEqual(c["commands"]["demo run"]["source"]["file"],"cmd/child/run.go")
        self.assertEqual(c["commands"]["demo"]["source"]["file"],"cmd/root.go")
        self.assertEqual(r["factory_discovery"]["links"][0]["factory"],"NewRun")
        self.assertEqual(discover(self.root,include_source=True)["go_source_discovery"],r)
        proc=subprocess.run([sys.executable,str(CLI),"source-catalog","--root",str(self.root),"--language","go","--format","catalog"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(proc.stdout),c)
        path=self.put("catalog.json",proc.stdout);specs=normalize_catalog(path)
        doc="```bash\ndemo --config x r --output y --force\ndemo run --quiet\ndemo run --fake\n```"
        self.put("README.md",doc)
        findings,n=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(n,3)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(3,"--quiet"),(4,"--fake")])
        p=subprocess.run([sys.executable,str(CLI),"audit","--workspace-root",str(self.root),"--root",str(self.root),"--catalog",str(path),"--shell-mode","structured","--format","json"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr)
        self.assertEqual(json.loads(p.stdout)["summary"]["findings"],2)
        self.put("cmd/child/run.go",CHILD+"\n// updated\n")
        with self.assertRaises(ValueError):normalize_catalog(path)

    def test_same_package_factory_and_alias_assignment(self):
        self.put("cmd/root.go",ROOT.replace('import "example.com/demo/cmd/child"\n','').replace('root.AddCommand(child.NewRun())','sub := NewRun()\n root.AddCommand(sub)'))
        self.put("cmd/run.go",CHILD.replace("package child","package cmd"))
        # Remove the now-unreferenced package from this controlled test fixture.
        (self.root/"cmd/child/run.go").unlink()
        r,c=analyze(self.root)
        self.assertEqual(r["factory_discovery"]["summary"],{"factories":2,"links":1,"option_spellings":6,"exportable_prefixes":3})
        self.assertIn("demo r",c["commands"])

    def test_dynamic_factory_arguments_and_error_return_are_evidence(self):
        self.put("cmd/root.go",ROOT.replace('func NewRoot() *cobra.Command','func NewRoot(cfg string) (*cobra.Command,error)').replace('child.NewRun()','child.NewRun(cfg)').replace('return root','return root,nil'))
        self.put("cmd/child/run.go",CHILD.replace('NewRun()','NewRun(cfg string)'))
        r,c=analyze(self.root)
        self.assertEqual(c["commands"],{})
        self.assertEqual(r["factory_discovery"]["summary"]["factories"],2)
        self.assertEqual(r["factory_discovery"]["summary"]["links"],1)
        self.assertFalse(r["factory_discovery"]["links"][0]["zero_arguments"])
        self.assertTrue(next(x for x in r["factory_discovery"]["factories"] if x["function"]=="NewRoot")["returns_error"])

    def test_dynamic_graphs_fail_closed(self):
        p=self.root/"cmd/root.go";child=self.root/"cmd/child/run.go"
        for variant in (
            ROOT.replace("root.AddCommand(child.NewRun())","if condition {root.AddCommand(child.NewRun())}"),
            ROOT.replace("root.AddCommand(child.NewRun())","root.AddCommand(child.NewRun(),child.NewRun())"),
            ROOT.replace("root.AddCommand(child.NewRun())","root.AddCommand(NewRoot())"),
            ROOT.replace("root.AddCommand(child.NewRun())","root.AddCommand(external())"),
            ROOT.replace("root.AddCommand(child.NewRun())","root.AddCommand(child.NewRun())\n register(root)"),
            ROOT.replace("return root","return root\n mutate(root)"),
            ROOT.replace("func Execute()","func init()"),
            ROOT.replace("func Execute()","func Execute(x int)"),
            ROOT.replace('import "github.com/spf13/cobra"','import "github.com/spf13/cobra"\nimport "fmt"'),
        ):
            with self.subTest(variant=variant):
                p.write_text(variant);self.assertEqual(analyze(self.root)[1]["commands"],{})
        p.write_text(ROOT)
        for variant in (
            CHILD.replace("flags.Bool","mutate(flags)\n flags.Bool"),
            CHILD.replace("flags.Bool","flags = other\n flags.Bool"),
            CHILD.replace('cmd.Flags()','cmd.LocalFlags()'),
            CHILD.replace('flags.Bool("force",false,"force")','flags.Bool("config",false,"force")'),
            "//go:build linux\n"+CHILD,
            CHILD.replace("package child","package wrong"),
        ):
            with self.subTest(variant=variant):
                child.write_text(variant);self.assertEqual(analyze(self.root)[1]["commands"],{})
        child.write_text(CHILD)
        self.put("cmd/child/extra.go","package child\nfunc init(){}")
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        (self.root/"cmd/child/extra.go").unlink()
        self.put("cmd/child/go.mod","module example.com/demo/cmd/child\n")
        self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_parent_local_before_child_is_not_silently_ignored(self):
        _,c=analyze(self.root)
        path=self.put("catalog.json",json.dumps(c));specs=normalize_catalog(path)
        doc="```bash\ndemo --config foo --quiet r -o out --force\ndemo --quiet run --output x\ndemo --quiet\ndemo --config foo r -o out --force\n```"
        findings,n=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(n,4)
        self.assertEqual([(x["line"],x["command"],x["flag"]) for x in findings],[(2,"demo r","--quiet"),(3,"demo run","--quiet")])

    def test_native_help_oracle(self):
        binary=os.environ.get("DOCFLAGS_COBRA_FACTORY_TEST_BINARY")
        if not binary:self.skipTest("optional controlled factory CLI not built")
        _,c=analyze(self.root)
        for key in ("demo","demo run","demo r"):
            p=subprocess.run([binary,*key.split()[1:],"--help"],capture_output=True,text=True,check=True)
            self.assertEqual({name:tuple(spec) for name,spec in c["commands"][key]["options"].items()},parse_help(p.stdout,"cobra"),key)
        p=subprocess.run([binary,"--config","x","r","--output","y","--force"],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(p.stderr,"")
        p=subprocess.run([binary,"run","--quiet"],capture_output=True,text=True)
        self.assertIn("unknown flag: --quiet",p.stderr)
        p=subprocess.run([binary,"--quiet","run","--output","x"],capture_output=True,text=True)
        self.assertIn("unknown flag: --quiet",p.stderr)
