"""Catalog ownership reports describe observed records, never guessed versions."""
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from docflags import command_records, source_lint
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from docflags_report import audit_files, catalog_scope, inspect_document, markdown, sarif
from docflags_mcp import lint_document_with_presets


class CatalogCoverageTests(unittest.TestCase):
    def setUp(self):
        self.names = ["gh-2.108.0", "helm-3.17.3", "docker-27.5.1", "compose-2.39.4", "git-2.56.1"]
        self.specs = merge_presets(self.names, load_preset)

    @staticmethod
    def rows(report):
        return {r["preset"]: r for r in report["coverage_diagnostics"]["catalogs"]}

    def test_exact_owner_partial_and_zero_matches(self):
        text = """~~~bash
gh pr list --reviewers
gh pr list --state open
docker --context demo compose up -d
docker run --rm image --payload
git status --porc
helm install $UNKNOWN --name sample
cat private-value
~~~
"""
        report = inspect_document(text, self.specs, shell_mode="structured")
        rows = self.rows(report)
        self.assertEqual(rows["gh-2.108.0"]["checked"], 2)
        self.assertEqual(rows["gh-2.108.0"]["matched_prefixes"], 1)
        self.assertEqual(rows["gh-2.108.0"]["findings"], 1)
        self.assertEqual(rows["gh-2.108.0"]["records_with_findings"], 1)
        self.assertEqual(rows["compose-2.39.4"]["checked"], 1)
        self.assertEqual(rows["docker-27.5.1"]["check_outcomes"], {"positional-payload-boundary": 1})
        self.assertEqual(rows["git-2.56.1"]["check_outcomes"], {"abbreviated-option": 1})
        self.assertEqual(rows["helm-3.17.3"]["checked"], 0)
        self.assertEqual(rows["helm-3.17.3"]["matched_prefixes"], 0)
        self.assertEqual(sum(r["checked"] for r in rows.values()), report["summary"]["checked"])
        self.assertEqual(sum(r["findings"] for r in rows.values()), len(report["findings"]))
        self.assertNotIn("private-value", repr(rows))
        self.assertEqual(asdict(lint_document_with_presets(text,"markdown",self.names,shell_mode="structured").coverage_diagnostics)["catalogs"], report["coverage_diagnostics"]["catalogs"])

    def test_usage_multiple_findings_in_one_record_and_mcp_limit(self):
        text = "~~~bash\n" + ("gh pr list [--nonexistent-one] [--nonexistent-two]\n"*60) + "~~~\n"
        result = lint_document_with_presets(text,"markdown",self.names,shell_mode="usage")
        row = next(r for r in result.coverage_diagnostics.catalogs if r.preset=="gh-2.108.0")
        self.assertEqual((row.checked,row.records_with_findings,row.findings), (60,60,120))
        self.assertEqual(len(result.findings),100)
        self.assertTrue(result.truncated)

    def test_repository_distinct_prefix_union_and_empty_selection(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            a,b = root/"a.md",root/"b.md"
            a.write_text("~~~bash\ngh pr list --state open\n~~~")
            b.write_text("~~~bash\ngh pr list --reviewers\nhelm install --name sample ./chart\n~~~")
            args = (root,self.specs,source_lint,command_records,Counter(),"structured",catalog_scope(self.specs,"structured"))
            report = audit_files([a,b],*args)
            report["checks"]={"failures":[]}
            rows = self.rows(report)
            self.assertEqual(rows["gh-2.108.0"]["matched_prefixes"],1)
            self.assertEqual(rows["gh-2.108.0"]["checked"],2)
            self.assertEqual([x["preset"] for x in report["files"][0]["coverage_diagnostics"]["catalogs"]], ["gh-2.108.0"])
            self.assertIn("Selected catalog results",markdown(report))
            self.assertEqual(sarif(report)["runs"][0]["properties"]["docflagsCoverageDiagnostics"]["catalogs"], report["coverage_diagnostics"]["catalogs"])
            self.assertTrue(all(r["checked"]==0 for r in self.rows(audit_files([], *args)).values()))

    def test_custom_catalog_does_not_infer_preset(self):
        specs = {("private-cli",): {"--good": ("--good",False)}}
        result = inspect_document("~~~bash\nprivate-cli --bad\n~~~",specs,shell_mode="structured")
        row = self.rows(result)[None]
        self.assertEqual(row["command_prefixes"],1)
        self.assertEqual(row["findings"],1)
        self.assertNotIn("private-cli",repr(row))


if __name__=="__main__":
    unittest.main()
