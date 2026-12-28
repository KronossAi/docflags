"""Independent project boundaries, conflicting CLI names and version declarations."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from docflags_discovery import discover, discover_projects, detection_exit

ROOT = Path(__file__).resolve().parents[1]


class ProjectScopeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def put(self, path, text):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def python_project(self, folder, flag):
        self.put(f"{folder}/setup.cfg", "[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n")
        self.put(f"{folder}/cli.py", f'''import argparse
def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("{flag}", action="store_true")
    parser.parse_args()
''')

    def test_isolated_same_named_cli_and_nested_project(self):
        self.python_project("apps/a", "--alpha")
        self.python_project("apps/a/b", "--beta")
        self.put("apps/a/README.md", "```bash\ndemo --alpha\ndemo --beta\n```\n")
        self.put("apps/a/b/manual.md", "```bash\ndemo --beta\ndemo --alpha\n```\n")
        result = discover_projects(self.root)
        projects = {p["project_root"]:p["report"] for p in result["projects"]}
        self.assertEqual(set(projects), {".","apps/a","apps/a/b"})
        self.assertEqual(projects["."]["summary"].get("documents_read",0),0)
        self.assertEqual(result["summary"]["documents_read"],2)
        self.assertEqual(result["summary"]["records"],4)
        self.assertEqual(result["exit_code"],1)
        for folder, rejected, file in (("apps/a","--beta","README.md"),("apps/a/b","--alpha","manual.md")):
            findings=projects[folder]["interpretation"]["findings"]
            self.assertEqual([(f["file"],f["flag"]) for f in findings],[(file,rejected)])
            self.assertEqual(projects[folder]["interpretation"]["summary"]["argument-check-attempted"],2)
            accepted = "--alpha" if rejected=="--beta" else "--beta"
            for flag, code in ((accepted,0),(rejected,2)):
                # Execute only this test's inert, locally authored parser.
                native = subprocess.run([sys.executable,"-c",
                    "from cli import main; main()", flag],cwd=self.root/folder,
                    capture_output=True,text=True)
                self.assertEqual(native.returncode,code,native.stderr)

    def test_independent_exact_versions_and_exclusion(self):
        self.put("frontend/package.json",json.dumps({"packageManager":"pnpm@11.25.0"}))
        self.put("backend/package.json",json.dumps({"packageManager":"pnpm@12.30.1"}))
        self.put("frontend/README.md","```sh\npnpm --help\n```\n")
        self.put("backend/README.md","```sh\npnpm --help\n```\n")
        self.put("backend/private.md","```sh\nsecret-example\n```\n")
        self.put("node_modules/thirdparty/package.json","{}")
        self.put("vendor/other/package.json","{}")
        report=discover_projects(self.root,exclusions=["backend/private.md"])
        projects={p["project_root"]:p["report"] for p in report["projects"]}
        self.assertEqual(set(projects),{".","frontend","backend"})
        self.assertEqual(projects["frontend"]["selected_presets"],["pnpm-11.25.0"])
        self.assertEqual(projects["backend"]["selected_presets"],["pnpm-12.30.1"])
        self.assertNotIn("secret-example",json.dumps(report))
        self.assertEqual(report["summary"]["documents_read"],2)
        self.assertEqual(report["summary"]["records"],2)

    def test_declared_project_task_not_inherited_and_local_script(self):
        self.put("package.json", '{"scripts":{"root-only":"echo hello"}}')
        self.put("packages/cli/package.json", '{"scripts":{"nested-only":"echo hello"}}')
        self.put("packages/cli/run.py", 'import argparse\np=argparse.ArgumentParser(allow_abbrev=False)\np.add_argument("--nested",action="store_true")\np.parse_args()\n')
        self.put("packages/cli/README.md", "```sh\nnpm run nested-only\nnpm run root-only\npython run.py --nested\npython run.py --wrong\n```\n")
        report=discover_projects(self.root)
        child=report["projects"][1]["report"]
        self.assertEqual(child["status_counts"]["project-task-declared"],1)
        self.assertEqual(child["status_counts"]["project-script-unresolved"],1)
        self.assertEqual(child["interpretation"]["findings"][0]["flag"],"--wrong")
        self.assertTrue(all(x["file"]=="README.md" for row in child["commands"] for x in row["locations"]))

    def test_limits_fail_closed(self):
        self.python_project("a","--alpha")
        self.python_project("b","--beta")
        self.put("a/README.md","```sh\ndemo --alpha\n```\n")
        self.put("b/README.md","```sh\ndemo --beta\n```\n")
        with patch("docflags_discovery.MAX_PROJECTS",2):
            report=discover_projects(self.root)
            self.assertTrue(report["partial"])
            self.assertEqual(report["stop_reasons"],["project-limit"])
            self.assertEqual(report["projects"],[])
            self.assertEqual(report["exit_code"],2)
        with patch("docflags_discovery.MAX_FILES",1):
            report=discover_projects(self.root)
            self.assertTrue(report["partial"])
            self.assertEqual(report["summary"]["documents_read"],1)
            self.assertEqual(report["exit_code"],2)

    def test_marker_ownership_matches_direct_scan_and_source_bytes(self):
        source='import argparse\np=argparse.ArgumentParser(allow_abbrev=False)\np.add_argument("--{}",action="store_true")\np.parse_args()\n'
        self.put("tool.py",source.format("outer"))
        for marker,body in ((".justfile","build:\n"),("Taskfile.dist.yml","version: '3'\ntasks: {}\n"),
                            ("Taskfile.dist.yaml","version: '3'\ntasks: {}\n"),("PACKAGE.JSON","{}")):
            with self.subTest(marker=marker), tempfile.TemporaryDirectory(dir=self.root) as work:
                child=Path(work)
                (child/marker).write_bytes(body.encode())
                if marker=="PACKAGE.JSON" and not (child/"package.json").exists():
                    self.assertEqual(len(discover_projects(self.root)["projects"]),1)
                    continue
                script=source.format("inner").encode()
                (child/"tool.py").write_bytes(script)
                for flag in ("inner","outer"):
                    (child/"README.md").write_text(f"~~~sh\npython tool.py --{flag}\n~~~\n")
                    direct=discover(child,interpret=True)
                    report=discover_projects(self.root)
                    self.assertEqual(report["exit_code"],detection_exit(direct))
                    self.assertEqual(report["summary"]["documents_read"],1)
                    owner,=[p for p in report["projects"] if p["report"]["summary"].get("records")]
                    self.assertEqual(owner["project_root"],child.name)
                    self.assertEqual(owner["markers"],[marker])
                    definition,=owner["report"]["interpretation"]["definitions"]
                    self.assertEqual(definition["provenance"]["source"]["sha256"],hashlib.sha256(script).hexdigest())

    def test_unverified_case_alias_stops_before_parent_scan(self):
        self.put("sub/PACKAGE.JSON","{}")
        self.put("sub/README.md","~~~sh\npython tool.py --outer\n~~~")
        lstat=Path.lstat
        def guarded(path):
            if path.name=="package.json":raise PermissionError
            return lstat(path)
        with patch.object(Path,"lstat",guarded):
            report=discover_projects(self.root)
        self.assertTrue(report["partial"])
        self.assertEqual(report["exit_code"],2)
        self.assertEqual(report["projects"],[])

    def test_opt_in_and_cli_text_json(self):
        self.python_project("a","--alpha")
        self.put("a/README.md","```sh\ndemo --alpha\n```\n")
        plain=discover(self.root,interpret=True)
        self.assertNotIn("projects",plain)
        self.assertEqual(plain["status_counts"],{"uncovered-executable":1})
        for output in ("json","text"):
            proc=subprocess.run([sys.executable,str(ROOT/"docflags.py"),"detect-commands","--all-projects","--root",str(self.root),"--format",output],capture_output=True,text=True)
            # A resolved prefix does not guarantee a completed contract.
            self.assertEqual(proc.returncode,2,proc.stderr+proc.stdout[:2000])
            self.assertIn("nearest marked project directory",proc.stdout)
            self.assertIn("source-command-resolved",proc.stdout)

    def test_symlink_project_not_traversed(self):
        with tempfile.TemporaryDirectory() as external:
            path=Path(external)
            (path/"package.json").write_text("{}")
            try:
                (self.root/"link").symlink_to(path,target_is_directory=True)
            except OSError:
                self.skipTest("symlinks are unavailable")
            report=discover_projects(self.root)
            self.assertEqual([p["project_root"] for p in report["projects"]],["."])


if __name__=="__main__":
    unittest.main()
