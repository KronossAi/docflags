"""Synthetic responses only. These tests are not native evidence."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from tools import replay_dockerfile_oracle as docker
from tools import replay_workflow_yaml_oracle as workflow


def docker_rows():
    return [dict(instruction="RUN", start=line, end={4:5, 8:10}.get(line,line),
                 json=(line == 6), args=args, flags=None) for line,args in [
        (2,["gh pr list --unverified"]), (4,["gh pr list   --bad"]),
        (6,["gh","pr","list","--search","$LITERAL"]),
        (7,["gh pr list --bad-mount"]), (8,["<<EOF"]), (11,["gh pr list --after"]),
        (13,["gh pr list --reset"]), (15,["gh pr list --declared"])]]


def workflow_rows():
    return [dict(line=n,style=style,value="gh pr list --state "+state) for n,style,state in [
        (7,0,"open"), (8,2,"closed"), (9,8,"merged\ngh pr list --state all"),
        (12,16,"open\n"), (15,0,"${{ inputs.state }}"), (19,0,"open"),
        (20,0,"closed"), (25,0,"open")]]


class ProbeTests(unittest.TestCase):
    def probe_module(self, script):
        folder = "dockerfile_oracle" if script is docker else "workflow_yaml_oracle"
        module = Path(__file__).resolve().parents[1] / "tools" / folder
        if not (module/"go.mod").is_file():
            self.skipTest("Go module unavailable in source export")
        return module

    def invoke(self, script, raw, *, expected=0, change=None, wrong_hash=False):
        source = Path(__file__).resolve()
        sha = hashlib.sha256(source.read_bytes()).hexdigest()
        module = self.probe_module(script)
        lines = (module/"go.mod").read_text().splitlines()
        name = next(s.split()[1] for s in lines if s.startswith("module "))
        dep = next(s.split(" ",1)[1] for s in lines if s.startswith("require ") and s != "require (")
        pin = next(s for s in (module/"go.sum").read_text().splitlines() if s.startswith(dep+" "))
        meta = f"\tpath\t{name}\n\tmod\t{name}\t(devel)\n\tdep\t{pin}\n"
        if change:
            meta = change(meta)
        out, err = io.StringIO(), io.StringIO()
        argv = ["test",str(source),"--expected-sha256","0"*64 if wrong_hash else sha]
        with patch.object(sys,"argv",argv), patch("tools.verified_probe.subprocess.check_output",
                side_effect=[meta,raw]) as call, redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(script.main(),expected,err.getvalue())
        self.assertEqual(call.call_count,0 if wrong_hash else 1 if change else 2)
        if expected:
            self.assertEqual(out.getvalue(),"")
            self.assertIn("failed",err.getvalue())
            return
        result = json.loads(out.getvalue())
        self.assertEqual(result["native_parser"],dep)
        self.assertEqual(result["probe_sha256"],sha)
        self.assertEqual(result["module_sum"],pin.split()[-1])
        self.assertEqual(result["explicit_abstentions"],3)
        self.assertEqual(result["literal_RUN_matches" if script is docker else "literal_run_matches"],5)

    def test_identity_before_execution(self):
        for script in (docker,workflow):
            self.invoke(script,"[]",wrong_hash=True,expected=1)
            for change in (lambda s:"",lambda s:s.replace("docflags.example","unrelated",1),
                           lambda s:s.replace("\tmod\t","\tmod\twrong/"),
                           lambda s:s.replace("\tmod\t","\tmissing\t"),
                           lambda s:s.replace(" v"," v9"), lambda s:s.replace("h1:","h1:invalid"),
                           lambda s:s+"\t=>\tlocal\n",lambda s:s+s):
                self.invoke(script,"[]",expected=1,change=change)

    def test_dockerfile_dependency_floors(self):
        # Simulated metadata follows go.mod, so it cannot detect a rollback by itself.
        module = self.probe_module(docker)
        lines = (module / "go.mod").read_text(encoding="utf-8").splitlines()
        for prefix, minimum in (("go ", (1, 26, 8)),
                                ("require github.com/moby/buildkit v", (0, 35, 2))):
            with self.subTest(directive=prefix):
                versions = [line[len(prefix):] for line in lines if line.startswith(prefix)]
                self.assertEqual(len(versions), 1)
                self.assertRegex(versions[0], r"^[0-9]+\.[0-9]+\.[0-9]+$")
                self.assertGreaterEqual(tuple(map(int, versions[0].split("."))), minimum)

    def test_dockerfile(self):
        rows = docker_rows()
        self.invoke(docker,json.dumps(rows))
        for bad in (rows[:-1],rows+[dict(rows[-1], start=14)], [dict(rows[1],args=["wrong"])]+rows,
                    [rows[0],dict(rows[1],args=["wrong"]),*rows[2:]],
                    [dict(rows[0],start=True)]+rows[1:],
                    [dict(rows[0],json=0)]+rows[1:], [dict(rows[0],flags="bad")]+rows[1:]):
            self.invoke(docker,json.dumps(bad),expected=1)
        self.invoke(docker,json.dumps(rows).replace('"start": 2','"start": 1, "start": 2'),expected=1)

    @unittest.skipUnless(importlib.util.find_spec("yaml"),"optional workflow parser unavailable")
    def test_workflow(self):
        rows = workflow_rows()
        self.invoke(workflow,json.dumps(rows))
        for bad in ([],rows[:-1],rows+rows[:1],[dict(rows[0],value="wrong")]+rows[1:],
                    [dict(rows[0],value=rows[0]["value"]+"\n")]+rows[1:],
                    [rows[0],dict(rows[1],line=7)]+rows[2:]):
            self.invoke(workflow,json.dumps(bad),expected=1)
