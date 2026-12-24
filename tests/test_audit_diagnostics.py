"""Reconcile diagnostics without changing findings, gates, or public records."""
from collections import Counter
import json
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest

from docflags import command_records, source_lint
from docflags_presets import load_preset
from docflags_onboarding import merge_presets
from docflags_report import audit_files, catalog_scope, github, markdown, sarif


class CoverageDiagnostics(unittest.TestCase):
    def audit(self, docs, specs, mode="structured", **kwargs):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            paths = []
            for name, text in docs.items():
                path = root / name
                path.write_text(text, encoding="utf-8")
                paths.append(path)
            report = audit_files(paths, root, specs, source_lint, command_records,
                                 Counter(), mode, catalog_scope(specs, mode), **kwargs)
        report["checks"] = {"failures": []}
        counts = report["summary"]
        diag = report["coverage_diagnostics"]
        self.assertEqual(sum(diag["record_reasons"].values()), counts["ignored"] + counts["uncatalogued"])
        self.assertEqual(sum(diag["check_outcomes"].values()), counts["checked"])
        for field in ("record_reasons", "check_outcomes", "scope_events"):
            observed = Counter()
            for row in report["files"]:
                observed.update(row["coverage_diagnostics"][field])
            self.assertEqual(dict(observed), diag[field])
        return report

    def test_exact_record_reasons_and_statuses(self):
        specs = merge_presets(["gh-2.46.0", "docker-27.5.1"], load_preset)
        text = """~~~bash
# comment
SECRET=private_value
gh pr list --state open
gh pr list "$UNKNOWN" --invalid
gh pr list --state
gh pr list -Z --invalid
gh pr list --invalid --also-invalid
gh pr list -- --payload
docker run --rm image-name --container-argument
sudo -u nobody gh pr list
echo 'literal $value'
gh noncatalogued-command
gh pr list > /dev/null
gh pr list --state *
if gh pr list; then echo OK; fi
~~~
~~~python
gh pr list --not-a-shell-example
~~~
~~~console
$ gh pr list --state open
arbitrary output
~~~
"""
        report = self.audit({"a.md": text}, specs)
        diag = report["coverage_diagnostics"]
        self.assertEqual(diag["record_reasons"], {
            "noncommand-assignment": 1, "unresolved-expansion": 1,
            "unsupported-wrapper-or-control-flow": 1, "uncatalogued-executable": 1,
            "unmatched-command-prefix": 1, "unsupported-shell-operator": 1,
            "unsupported-glob-or-tilde-marker": 1, "unsupported-shell-control-flow": 1,
        })
        self.assertEqual(diag["check_outcomes"], {
            "scanned-to-parser-end": 2, "missing-terminal-value": 1,
            "unresolved-short-option": 1, "unknown-option": 1,
            "explicit-end-of-options": 1, "positional-payload-boundary": 1,
        })
        self.assertEqual(diag["scope_events"], {"unsupported-fence-lines": 1, "console-output-lines": 1})
        self.assertEqual(diag["sample_locations"]["unresolved-expansion"], [{"file":"a.md","line":5}])
        self.assertNotIn("private_value", json.dumps(diag))
        lint_findings, matched = source_lint(text, specs, shell_mode="structured")
        self.assertEqual(matched, report["summary"]["checked"])
        self.assertEqual([x["flag"] for x in lint_findings], [x["flag"] for x in report["findings"]])
        old = list(command_records(text, specs, shell_mode="structured"))
        new = list(command_records(text, specs, shell_mode="structured", with_diagnostics=True))
        self.assertEqual(old, [r[:3] for r in new])
        self.assertIn("## Coverage diagnostics", markdown(report))
        self.assertEqual(sarif(report)["runs"][0]["properties"]["docflagsCoverageDiagnostics"], diag)

    def test_opaque_args_and_abbreviation_are_not_clean(self):
        specs = merge_presets(["git-2.56.1", "gh-2.46.0"], load_preset)
        text = '''~~~bash
git status --porc --unverified
gh pr list "$POSSIBLE_FLAG" --unverified
gh pr list --state "$VALUE"
~~~
'''
        report = self.audit({"a.md": text}, specs, quoted_variables=True)
        self.assertEqual(report["coverage_diagnostics"]["check_outcomes"], {
            "abbreviated-option": 1, "opaque-argument": 1, "scanned-to-parser-end": 1,
        })
        self.assertEqual(report["summary"]["findings"], 0)

    def test_data_and_abandoned_continuations(self):
        specs = load_preset("gh-2.46.0")
        text = "~~~bash\ncat <<'END'\ngh pr list --fake\nEND\ngh pr list --state open\n~~~\n"
        text += "~~~bash\necho 'unclosed\ngh pr list --fake\n~~~\n"
        text += "~~~bash\ngh pr list "+chr(92)+"\n~~~\n"
        text += "~~~powershell\n$x = @'\ngh pr list --fake\n'@\ngh pr list --state open\n~~~\n"
        d = self.audit({"a.md": text}, specs)["coverage_diagnostics"]
        self.assertEqual(d["scope_events"], {
            "multiline-data-lines": 5, "suppressed-shell-lines": 1, "abandoned-continuations": 1,
        })
        self.assertEqual(d["check_outcomes"], {"scanned-to-parser-end":2})
        self.assertEqual(d["record_reasons"], {"malformed-quoting-or-limit":1,"unsupported-shell-operator":1})

    def test_other_formats_and_bounded_locations(self):
        specs = load_preset("gh-2.46.0")
        docs = {"a.rst": ".. code-block:: bash\n\n    gh pr list $UNKNOWN\n"*5,
                "b.adoc": "[source,powershell]\n----\ngh pr list $UNKNOWN\n----\n"}
        d = self.audit(docs, specs)["coverage_diagnostics"]
        self.assertEqual(d["record_reasons"], {"unresolved-expansion":5, "unsupported-powershell-syntax":1})
        self.assertEqual([x["line"] for x in d["sample_locations"]["unresolved-expansion"]], [3,6,9])

    def test_conservative_and_usage_are_distinct(self):
        specs = load_preset("gh-2.46.0")
        text = "~~~bash\ngh pr list --state '$literal'\ngh pr list [--state STATE]\n~~~\n~~~powershell\ngh pr list --state open\n~~~"
        d = self.audit({"a.md":text}, specs, mode="conservative")["coverage_diagnostics"]
        self.assertEqual(d["record_reasons"], {"conservative-expansion-marker":1})
        d = self.audit({"a.md":text}, specs, mode="usage")["coverage_diagnostics"]
        self.assertEqual(d["record_reasons"], {"not-supported-usage-template":1})
        self.assertEqual(d["check_outcomes"], {"scanned-to-parser-end":1})
        self.assertEqual(d["scope_events"], {"usage-excluded-records":1})

    def test_limit_counts_and_github_summary(self):
        specs = load_preset("gh-2.46.0")
        text = "~~~bash\ngh pr list " + "x" * 16384 + "\ngh pr list --ignored\n~~~"
        report = self.audit({"a.md":text}, specs)
        diag = report["coverage_diagnostics"]
        self.assertEqual(report["summary"]["ignored"],1)
        self.assertEqual(diag["scope_events"], {"logical-limit-events":1,"suppressed-shell-lines":1})
        self.assertEqual(diag["record_reasons"], {"empty-or-unparsed-record":1})
        output = StringIO()
        with redirect_stdout(output):
            github(report)
        self.assertIn("0 uncatalogued; 1 ignored",output.getvalue())
        self.assertIn("logical-limit-events=1",output.getvalue())
        self.assertNotIn("--ignored",output.getvalue())

    def test_in_memory_mcp_and_repository_audit_agree(self):
        from dataclasses import asdict
        from docflags_mcp import lint_document_with_presets
        spec = load_preset("gh-2.46.0")
        text = "~~~bash\ngh pr list --state open\ngh pr list $UNKNOWN\ncat secret-value\n~~~"
        disk = self.audit({"a.md":text}, spec)
        memory = lint_document_with_presets(text,"markdown",["gh-2.46.0"],shell_mode="structured")
        for key in ("read","checked","uncatalogued","ignored","coverage_percent"):
            self.assertEqual(asdict(memory.coverage)[key],disk["summary"][key])
        d = asdict(memory.coverage_diagnostics)
        for key in ("record_reasons","check_outcomes","scope_events"):
            self.assertEqual(d[key],disk["coverage_diagnostics"][key])
        self.assertEqual(d["sample_lines"], {
            reason:[x["line"] for x in locations] for reason,locations in
            disk["coverage_diagnostics"]["sample_locations"].items()})

    def test_single_file_cli_coverage_preserves_legacy_json_and_exit_codes(self):
        import subprocess
        import sys
        engine = Path(__file__).resolve().parents[1] / "docflags.py"
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "doc.md"
            command = [sys.executable, str(engine), "--preset", "gh-2.108.0",
                       "--format", "json", "--shell-mode", "structured"]
            for flag, exit_code in (("--state open", 0), ("--reviewers", 1)):
                path.write_text(f"```bash\ngh pr list {flag}\ngh pr list $UNKNOWN\ncat secret-value\n```\n")
                legacy = subprocess.run([*command, str(path)], capture_output=True, text=True)
                detailed = subprocess.run([*command, "--coverage-diagnostics", str(path)], capture_output=True, text=True)
                self.assertEqual((legacy.returncode, detailed.returncode), (exit_code, exit_code))
                first, second = json.loads(legacy.stdout), json.loads(detailed.stdout)
                coverage = second.pop("coverage")
                diagnostics = second.pop("coverage_diagnostics")
                self.assertEqual(first, second)
                self.assertEqual((coverage["read"], coverage["checked"], coverage["ignored"], coverage["uncatalogued"]), (3,1,1,1))
                self.assertEqual(diagnostics["sample_lines"]["unresolved-expansion"], [3])
                self.assertNotIn("secret-value", json.dumps(diagnostics))
            empty = subprocess.run([*command, "--coverage-diagnostics", str(path), str(path)], capture_output=True, text=True)
            self.assertEqual(empty.returncode, 2)
            self.assertIn("one explicit file", empty.stderr)

    def test_atomic_rejection_does_not_count_prior_segments(self):
        specs = load_preset("gh-2.46.0")
        text = "~~~bash\nX=literal; if gh pr list; then echo OK; fi\n~~~"
        d = self.audit({"a.md":text}, specs)["coverage_diagnostics"]
        self.assertEqual(d["record_reasons"], {"unsupported-shell-control-flow":1})
        self.assertEqual(d["check_outcomes"], {})


if __name__ == "__main__":
    unittest.main()
