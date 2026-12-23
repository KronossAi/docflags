"""Static opt-in usage declarations, distinct from executable shell examples."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags import parse_help, source_lint

ROOT = Path(__file__).resolve().parents[1]
HELP = """Flags:
      --payload string   Service payload
      --path string      Request path
      --enabled          Enable
      --disabled         Disable
  -q, --quiet            Quiet
  -l, --limit int        Limit records
"""
SPEC = {("example", "cron", "set"): parse_help(HELP),
        ("example", "builds", "status"): parse_help(HELP)}


def fenced(*lines, language="bash"):
    return f"```{language}\n" + "\n".join(lines) + "\n```\n"


class UsageTests(unittest.TestCase):
    def test_valar_like_forms_and_alternatives(self):
        doc = fenced(
            "example builds status [--exit] [buildid]",
            "example cron set [name] [schedule] [--path path] [--data payload] [--enabled|--disabled]",
            "example cron set [--payload=payload] [--enabled | --invalid]",
            "example cron set [--unknown] [-Z | --obsolete] [--payload]")
        findings, matched = source_lint(doc, SPEC, shell_mode="usage", strict_options=True)
        self.assertEqual(matched, 4)
        self.assertEqual([x["flag"] for x in findings],
                         ["--exit", "--data", "--invalid", "--unknown", "-Z", "--obsolete"])
        self.assertEqual(findings[4]["kind"], "unknown-short-option")
        for finding in findings:
            line = doc.splitlines()[finding["flag_line"] - 1]
            self.assertEqual(line[finding["column"] - 1:finding["end_column"] - 1], finding["flag"])

    def test_value_taking_options_are_independent_declarations(self):
        doc = fenced("example cron set [ -l count ] [--unknown]",
                     "example cron set [-l] [--limit] [--absent]")
        findings, matched = source_lint(doc, SPEC, shell_mode="usage", strict_options=True)
        self.assertEqual(matched, 2)
        self.assertEqual([x["flag"] for x in findings], ["--unknown", "--absent"])
        self.assertTrue(all(x.get("kind") != "missing-option-value" for x in findings))

    def test_existing_modes_unchanged(self):
        doc = fenced("example cron set [--bogus] [--enabled|--disabled]",
                     "example cron set --missing")
        for mode in ("conservative", "structured"):
            findings, matched = source_lint(doc, SPEC, shell_mode=mode)
            self.assertEqual([x["flag"] for x in findings], ["--missing"])
            self.assertEqual(matched, 1)
        findings, matched = source_lint(doc, SPEC, shell_mode="usage")
        self.assertEqual([x["flag"] for x in findings], ["--bogus"])
        self.assertEqual(matched, 1)

    def test_ambiguous_or_executable_forms_are_not_treated_as_usage(self):
        doc = fenced(
            "example cron set --literal [--wrong]",
            "example cron set [--wrong] | anything",
            "example cron set [--wrong] [a-z]*",
            "example cron set [--wrong] [x]extra",
            "example cron set [--wrong] [a[b]]",
            "example cron set [--wrong]",
            "example cron set [--wrong] [file|$var]",
            "example cron set [--wrong] [--other=\x22payload\x22]",
            "example cron set [--wrong] [--]",
            "example cron set [--wrong] [--one --two]",
            "example cron set [--wrong] # comment",
            "example cron set [--wrong] [file] > output",
            "example cron set [--wrong] [file] ; other",
            "example cron set unknown [--wrong]",
            "example cron set [file]")
        findings, matched = source_lint(doc, SPEC, shell_mode="usage")
        self.assertEqual(matched, 1)
        self.assertEqual([x["flag"] for x in findings], ["--wrong"])

    def test_fence_scope_and_heredoc(self):
        template = "example cron set [--wrong]"
        doc = (fenced(template, language="text") + fenced("$ " + template, language="console")
               + fenced(template, language="powershell")
               + fenced("cat <<'EOF'", template, "EOF", "example cron set [--enabled]"))
        findings, matched = source_lint(doc, SPEC, shell_mode="usage", prompted_fences=True)
        self.assertEqual((findings, matched), ([], 1))

    def test_nested_location(self):
        doc = "> ```bash\n> example cron set [--wrong]\n> ```\n"
        findings, matched = source_lint(doc, SPEC, shell_mode="usage")
        self.assertEqual(matched, 1)
        self.assertEqual(findings[0]["column"], 21)
        self.assertEqual(findings[0]["flag_line"], 2)

    def test_cli_and_audit_entrypoints(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p / "catalog.json").write_text(json.dumps({"example cron set": "help.txt"}))
            (p / "help.txt").write_text(HELP)
            (p / "doc.md").write_text(fenced("example cron set [--misspelled] [--enabled|--disabled]"))
            for entrypoint in ([], ["audit", "--root", str(p)]):
                cmd = [sys.executable, str(ROOT / "docflags.py"), *entrypoint,
                       "--catalog", str(p / "catalog.json"), "--shell-mode", "usage",
                       "--format", "json", str(p / "doc.md")]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, 1, result.stderr)
                data = json.loads(result.stdout)
                self.assertEqual(len(data["findings"]), 1)
                self.assertEqual(data["findings"][0]["flag"], "--misspelled")

    def test_project_configuration_and_mcp(self):
        from docflags_mcp import lint_markdown
        doc = fenced("example cron set [--misspelled] [--enabled|--disabled]")
        report = lint_markdown(doc, {"example cron set": HELP}, shell_mode="usage")
        self.assertEqual(report.matched_examples, 1)
        self.assertEqual(report.findings[0].flag, "--misspelled")
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p / "catalog.json").write_text(json.dumps({"example cron set": "help.txt"}))
            (p / "help.txt").write_text(HELP)
            (p / "doc.md").write_text(doc)
            (p / ".docflags.json").write_text(json.dumps({
                "schema": "docflags-project/v1",
                "catalog": "catalog.json",
                "paths": ["doc.md"],
                "shell_mode": "usage",
            }))
            result = subprocess.run([sys.executable, str(ROOT / "docflags.py"), "check",
                                     "--config", str(p / ".docflags.json"), "--format", "json"],
                                    cwd=p, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(json.loads(result.stdout)["findings"][0]["flag"], "--misspelled")

    def test_init_config_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p / "doc.md").write_text(fenced("gh pr list [--unknown]"))
            result = subprocess.run([sys.executable, str(ROOT / "docflags.py"),
                                     "init-config", "--preset", "gh-2.108.0",
                                     "--path", "doc.md", "--shell-mode", "usage"],
                                    cwd=p, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            config = json.loads((p / ".docflags.json").read_text())
            self.assertEqual(config["shell_mode"], "usage")
