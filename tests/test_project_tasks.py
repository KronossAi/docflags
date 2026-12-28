"""Project task declarations and literal npm argument forwarding."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from docflags_discovery import discover, safe_name
from docflags_project_tasks import ProjectTasks

ROOT = Path(__file__).resolve().parents[1]


class ProjectTaskTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def put(self, path, text):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def docs(self, *rows):
        self.put("README.md", "```sh\n" + "\n".join(rows) + "\n```\n")

    def manifest(self, scripts):
        self.put("package.json", json.dumps({"name": "fixture", "scripts": scripts}))

    def test_npm_wrapper_forwards_to_exact_version_and_never_executes(self):
        self.manifest({"get": "curl", "complex": "touch MARKER; curl", "private": "curl PRIVATE_BODY"})
        self.docs("npm run get -- --location https://example.invalid/PRIVATE_URL",
                  "npm run get -- --locatioon https://example.invalid/PRIVATE_URL",
                  "npm run complex -- --locatioon",
                  "npm run private -- --locatioon", "npm run get --location",
                  "npm run imaginary")
        report = discover(self.root, presets=["curl-8.14.1"], interpret=True)
        details = report["interpretation"]
        self.assertEqual(report["status_counts"], {"project-task-declared": 5, "project-script-unresolved": 1})
        self.assertEqual(details["summary"]["project-task-delegated-check"], 2)
        self.assertEqual(details["summary"]["project-task-argument-unresolved"], 3)
        self.assertEqual(details["summary"]["argument-check-attempted"], 2)
        self.assertEqual([(x["project_task"], x["command"], x["flag"]) for x in details["findings"]],
                         [("npm run get", "curl", "--locatioon")])
        defs = {x["command"]: x for x in details["definitions"]}
        self.assertEqual(defs["npm run get"]["delegated_command"], "curl")
        self.assertEqual(defs["npm run get"]["provenance"]["source"]["file"], "package.json")
        self.assertEqual(len(defs["npm run get"]["provenance"]["source"]["sha256"]), 64)
        self.assertEqual(defs["npm run complex"]["argument_contract"], "declaration-only")
        self.assertIn("curl", defs)
        unknown = next(x for x in report["commands"] if x["status"] == "project-script-unresolved")
        self.assertEqual(unknown["project_task_evidence"]["reason"], "not-in-root-task-inventory")
        self.assertEqual({x["name"] for x in report["project_task_inventory"]}, {"get", "complex", "private"})
        for hidden in ("PRIVATE_URL", "PRIVATE_BODY", "MARKER", "imaginary"):
            self.assertNotIn(hidden, json.dumps(report))
        self.assertFalse((self.root / "MARKER").exists())

    def test_forward_to_fresh_project_source_contract(self):
        self.put("setup.cfg", "[options.entry_points]\nconsole_scripts =\n  demo = cli:main\n")
        self.put("cli.py", '''import argparse
def main():
    p=argparse.ArgumentParser(allow_abbrev=False)
    s=p.add_subparsers(required=True)
    r=s.add_parser("run",allow_abbrev=False)
    r.add_argument("--mode",choices=["fast","slow"],required=True)
    p.parse_args()
''')
        self.manifest({"serve": "demo run"})
        self.docs("npm run serve -- --mode fast", "npm run serve -- --mode SECRET_VALUE", "npm run serve")
        details = discover(self.root, interpret=True)["interpretation"]
        self.assertEqual(details["summary"]["project-task-delegated-check"], 3)
        self.assertEqual({x["kind"] for x in details["findings"]}, {"invalid-option-value", "missing-required-option"})
        self.assertNotIn("SECRET_VALUE", json.dumps(details))

    def test_wrapper_parser_dispatch_abstains_instead_of_checking_root(self):
        self.manifest({"vcs": "git"})
        self.docs("npm run vcs -- clone --depth 1 sample")
        r = discover(self.root, presets=["git-2.56.1"], interpret=True)
        self.assertEqual(r["interpretation"]["summary"]["project-task-argument-unresolved"], 1)
        self.assertEqual(r["interpretation"]["findings"], [])

    def test_make_and_just_declared_no_false_negative_claim(self):
        self.put("Makefile", "build check: ; @echo PRIVATE_RECIPE\ninstall: VAR = value\n"
                 "target := fake\npattern%: ; @echo no\ncontinued: \\\n  fake: ignored\n"
                 "\tsecret: ignored\n")
        self.put("justfile", "build:\n  echo PRIVATE_JUST\ncheck: build\nparam x:\n  echo {{x}}\n")
        self.docs("make build", "make check", "make install", "make imaginary",
                  "just build", "just check", "just param arg")
        r = discover(self.root, interpret=True)
        declared = {x["name"] for x in r["commands"] if x["status"] == "project-task-declared"}
        self.assertEqual(declared, {"make build", "make check", "just build", "just check"})
        defs = r["interpretation"]["definitions"]
        self.assertEqual(len(defs), 4)
        self.assertEqual({x["name"] for x in r["commands"] if x["status"] == "project-task-unresolved"}, {"make", "just"})
        self.assertNotIn("imaginary", json.dumps(r))
        self.assertEqual({x["provenance"]["declaration_kind"] for x in defs}, {"make-target", "just-recipe"})
        self.assertEqual(r["interpretation"]["summary"]["project-task-argument-unresolved"], 4)
        self.assertNotIn("PRIVATE_", json.dumps(r))

    def test_case_aliases_preserve_exact_names_and_real_ambiguity(self):
        self.put("Justfile", "build:\n")
        self.put("Makefile", "build:\n")
        tasks = ProjectTasks(self.root, safe_name)
        self.assertEqual(tasks.entries["just-recipe"]["build"]["file"], "Justfile")
        self.assertEqual(tasks.entries["make-target"]["build"]["file"], "Makefile")
        if not (self.root / "justfile").exists():
            self.put("justfile", "other:\n")
            self.assertNotIn("just-recipe", ProjectTasks(self.root, safe_name).entries)
        self.put("GNUmakefile", "primary:\n")
        self.assertEqual(set(ProjectTasks(self.root, safe_name).entries["make-target"]), {"primary"})

    def test_ambiguous_lookup_is_bounded_even_on_case_sensitive_hosts(self):
        from docflags_project_tasks import _choose, JUSTFILES
        self.put("Justfile", "build:\n")
        with patch.object(Path, "exists", lambda p: p.name.lower() == "justfile"):
            self.assertEqual(_choose(self.root, JUSTFILES), "Justfile")
            with patch("docflags_project_tasks.MAX_ROOT_ENTRIES", 0):
                with self.assertRaisesRegex(ValueError, "directory limit"):
                    _choose(self.root, JUSTFILES)

    def test_dynamic_make_and_ambiguous_symlinks_abstain(self):
        self.put("Makefile", "ifdef FLAG\npossible:\nendif\n")
        self.put("justfile", "one:\n")
        # A second write to Justfile could overwrite justfile on Windows.
        self.put(".justfile", "two:\n")
        self.docs("make possible", "just one", "just two")
        r = discover(self.root, interpret=True)
        self.assertNotIn("project-task-declared", r["status_counts"])
        self.assertEqual({x["status"] for x in r["project_task_sources"]}, {"unresolved"})
        with tempfile.TemporaryDirectory() as external:
            path = Path(external) / "external"
            path.write_text("external:\n")
            (self.root / "GNUmakefile").symlink_to(path)
            tasks = ProjectTasks(self.root, safe_name)
            self.assertNotIn("make-target", tasks.entries)

    def test_taskfile_aliases_internal_and_yaml_safety(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("optional YAML reader")
        self.put("Taskfile.yml", """version: '3'
