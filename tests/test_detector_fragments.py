"""Distinguish incomplete examples from complete records and terminal output."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from docflags_discovery import discover, discover_projects, detection_exit

ROOT = Path(__file__).resolve().parents[1]
VALID = "~~~sh\ncurl --location\n~~~\n"
PRESETS = ["curl-8.14.1"]


class DetectorFragmentTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def write(self, text, name="README.md"):
        (self.root / name).write_text(text, encoding="utf-8")

    def scan(self):
        return discover(self.root, presets=PRESETS, interpret=True)

    def test_fragment_at_each_boundary(self):
        fragment = "curl --invented OMITTED " + chr(92)
        for text in (
            "~~~bash\n" + fragment + "\n~~~\n",
            "~~~sh\n" + fragment,
            "> ~~~console\n> $ " + fragment + "\nOutside\n",
            "- ~~~bash\n  " + fragment + "\nOutside\n",
            "~~~sh\n" + fragment + "\n" + "> " * 33 + "nested\n~~~\n",
            "~~~pwsh\ncurl --invented OMITTED `\n~~~\n",
            "~~~bash\n" + fragment + "\n  --another " + chr(92) + "\n~~~\n",
        ):
            with self.subTest(text=text):
                self.write(VALID + text)
                report = self.scan()
                self.assertEqual(detection_exit(report), 2)
                self.assertEqual(report["summary"]["records"], 2)
                self.assertEqual(report["ignored_reasons"], {"abandoned-continuation": 1})
                self.assertEqual(report["interpretation"]["findings"], [])
                group, = report["resolution_plan"]["groups"]
                self.assertEqual(group["reason"], "incomplete-command")
                self.assertEqual(group["locations"], [{"file": "README.md", "line": 5}])
                self.assertNotIn("OMITTED", json.dumps(report))
                self.assertNotIn("--invented", json.dumps(report))

    def test_synthetic_fences_preserve_source_lines(self):
        self.write(VALID)
        self.write("Title\n\n.. code-block:: sh\n\n    curl " + chr(92) + "\n", "a.rst")
        self.write("[source,bash]\n----\ncurl " + chr(92) + "\n----\n", "b.adoc")
        report = self.scan()
        self.assertEqual(detection_exit(report), 2)
        group, = report["resolution_plan"]["groups"]
        self.assertEqual(group["occurrences"], 2)
        self.assertEqual({(x["file"], x["line"]) for x in group["locations"]},
                         {("a.rst", 5), ("b.adoc", 3)})

    def test_real_findings_win_and_fragments_consume_budget(self):
        fragment = "~~~sh\ncurl " + chr(92) + "\n~~~\n"
        self.write(fragment + "~~~sh\ncurl --invented\n~~~\n")
        report = discover_projects(self.root, presets=PRESETS)
        self.assertEqual(report["exit_code"], 1)
        self.assertEqual(report["resolution_plan_summary"]["unresolved_ignored_records"], 1)
        self.write(fragment * 20)
        with patch("docflags_discovery.MAX_RECORDS", 4):
            report = self.scan()
        self.assertTrue(report["partial"])
        self.assertEqual(report["summary"]["records"], 4)
        self.assertEqual(len(report["resolution_plan"]["groups"][0]["locations"]), 3)

    def test_complete_commands_comments_and_output(self):
        self.write(VALID + "~~~sh\ncurl " + chr(92) + "\n --location\n"
                   "curl --location # comment " + chr(92) + "\n~~~\n"
                   "~~~console\noutput " + chr(92) + "\n~~~\n")
        report = self.scan()
        self.assertEqual(detection_exit(report), 0)
        self.assertEqual(report["summary"]["records"], 3)

    def test_cli_and_inventory_compatibility(self):
        self.write(VALID + "~~~sh\ncurl --invented " + chr(92) + "\n~~~\n")
        self.assertEqual(discover(self.root)["summary"]["records"], 1)
        cli = [sys.executable, str(ROOT / "docflags.py"), "detect-commands",
               "--root", str(self.root), "--preset", PRESETS[0]]
        for fmt in ("text", "json"):
            result = subprocess.run(cli + ["--format", fmt], capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("incomplete-command", result.stdout)
            self.assertNotIn("--invented", result.stdout)

    def test_layout_is_not_an_unresolved_command(self):
        for language in ("sh", "bash", "pwsh", "fish", "cmd"):
            comment = "rem example" if language == "cmd" else "# example"
            with self.subTest(language=language):
                layout = "~~~" + language + "\n \t\n  " + comment + "\n~~~\n"
                self.write(layout + VALID)
                report = self.scan()
                self.assertEqual(detection_exit(report), 0)
                self.assertEqual(report["summary"]["records"], 1)
                self.assertEqual(report["commands"][0]["locations"][0]["line"], 6)
                self.write(layout)
                report = self.scan()
                self.assertEqual(detection_exit(report), 2)
                self.assertEqual(report["resolution_plan"]["input_blockers"][0]["reason"],
                                 "no-eligible-records")

    def test_never_skip_an_unknown_empty_parse_or_continuation_body(self):
        for text in ("$ ", "NAME=value", "$(unknown)", "'#quoted'", "  # bad\0input",
                     " " * 16385):
            with self.subTest(prefix=text[:12]):
                self.write(VALID + "~~~sh\n" + text + "\n~~~\n")
                report = self.scan()
                self.assertEqual(detection_exit(report), 2)
                self.assertGreaterEqual(report["summary"]["records"], 2)
        self.write(VALID + "~~~cmd\n#not-a-cmd-comment\n~~~\n")
        self.assertEqual(detection_exit(self.scan()), 2)
        self.write(VALID + "~~~pwsh\n#Requires -Version 7.0\n~~~\n")
        self.assertEqual(detection_exit(self.scan()), 2)
        for body in ("  # continuation body", "   "):
            self.write("~~~sh\ncurl --output " + chr(92) + "\n" + body + "\n~~~\n")
            report = self.scan()
            self.assertEqual(detection_exit(report), 1)
            self.assertEqual(report["interpretation"]["findings"][0]["kind"], "missing-option-value")

    def test_layout_preserves_context_without_resetting_it(self):
        from test_locked_local_invocation import npm_data
        manifest, lock = npm_data()
        self.write(json.dumps(manifest), "package.json")
        self.write(json.dumps(lock), "package-lock.json")
        invocation = "\n# example\n\n./node_modules/.bin/pnpm update --invented\n~~~\n"
        self.write("~~~sh" + invocation)
        report = self.scan()
        self.assertEqual(report["status_counts"], {"locked-local-invocation-resolved": 1})
        self.assertEqual(report["interpretation"]["findings"][0]["line"], 4)
        self.write("~~~sh\ncd other" + invocation)
        report = self.scan()
        self.assertEqual(report["status_counts"]["document-target-unsupported-context"], 1)
        self.assertEqual(report["interpretation"]["findings"], [])

    def test_differential_layout_in_quoted_examples(self):
        from docflags import command_records
        rows = ["curl --location", "curl --invented", "unknown --any",
                "NAME=value", "curl $DYNAMIC", "curl --output", "curl --location | other"]
        def records(body, detector):
            text = "> ~~~bash\n" + "".join("> " + line + "\n" for line in body) + "> ~~~\n"
            return list(command_records(text, {}, shell_mode="structured", with_diagnostics=True,
                                        with_prefix_evidence=True, detector_mode=detector))
        layout = [part for row in rows for part in ("# example", "", row)]
        expected = records(rows, False)
        actual = records(layout, True)
        self.assertEqual([x[1:] for x in actual], [x[1:] for x in expected])
        # Both sides of a pipeline share the same physical line.
        self.assertEqual([x[0] for x in actual], [4 + 3*(x[0]-2) for x in expected])
        self.assertEqual(len(records(layout, False)), len(expected) + 2*len(rows))
