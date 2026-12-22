import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "docflags.py"
BAD = "gh ruleset view --no-parents"


class AuditCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args):
        return subprocess.run([sys.executable, str(CLI), "audit", "--preset", "gh-2.46.0",
                               *args], cwd=self.root, capture_output=True, text=True, timeout=10)

    def write(self, name, text):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def test_inventory_and_gate(self):
        self.write("docs/b.md", f"~~~bash\n# skip\n{BAD}\necho safe\necho $UNSUPPORTED\n~~~")
        self.write("docs/a.mdx", "~~~console\n$ gh pr list --state open\noutput ignored\n~~~")
        self.write("docs/generated/skip.md", f"~~~bash\n{BAD}\n~~~")
        args = ("--exclude", "generated", "--format", "json", "docs")
        p = self.cli(*args)
        self.assertEqual(p.returncode, 1, p.stderr)
        d = json.loads(p.stdout)
        self.assertEqual(d["summary"], {
            "files": 2, "read": 4, "checked": 2, "uncatalogued": 1, "ignored": 1,
            "coverage_percent": 50.0, "findings": 1, "new_findings": 1, "baseline_findings": 0,
        })
        self.assertEqual([x["file"] for x in d["files"]], ["docs/a.mdx", "docs/b.md"])
        self.assertEqual(d["findings"][0]["line"], 3)
        self.assertIn({"prefix": "echo", "checked": 0, "uncatalogued": 1}, d["prefixes"])
        g = self.cli("--min-coverage", "50.001", *args)
        self.assertEqual(g.returncode, 2)
        self.assertTrue(json.loads(g.stdout)["checks"]["failures"])

    def test_sarif_and_markdown(self):
        self.write("space # cli.md", f"~~~bash\n{BAD}\n~~~")
        s = self.cli("--format", "sarif")
        self.assertEqual(s.returncode, 1)
        obj = json.loads(s.stdout)
        self.assertEqual(obj["version"], "2.1.0")
        result = obj["runs"][0]["results"][0]
        self.assertEqual(result["ruleId"], obj["runs"][0]["tool"]["driver"]["rules"][0]["id"])
        self.assertEqual(result["locations"][0]["physicalLocation"], {
            "artifactLocation": {"uri": "space%20%23%20cli.md"},
            "region": {"startLine": 2},
        })
        plain = self.cli()
        self.assertIn("# DocFlags audit", plain.stdout)
        self.assertIn("## New findings", plain.stdout)

    def test_baseline_tracks_counts_and_moved_duplicates(self):
        self.write("a.md", f"~~~bash\n{BAD}\n~~~")
        initial = self.cli("--format", "json")
        self.write("baseline.json", initial.stdout)
        self.write("a.md", f"Moved!\n\n~~~bash\n{BAD}\n{BAD}\n~~~")
        args = ("--baseline", "baseline.json")
        p = self.cli(*args, "--format", "json")
        self.assertEqual(p.returncode, 1, p.stderr)
        d = json.loads(p.stdout)
        self.assertEqual([x["baseline_state"] for x in d["findings"]], ["existing", "new"])
        self.assertEqual(d["summary"]["findings"], 2)
        self.assertEqual(d["summary"]["new_findings"], 1)
        s = self.cli(*args, "--format", "sarif")
        self.assertEqual(len(json.loads(s.stdout)["runs"][0]["results"]), 1)
        self.write("a.md", f"Moved\n~~~bash\n{BAD}\n~~~")
        self.assertEqual(self.cli(*args).returncode, 0)
        self.write("a.md", f"~~~bash\n{BAD} --web\n~~~")
        self.assertEqual(self.cli(*args).returncode, 1)

    def test_baseline_requires_same_catalog_scope_and_shell_mode(self):
        self.write("a.md", f"~~~bash\n{BAD}\n~~~")
        initial = self.cli("--format", "json")
        d = json.loads(initial.stdout)
        self.assertRegex(d["catalog_scope"]["digest"], r"^sha256:[0-9a-f]{64}$")
        self.assertIn("gh ruleset view", d["catalog_scope"]["prefixes"])
        self.write("baseline.json", initial.stdout)
        mode = self.cli("--baseline", "baseline.json", "--shell-mode", "structured")
        self.assertEqual(mode.returncode, 2)
        self.assertIn("baseline shell mode differs", mode.stderr)
        self.write("catalog.json", json.dumps({"gh ruleset view": "options.txt"}))
        self.write("options.txt", "FLAGS\n  --parents    Accept parents\n")
        args = [sys.executable, str(CLI), "audit", "--catalog", "catalog.json",
                "--format", "json"]
        first = subprocess.run(args, cwd=self.root, capture_output=True, text=True, timeout=10)
        self.assertEqual(first.returncode, 1, first.stderr)
        self.write("custom-baseline.json", first.stdout)
        self.write("options.txt", "FLAGS\n  --parents    Different help prose\n")
        args += ["--baseline", "custom-baseline.json"]
        unchanged = subprocess.run(args, cwd=self.root, capture_output=True, text=True, timeout=10)
        self.assertEqual(unchanged.returncode, 0, unchanged.stderr)
        self.write("options.txt", "FLAGS\n  --parents string  Now takes a value\n")
        changed = subprocess.run(args, cwd=self.root, capture_output=True, text=True, timeout=10)
        self.assertEqual(changed.returncode, 2)
        self.assertIn("baseline catalog differs", changed.stderr)
        self.assertEqual(changed.stdout, "")

    def test_unmeasurable_and_input_errors(self):
        self.write("a.md", "Prose")
        p = self.cli("--min-coverage", "0", "--require-match", "--format", "json")
        self.assertEqual(p.returncode, 2)
        self.assertIsNone(json.loads(p.stdout)["summary"]["coverage_percent"])
        p = self.cli("--baseline", "a.md", "--format", "json")
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stdout, "")

    def test_structured_mode_reports_commands_not_lines(self):
        self.write("a.md", f"~~~bash\n{BAD} && gh pr list --state open\n~~~")
        p = self.cli("--shell-mode", "structured", "--format", "json")
        self.assertEqual(p.returncode, 1, p.stderr)
        d = json.loads(p.stdout)
        self.assertEqual(d["summary"]["checked"], 2)
        self.assertEqual(d["findings"][0]["line"], 2)