tasks:
  build:
    aliases: [b]
    cmds: [echo PRIVATE_TASK]
  hidden:
    internal: true
    cmds: [echo no]
  other:
    aliases: [b]
    cmds: [echo other]
  lint:
    aliases: [l]
    cmds: [echo lint]
""")
        self.docs("task build", "task b", "task hidden", "task other", "task l")
        r = discover(self.root, interpret=True)
        declared = {x["name"] for x in r["commands"] if x["status"] == "project-task-declared"}
        self.assertEqual(declared, {"task build", "task other", "task l"})
        definition = next(x for x in r["interpretation"]["definitions"] if x["command"] == "task l")
        self.assertEqual(definition["provenance"]["source"]["canonical"], "lint")
        self.assertNotIn("PRIVATE_TASK", json.dumps(r))
        self.put("Taskfile.yml", "version: '3'\ntasks: &x {build: *x}\n")
        self.assertEqual(ProjectTasks(self.root, safe_name).sources[0]["status"], "unresolved")
        self.put("Taskfile.yml", "version: '3'\ntasks: {build: [], build: []}\n")
        self.assertEqual(ProjectTasks(self.root, safe_name).sources[0]["status"], "unresolved")

    def test_bounds_and_cli_exit_codes(self):
        self.manifest({"fetch": "curl"})
        self.docs("npm run fetch -- --location https://example.invalid")
        argv = [sys.executable, str(ROOT / "docflags.py"), "detect-commands", "--root", str(self.root),
                "--preset", "curl-8.14.1", "--format", "json"]
        for example, code in (("npm run fetch -- --location https://example.invalid", 0),
                              ("npm run fetch -- --locatioon https://example.invalid", 1),
                              ("npm run missing", 2),
                              ("npm run fetch --location", 2)):
            self.docs(example)
            result = subprocess.run(argv, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, code, result.stderr)
        with patch("docflags_project_tasks.MAX_TASKS", 0):
            self.assertEqual(ProjectTasks(self.root, safe_name).sources[0]["status"], "unresolved")
