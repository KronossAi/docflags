"""Automatic reference discovery stays positive-only and offline."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import sys

from docflags_discovery import discover, discover_projects, detection_exit
from docflags_catalog import detector_help_catalog
from docflags_help_discovery import man_help, plain_help
from docflags import parse_help

ROOT = Path(__file__).resolve().parents[1]
MAN = r'''.TH "TOOL" "1"
.SH NAME
tool - example tool
.SH SYNOPSIS
.B tool [OPTIONS]
.SH OPTIONS
.TP
.B "\-\-quiet"
Quiet.
.TP
.B "\-\-output=FILE"
Output.
.SH EXAMPLES
.TP
.B "\-\-not-an-option"
Example.
'''


class HelpDiscoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def put(self, path, text):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")
        return file

    def docs(self, *rows, base="README.md"):
        self.put(base, "```sh\n" + "\n".join(rows) + "\n```\n")

    def native_help(self, name):
        p = argparse.ArgumentParser(prog=name)
        p.add_argument("--target")
        p.add_argument("--verbose", "-v", action="store_true")
        p.add_argument("--hidden", help=argparse.SUPPRESS)
        return p.format_help()

    def test_native_help_and_nested_scope(self):
        help_text = self.native_help("novel-tool run")
        path = self.put("docs/help/novel-tool-run.txt", help_text)
        self.docs("novel-tool run --target PRIVATE --verbose",
                  "novel-tool run --hidden PRIVATE", "novel-tool other --verbose")
        result = discover(self.root, interpret=True)
        self.assertEqual(result["status_counts"]["repository-help-prefix"], 2)
        self.assertEqual(result["repository_help_discovery"]["recognized_scopes"], 1)
        details = result["interpretation"]
        self.assertEqual(detection_exit(result), 2)
        self.assertEqual(details["findings"], [])
        self.assertEqual([(o["flag"],o["status"]) for o in details["repository_help_observations"]],
                         [("--target","documented-spelling"),("--verbose","documented-spelling"),("--hidden","spelling-not-observed")])
        definition = details["definitions"][0]
        self.assertEqual(definition["command"], "novel-tool run")
        self.assertIsNone(definition["provenance"]["declared_version"])
        self.assertEqual(definition["provenance"]["source"]["sha256"],hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertNotIn("PRIVATE", json.dumps(result))

    def test_man_and_different_command_title(self):
        self.put("docs/man/tool.1", MAN)
        self.docs("tool --quiet --output PRIVATE", "tool --not-an-option")
        result = discover(self.root, interpret=True)
        self.assertEqual(result["status_counts"], {"repository-help-prefix":2})
        opts = result["interpretation"]["definitions"][0]["options"]
        self.assertEqual({o["spelling"] for o in opts}, {"--quiet","--output"})
        self.assertIsNone(man_help(MAN.replace('"1"','"10"'),"tool"))
        self.assertIsNone(man_help(MAN.replace("TOOL","OTHER"),"tool"))
        self.assertIsNone(man_help(MAN.replace(".SH OPTIONS",".so other\n.SH OPTIONS"),"tool"))
        self.assertIsNone(man_help(MAN.replace("tool [OPTIONS]","tool other [OPTIONS]"),"tool"))

    def test_mismatch_and_conflicting_references(self):
        self.put("novel-help.txt", self.native_help("other"))
        self.put("a/novel-help.txt", self.native_help("novel"))
        self.put("b/novel.help.txt", self.native_help("novel").replace("--target", "--other"))
        self.docs("novel --target value")
        result = discover(self.root, interpret=True)
        self.assertEqual(result["repository_help_discovery"]["ambiguous_scopes"],1)
        self.assertEqual(result["repository_help_discovery"]["recognized_scopes"],1)
        self.assertEqual(result["status_counts"],{"repository-cross-reference-prefix":1})
        self.assertEqual(result["interpretation"]["repository_cross_reference_observations"][0]["status"],"single-reference-spelling")
        self.assertEqual(result["interpretation"]["findings"],[])

    def test_exclude_symlink_fixture_and_bound(self):
        file = self.put("actual/reference.txt",self.native_help("tool"))
        self.put("tests/tool-help.txt",self.native_help("tool"))
        self.put("docs/other-help.txt",self.native_help("other"))
        try:
            (self.root/"tool-help.txt").symlink_to(file)
        except OSError:
            pass
        self.docs("tool --target value", "other --target value")
        r=discover(self.root, interpret=True,exclusions=("docs",))
        self.assertNotIn("repository-help-prefix",r["status_counts"])
        with patch("docflags_help_discovery.MAX_ENTRIES",1):
            r=discover(self.root,interpret=True)
        self.assertTrue(r["repository_help_discovery"]["partial"])
        self.assertTrue(r["partial"])
        self.assertNotIn("repository-help-prefix",r["status_counts"])

    def test_explicit_and_selected_authority_precedence(self):
        text = self.native_help("tool")
        file=self.put("tool-help.txt",text)
        self.put("curl-help.txt",self.native_help("curl"))
        self.put("manual.json",json.dumps({"schema":"docflags-help-catalog/v1","commands":{"tool":[{"path":"tool-help.txt","version":"2.0","format":"argparse","source":"reviewed","sha256":hashlib.sha256(file.read_bytes()).hexdigest()}]}}))
        self.docs("tool --verbose","curl --location example.invalid")
        r=discover(self.root,interpret=True,presets=("curl-8.14.1",),help_catalog=detector_help_catalog(self.root,"manual.json"))
        self.assertEqual(r["status_counts"],{"selected-catalog-prefix":1,"supplied-help-prefix":1})
        self.assertEqual(r["repository_help_discovery"]["summary"]["shadowed"],2)

    def test_multi_project_and_cli_opt_out(self):
        for name, flag in (("app","--target"),("lib","--other")):
            self.put(f"{name}/package.json","{}")
            self.put(f"{name}/tool-help.txt",self.native_help("tool").replace("--target",flag))
            self.docs(f"tool {flag} value",base=f"{name}/README.md")
        r=discover_projects(self.root)
        self.assertEqual(r["status_counts"],{"repository-help-prefix":2})
        defs=[p["report"]["interpretation"]["definitions"] for p in r["projects"] if p["project_root"]!="."]
        self.assertEqual([x[0]["provenance"]["source"]["file"] for x in defs],["tool-help.txt","tool-help.txt"])
        self.assertNotEqual(defs[0][0]["provenance"]["source"]["sha256"],defs[1][0]["provenance"]["source"]["sha256"])
        cmd=[sys.executable,str(ROOT/"docflags.py"),"detect-commands","--root",str(self.root/"app"),"--format","json"]
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
        self.assertEqual(p.returncode,2)
        self.assertIn("repository-help-prefix",json.loads(p.stdout)["status_counts"])
        p=subprocess.run(cmd+["--no-auto-help"],capture_output=True,text=True,timeout=10)
        self.assertNotIn("repository-help-prefix",json.loads(p.stdout)["status_counts"])

    def test_usage_identity_only(self):
        self.assertIsNone(plain_help("Usage: foo bar [OPTIONS]\nOptions:\n  --target PATH  Target.","foo",parse_help))
        self.assertIsNone(plain_help("Usage: foo [OPTIONS]\nUsage: bar [OPTIONS]\nOptions:\n  --target PATH  Target.","foo",parse_help))
