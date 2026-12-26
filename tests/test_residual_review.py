"""Regression controls for evidence-backed residual analysis."""
import json
from pathlib import Path
import tempfile
import unittest

from docflags import command_records, source_lint
from docflags_discovery import discover, safe_name
from docflags_local_scripts import describe_local_file
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from docflags_project_tasks import ProjectTasks

ROOT=Path(__file__).resolve().parents[1]


def fenced(*rows):
    return "```bash\n"+"\n".join(rows)+"\n```\n"


class ResidualReviewTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)

    def put(self,name,text):
        p=self.root/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(text)
        return p

    def test_residual_ledger_is_reconciled_without_relabelling_benchmark(self):
        ledger=json.loads((ROOT/"fixtures/benchmark/heldout-residual-review.json").read_text())
        self.assertEqual((ledger["raw_records"],ledger["matched_records"],ledger["unmatched_records"]),(184,129,55))
        from collections import Counter
        self.assertEqual(dict(Counter(x["category"] for x in ledger["records"])),ledger["categories"])
        self.assertEqual(len({(x["repo"],x["path"],x["line"],x["record_at_line"]) for x in ledger["records"]}),55)
        self.assertTrue(all(len(x["line_sha256"])==64 and "line_text" not in x for x in ledger["records"]))
        source=json.loads((ROOT/"fixtures/benchmark/heldout-local-source-augmentation.json").read_text())
        self.assertEqual((source["references"],source["source_definitions_established"],source["complete_argument_contracts"]),(8,8,0))

    def test_literal_prefix_diagnosis_before_opaque_value(self):
        self.put("README.md",fenced(
            'docker buildx build --invented "$OPAQUE_VALUE"',
            'docker buildx build --secret $VALUE --not-checked',
            'docker buildx bake --set foo*.arg.name=value',
            'docker buildx build --secret [type=file,]id=<ID>',
            'docker run --name "${VAR:-default}" image'))
        r=discover(self.root,presets=["docker-27.5.1","buildx-0.39.1"],interpret=True)
        d=r["interpretation"]
        self.assertEqual(d["summary"].get("argument-check-attempted",0),0)
        self.assertEqual(d["summary"]["arguments-opaque"],5)
        self.assertEqual(d["summary"]["prefix-option-check-attempted"],5)
        self.assertEqual(d["summary"]["prefix-option-findings"],1)
        self.assertEqual(d["findings"][0]["flag"],"--invented")
        self.assertEqual(d["findings"][0]["validation_scope"],"literal-prefix-only")
        self.assertNotIn("OPAQUE_VALUE",json.dumps(d))
        self.assertNotIn("not-checked",json.dumps(d))

    def test_prefix_analysis_never_crosses_compound_or_infers_values(self):
        self.put("README.md",fenced('docker buildx build --secret foo | other $VAR',
                                  'env VAR=x docker buildx build --invented $VAR',
                                  'docker run --name $VAR --invented',
                                  'docker run --name="value$VAR"',
                                  'docker run image --payload $VAR'))
        r=discover(self.root,presets=["docker-27.5.1","buildx-0.39.1"],interpret=True)
        self.assertEqual(r["interpretation"]["findings"],[])
        self.assertNotIn("not-checked",json.dumps(r))

    def test_make_unconditional_targets_outside_balanced_conditions(self):
        self.put("Makefile","ifdef FLAG\npossible:\nelse ifneq (x,y)\nother:\nendif\n"
                 "all: install\ninstall: build\n\t@echo done\n")
        self.put("README.md",fenced("make install","make possible"))
        r=discover(self.root,interpret=True)
        self.assertEqual({x["name"] for x in r["commands"] if x["status"]=="project-task-declared"},{"make install"})
        self.assertNotIn("possible",{x["name"] for x in r["project_task_inventory"]})
        for malformed in ("ifdef FLAG\nall:\n","endif\nall:\n",
                          "include other.mk\nall:\n","override .RECIPEPREFIX := >\nall:\n",
                          "$(eval .RECIPEPREFIX := >)\nall:\n"):
            self.put("Makefile",malformed)
            t=ProjectTasks(self.root,safe_name)
            self.assertNotIn("make-target",t.entries)

    def test_complex_local_file_definition_not_full_argument_contract(self):
        p=self.put("scripts/run","#!/usr/bin/env bash\nset -e\ntouch PRIVATE_MARKER\n")
        self.put("README.md",fenced("./scripts/run --PRIVATE_OPTION"))
        r=discover(self.root,interpret=True)
        d=r["interpretation"]
        self.assertEqual(r["status_counts"],{"project-local-file":1})
        self.assertEqual(d["summary"]["local-source-file-declared"],1)
        self.assertEqual(d["summary"]["definition-unresolved"],1)
        self.assertEqual(d["findings"],[])
        definition=d["definitions"][0]
        self.assertEqual(definition["scope_kind"],"local-file-declaration")
        self.assertEqual(definition["argument_contract"],"not-established")
        self.assertIsNone(definition["known_option_spellings"])
        self.assertNotIn("PRIVATE_MARKER",json.dumps(r))
        self.assertNotIn("PRIVATE_OPTION",json.dumps(r))
        self.assertFalse((self.root/"PRIVATE_MARKER").exists())
        self.assertIsNotNone(describe_local_file(self.root,"./scripts/run"))
        with tempfile.TemporaryDirectory() as external:
            outside=Path(external)/"outside"
            outside.write_text("external")
            (self.root/"scripts"/"outside").symlink_to(outside)
            self.assertIsNone(describe_local_file(self.root,"./scripts/outside"))

    def test_detector_only_home_pipeline_in_markdown_blockquote(self):
        doc="> ```sh\n> kustomize build ~/overlay | kubectl apply -f -\n> ```\n"
        self.put("README.md",doc)
        presets=["kustomize-5.4.2","kubectl-1.35"]
        specs=merge_presets(presets,load_preset)
        # Keep the original document-only benchmark extraction unchanged.
        self.assertEqual(source_lint(doc,specs,shell_mode="structured"),([],0))
        r=discover(self.root,presets=presets,interpret=True)
        self.assertEqual(r["status_counts"],{"selected-catalog-prefix":2})
        self.assertEqual(r["interpretation"]["summary"]["argument-check-attempted"],2)
        self.assertEqual(r["interpretation"]["summary"]["parser:opaque-argument"],1)
        self.assertEqual(r["interpretation"]["summary"]["parser:scanned-to-parser-end"],1)
        bad=fenced("kustomize build ~/overlay && kubectl apply -f -")
        rows=list(command_records(bad,specs,shell_mode="structured",with_diagnostics=True,with_prefix_evidence=True))
        self.assertTrue(all(row[2] is None for row in rows))
