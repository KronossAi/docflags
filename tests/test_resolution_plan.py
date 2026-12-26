"""Actionable diagnostics preserve proof, grouping and privacy."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import sys

from docflags_discovery import discover, discover_projects, detection_exit
from docflags_resolution_plan import ResolutionPlanner, snapshot

ROOT=Path(__file__).resolve().parents[1]


class ResolutionPlanTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def put(self,name,value):
        target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(value,encoding="utf-8")
    def docs(self,*rows,base="README.md"):
        self.put(base,"```sh\n"+"\n".join(rows)+"\n```\n")

    def test_grouping_and_proven_finding(self):
        self.docs("novel --unknown SECRET","novel --target SECRET2","curl --locatioon example.invalid",
                  "curl --output \"$PRIVATE_VAR\"","curl --location example.invalid")
        r=discover(self.root,presets=["curl-8.14.1"],interpret=True)
        plan=r["resolution_plan"]
        groups={(row["command"],row["reason"]):row for row in plan["groups"]}
        self.assertEqual(groups["novel","unknown-executable"]["occurrences"],2)
        self.assertEqual([x["line"] for x in groups["novel","unknown-executable"]["locations"]],[2,3])
        self.assertIn("reviewed-cli-definition",groups["novel","unknown-executable"]["required_evidence"])
        self.assertIn(("curl","opaque-arguments"),groups)
        self.assertEqual(plan["summary"]["unresolved_records"],3)
        self.assertEqual(plan["summary"]["proven_issue_records"],1)
        self.assertEqual(plan["summary"]["records_without_resolution_blocker"],1)
        self.assertNotIn("SECRET",json.dumps(plan));self.assertNotIn("PRIVATE_VAR",json.dumps(plan))
        self.assertNotIn("example.invalid",json.dumps(plan))
        self.assertEqual(detection_exit(r),1)

    def test_versions_missing_and_conflicting(self):
        self.put("package.json",'{"packageManager":"pnpm@12.18.0"}')
        self.docs("pnpm install", "curl --location example.invalid")
        r=discover(self.root,interpret=True)
        groups={x["command"]:x for x in r["resolution_plan"]["groups"]}
        self.assertEqual(groups["pnpm install"]["reason"],"version-catalog-missing")
        self.assertEqual(groups["pnpm install"]["version_evidence"][0]["declared_versions"],["12.18.0"])
        self.assertEqual(groups["curl"]["reason"],"version-unverified")
        self.put("package.json",'{"packageManager":"pnpm@12.30.1"}')
        r=discover(self.root,presets=["curl-8.14.1"],interpret=True)
        g=[x for x in r["resolution_plan"]["groups"] if x["command"]=="pnpm install"][0]
        self.assertEqual(g["reason"],"catalog-selection-needed")
        self.assertEqual(g["version_evidence"][0]["suggested_preset"],"pnpm-12.30.1")

    def test_sources_tasks_and_reference(self):
        self.put("package.json",json.dumps({"scripts":{"build":"custom-tool --target fixed"}}))
        self.put("custom-tool-help.txt","usage: custom-tool [OPTIONS]\n\noptions:\n  --target PATH  Target\n")
        self.put("tool.py","print('inert')")
        self.docs("custom-tool --target SECRET","python tool.py --secret SECRET2","npm run build -- --foo")
        r=discover(self.root,interpret=True)
        groups={(x["command"],x["reason"]) for x in r["resolution_plan"]["groups"]}
        self.assertIn(("custom-tool","reference-only"),groups)
        self.assertIn(("python ./tool.py","source-contract-unresolved"),groups)
        self.assertIn(("npm run build","project-task-contract-missing"),groups)
        self.assertNotIn("SECRET",json.dumps(r["resolution_plan"]))
        self.assertEqual(detection_exit(r),2)

    def test_parser_states_and_ignored_input(self):
        self.put("example.sh","#!/bin/sh\nwhile getopts 'v' opt; do\n case \"$opt\" in\n  v) : ;;\n  *) exit 2 ;;\n esac\ndone\n")
        self.docs("curl --output","curl --location \"$URL\"","$(unknown) --arg")
        r=discover(self.root,interpret=True,presets=["curl-8.14.1"])
        plan=r["resolution_plan"]
        states={x["reason"] for x in plan["groups"]}
        self.assertIn("terminal-value-unresolved",states)
        self.assertIn("opaque-arguments",states)
        self.assertTrue(plan["summary"].get("unresolved_ignored_records",0))
        self.assertNotIn("$URL",json.dumps(plan))
        self.assertNotIn("$(unknown)",json.dumps(plan))

    def test_presentation_limit_and_empty(self):
        plan=ResolutionPlanner({"tools":[]})
        plan.ignored("table-output-candidate",{"file":"README.md","line":2})
        plan.ignored("unresolved-expansion",{"file":"README.md","line":3})
        report=plan.report({"summary":{},"partial":False,"interpretation":{},"status_counts":{},"ignored_reasons":{"table-output-candidate":1}})
        self.assertEqual(report["summary"]["presentation_records"],1)
        self.assertEqual(report["summary"]["unresolved_ignored_records"],1)
        self.assertEqual(report["input_blockers"][0]["reason"],"no-eligible-records")
        self.docs("foo --a","bar --b","baz --c")
        with patch("docflags_resolution_plan.MAX_GROUPS",1):
            r=discover(self.root,interpret=True)
        p=r["resolution_plan"]
        self.assertTrue(p["truncated"])
        self.assertEqual(p["summary"]["unresolved_records"],3)
        self.assertEqual(p["reason_counts"]["unknown-executable"],3)
        self.assertEqual(len(p["groups"]),1)

    def test_reference_conflict_and_unobserved_spelling(self):
        self.put("a/tool-run-help.txt","usage: tool run [OPTIONS]\n\noptions:\n  --target PATH  Target\n")
        self.put("b/tool-run-help.txt","usage: tool run [OPTIONS]\n\noptions:\n  --target  Target toggle\n")
        self.docs("tool run --target SAMPLE","tool run --not-observed","tool other --arg")
        r=discover(self.root,interpret=True)
        actions={(x["command"],x["reason"]) for x in r["resolution_plan"]["groups"]}
        self.assertIn(("tool run","reference-conflict"),actions)
        self.assertIn(("tool run","reference-spelling-unobserved"),actions)
        self.assertIn(("tool","reference-command-scope"),actions)
        self.assertEqual(r["resolution_plan"]["summary"]["unresolved_records"],3)
        self.assertEqual(r["interpretation"]["findings"],[])

    def test_project_boundary_blocker(self):
        self.put("app/package.json","{}");self.put("lib/package.json","{}")
        with patch("docflags_discovery.MAX_PROJECTS",1):
            r=discover_projects(self.root)
        self.assertTrue(r["partial"])
        self.assertEqual(r["resolution_plan_input_blockers"][0]["reason"],"project-boundaries-unresolved")

    def test_multiroot_and_cli_output(self):
        self.put("app/package.json","{}");self.put("lib/package.json","{}")
        self.docs("novel --target sample",base="app/README.md")
        self.docs("novel --target sample",base="lib/README.md")
        r=discover_projects(self.root)
        self.assertEqual(r["resolution_plan_summary"]["unresolved_records"],2)
        reports=[p["report"]["resolution_plan"] for p in r["projects"] if p["project_root"]!="."]
        self.assertEqual([p["groups"][0]["occurrences"] for p in reports],[1,1])
        cmd=[sys.executable,str(ROOT/"docflags.py"),"detect-commands","--root",str(self.root/"app")]
        out=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
        self.assertEqual(out.returncode,2)
        self.assertIn("Missing evidence (1): novel [unknown-executable]",out.stdout)
        out=subprocess.run([sys.executable,str(ROOT/"docflags.py"),"discover","--interpret","--root",str(self.root/"app")],capture_output=True,text=True,timeout=10)
        self.assertEqual(out.returncode,0)
        self.assertIn("Missing evidence (1): novel [unknown-executable]",out.stdout)
