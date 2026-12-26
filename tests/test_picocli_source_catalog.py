import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags import normalize_catalog, source_lint
from docflags_picocli import analyze
from docflags_discovery import discover

CLI=Path(__file__).parent.parent/"docflags.py"
POM='''<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion><groupId>example</groupId><artifactId>demo</artifactId><version>1.0</version>
  <properties><picocli.version>4.7.7</picocli.version></properties>
  <dependencies><dependency><groupId>info.picocli</groupId><artifactId>picocli</artifactId><version>${picocli.version}</version></dependency></dependencies>
</project>
'''
SOURCE='''import picocli.CommandLine;
import picocli.CommandLine.*;

@Command(name="demo", mixinStandardHelpOptions=true, version="1.0", subcommands={Demo.Run.class, Demo.Status.class})
public class Demo implements Runnable {
    @Option(names={"-c","--config"}, scope=ScopeType.INHERIT)
    String config;
    @Option(names="--quiet")
    boolean quiet;
    public void run() {}
    public static void main(String[] args) { System.exit(new CommandLine(new Demo()).execute(args)); }

    @Command(name="run", aliases={"r"}, mixinStandardHelpOptions=true)
    static class Run implements Runnable {
        @Option(names={"-o","--output"})
        String output;
        @Option(names="--color", negatable=true)
        boolean color;
        public void run() {}
    }

    @Command(name="status")
    static class Status implements Runnable {
        @Option(names={"-v","--verbose"})
        boolean verbose;
        public void run() {}
    }
}
'''
MIXIN='''import picocli.CommandLine;
import picocli.CommandLine.*;
@Command(name="demo")
public class Demo implements Runnable {
    @Mixin Common common;
    @Option(names="--output")
    String output;
    static class Common {
        @Option(names="--dry-run")
        boolean dryRun;
        @Option(names={"-c","--config"})
        String config;
    }
    public void run() {}
    public static void main(String[] args) { System.exit(new CommandLine(new Demo()).execute(args)); }
}
'''


class PicocliTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.put("pom.xml",POM)
        self.put("src/main/java/Demo.java",SOURCE)

    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);return p

    def test_graph_native_shape_and_audit(self):
        report,c=analyze(self.root)
        self.assertEqual(report["summary"],{"files":1,"declarations":3,"option_spellings":9,"exportable_prefixes":4})
        self.assertEqual(set(c["commands"]),{"demo","demo run","demo r","demo status"})
        self.assertEqual(c["commands"]["demo run"]["options"]["--no-color"],["--color",False])
        self.assertEqual(c["commands"]["demo run"]["options"]["-c"],["--config",True])
        self.assertIn("--version",c["commands"]["demo run"]["options"])
        self.assertNotIn("--quiet",c["commands"]["demo run"]["options"])
        self.assertEqual(discover(self.root,include_source=True)["java_source_discovery"],report)
        proc=subprocess.run([sys.executable,str(CLI),"source-catalog","--root",str(self.root),"--format","catalog"],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(proc.stdout),c)
        path=self.put("catalog.json",proc.stdout)
        specs=normalize_catalog(path)
        doc="```bash\ndemo --config foo --quiet r -o bar --no-color\ndemo run --config bar -o file\ndemo run --quiet\ndemo run --bad\n```"
        self.put("README.md",doc)
        findings,count=source_lint(doc,specs,shell_mode="structured")
        self.assertEqual(count,4)
        self.assertEqual([(x["line"],x["flag"]) for x in findings],[(4,"--quiet"),(5,"--bad")])
        p=subprocess.run([sys.executable,str(CLI),"audit","--workspace-root",str(self.root),"--root",str(self.root),"--catalog",str(path),"--shell-mode","structured","--format","json"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1,p.stderr)
        self.assertEqual(json.loads(p.stdout)["summary"]["findings"],2)

    def test_mixin_and_no_help_defaults(self):
        self.put("src/main/java/Demo.java",MIXIN)
        _,c=analyze(self.root)
        self.assertEqual(c["commands"]["demo"]["options"],{"--dry-run":["--dry-run",False],"--config":["--config",True],"-c":["--config",True],"--output":["--output",True]})

    def test_fingerprints_and_tamper(self):
        _,c=analyze(self.root);p=self.put("catalog.json",json.dumps(c))
        normalize_catalog(p)
        c["commands"]["demo"]["options"]["--fake"]=["--fake",False]
        p.write_text(json.dumps(c))
        with self.assertRaises(ValueError):normalize_catalog(p)
        _,c=analyze(self.root);p.write_text(json.dumps(c))
        self.put("src/main/java/Demo.java",SOURCE+"\n// updated")
        with self.assertRaises(ValueError):normalize_catalog(p)

    def test_literal_annotations_qualified_and_comments(self):
        s=SOURCE.replace("import picocli.CommandLine.*;","").replace("@Command(","@CommandLine.Command(").replace("@Option(","@CommandLine.Option(").replace("ScopeType.INHERIT","CommandLine.ScopeType.INHERIT")
        s='/* @Command(name="phantom") */\n'+s
        self.put("src/main/java/Demo.java",s)
        r,c=analyze(self.root);self.assertEqual(len(c["commands"]),4)
        self.assertNotIn("phantom",json.dumps(r))

    def test_unsafe_dynamic_cases(self):
        for v in (
            SOURCE.replace('scope=ScopeType.INHERIT','scope=dynamic()'),
            SOURCE.replace('names="--quiet"','names="--quiet", arity="0..1"'),
            SOURCE.replace('names="--quiet"','names="--quiet", converter=Custom.class'),
            SOURCE.replace('boolean quiet;','boolean quiet=setup();'),
            SOURCE.replace('public void run() {}','public void run() { setup(); }'),
            SOURCE.replace('Demo.Run.class','Other.Run.class'),
            SOURCE.replace('static class Run','class Run'),
            SOURCE.replace('new CommandLine(new Demo()).execute(args)','new CommandLine(new Demo()).setPosixClusteredShortOptionsAllowed(false).execute(args)'),
            SOURCE.replace('names="--quiet"','names="--help"'),
            SOURCE.replace('names={"-c","--config"}','names={"-c","--config"}, names="--fake"'),
        ):
            with self.subTest(v=v):
                self.put("src/main/java/Demo.java",v)
                self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_real_style_gradle_partial(self):
        (self.root/"pom.xml").unlink()
        self.put("build.gradle",'dependencies {\n implementation "info.picocli:picocli:$picoVersion"\n}\n')
        self.put("gradle.properties","picoVersion = 4.7.7\n")
        self.put("src/main/java/Demo.java",SOURCE.replace("implements Runnable","extends Base"))
        r,c=analyze(self.root)
        self.assertEqual(r["picocli_version"],"4.7.7")
        self.assertEqual(c["commands"],{})
        self.assertEqual(r["summary"]["option_spellings"],9)

    def test_manifest_and_symlink_fail_closed(self):
        self.put("pom.xml",POM.replace("4.7.7","4.7.6"))
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        self.put("pom.xml",'<!DOCTYPE project [<!ENTITY x SYSTEM "file:///etc/passwd">]>'+POM)
        self.assertEqual(analyze(self.root)[1]["commands"],{})
        self.put("pom.xml",POM)
        p=self.root/"src/main/java/Demo.java";p.unlink()
        with tempfile.TemporaryDirectory() as external:
            other=Path(external)/"outside.java";other.write_text(SOURCE)
            p.symlink_to(other)
            self.assertEqual(analyze(self.root)[1]["commands"],{})

    def test_native_oracles(self):
        native=os.environ.get("DOCFLAGS_PICOCLI_NATIVE_DIR")
        if not native:self.skipTest("controlled Picocli fixture unavailable")
        base=Path(native)
        self.assertEqual((base/"Demo.java").read_text(),SOURCE)
        for args,ok in [(["--config","foo","--quiet","r","-o","bar","--no-color"],True),(["run","--config","bar","-o","file"],True),(["run","--quiet"],False),(["run","--bad"],False),(["run","--help"],True)]:
            p=subprocess.run(["java","-cp",str(base/"picocli.jar"),str(base/"Demo.java"),*args],capture_output=True,text=True,timeout=20)
            self.assertEqual(p.returncode==0,ok,p.stderr)
        mixin=base.parent/"dfpico-native-mix/src/main/java/Demo.java"
        self.assertEqual(mixin.read_text(),MIXIN)
        p=subprocess.run(["java","-cp",str(base/"picocli.jar"),str(mixin),"--dry-run","--config","foo","--output","bar"],capture_output=True,text=True,timeout=20)
        self.assertEqual(p.returncode,0,p.stderr)
