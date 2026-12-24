"""Version-bound native pnpm help, source overrides, and payload boundaries."""
import hashlib
import json
from pathlib import Path
import unittest

from docflags import source_lint
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from docflags_report import inspect_document


def fenced(*lines):
    return "```bash\n"+"\n".join(lines)+"\n```\n"


class PNPM12Tests(unittest.TestCase):
    def setUp(self):
        self.specs = load_preset("pnpm-12.30.1")

    def test_exact_inventory_and_rejection_per_prefix(self):
        evidence = json.loads((Path(__file__).parents[1]/"fixtures/presets/pnpm12-provenance.json").read_text())
        self.assertEqual(len(self.specs), 105)
        for key, flags in self.specs.items():
            row = evidence["commands"][" ".join(key)]
            digest = hashlib.sha256(json.dumps(sorted(flags.items()),separators=(",",":")).encode()).hexdigest()
            self.assertEqual((len(flags),digest),(row["option_spellings"],row["option_inventory_sha256"]))
        sample=fenced(*(" ".join(key)+" --not-a-docflags-option-xyz" for key in self.specs))
        rows,n=source_lint(sample,self.specs,shell_mode="structured")
        self.assertEqual((len(rows),n),(105,105))
        self.assertTrue(all(x["flag"]=="--not-a-docflags-option-xyz" for x in rows))

    def test_benchmark_flags_version_isolation_and_exact_spellings(self):
        sample = fenced("pnpm add express --save-types",
                        "pnpm install --minimum-release-age 1440 --minimum-release-age-exclude react",
                        "pnpm update --interactive --long",
                        "pnpm add --save-type",
                        "pnpm add --no-no-save-types",
                        "pnpm install --no-minimum-release-age")
        rows,n=source_lint(sample,self.specs,shell_mode="structured")
        self.assertEqual(n,6)
        self.assertEqual([x["flag"] for x in rows],["--save-type","--no-no-save-types","--no-minimum-release-age"])
        self.assertEqual(rows[0]["suggestion"],"--save-types")
        old=load_preset("pnpm-11.25.0")
        rows,n=source_lint(fenced(*sample.splitlines()[1:4]),old,shell_mode="structured")
        self.assertEqual([x["flag"] for x in rows],["--save-types","--minimum-release-age","--long"])
        with self.assertRaisesRegex(ValueError,"overlap"):
            merge_presets(["pnpm-11.25.0","pnpm-12.30.1"],load_preset)

    def test_routing_aliases_install_dispatch_and_opaque_arguments(self):
        sample=fenced("pnpm --minimum-release-age 1440 install --not-a-docflags-option-xyz",
                      "pnpm --filter app add demo --save-type",
                      "pnpm i demo --save-types",
                      "pnpm add -p demo",
                      "pnpm config --global get --not-a-docflags-option-xyz",
                      "pnpm c --global get --not-a-docflags-option-xyz",
                      "pnpm run build --not-pnpm",
                      "pnpm run-script build --not-pnpm",
                      "pnpm exec eslint --not-pnpm",
                      "pnpm dlx tsc --not-pnpm",
                      "pnpm create vite --not-pnpm",
                      "pnpm install-test build --not-pnpm",
                      "pnpm it build --not-pnpm",
                      "pnpm install --config.some.value=1 --not-checked",
                      "pnpm --unknown-before-command add --not-checked")
        report=inspect_document(sample,self.specs,shell_mode="structured")
        self.assertEqual(report["summary"]["checked"],14)
        self.assertEqual([(x["line"],x["flag"]) for x in report["findings"]],
                         [(2,"--not-a-docflags-option-xyz"),(3,"--save-type"),
                          (6,"--not-a-docflags-option-xyz"),(7,"--not-a-docflags-option-xyz")])
        self.assertEqual(report["coverage_diagnostics"]["check_outcomes"]["opaque-argument"],1)
        self.assertEqual(report["coverage_diagnostics"]["check_outcomes"]["positional-payload-boundary"],7)

    def test_hidden_silent_shorthands_and_replayed_evidence(self):
        text = fenced("pnpm run --silent watch", "pnpm --silent run build", "pnpm -s install",
                      "pnpm -s run build", "pnpm run build --silent --not-a-pnpm-option")
        rows,n=source_lint(text,self.specs,shell_mode="structured")
        self.assertEqual((rows,n),([],5))
        self.assertEqual(self.specs[("pnpm","run")]["-s"],("--sequential",False))
        self.assertEqual(self.specs[("pnpm","install")]["-s"],("-s",False))
        proof=json.loads((Path(__file__).parents[1]/"fixtures/presets/pnpm12-docs-smoke.json").read_text())
        self.assertEqual(len(proof["sources"]),6)
        self.assertEqual(proof["totals"]["pnpm-11.25.0"]["findings"],3)
        self.assertEqual(proof["totals"]["pnpm-12.30.1"]["findings"],0)

    def test_usage_templates_and_unverified_scopes(self):
        rows,n=source_lint(fenced("pnpm add [--save-type] [PKG]","pnpm add [--save-types] [PKG]"),
                           self.specs,shell_mode="usage")
        self.assertEqual((n,[x["flag"] for x in rows]),(2,["--save-type"]))
        rows,n=source_lint(fenced("pnpm with 11.25.0 install --unknown",
                                  "pnpm recursive run build --unknown",
                                  "pnpm runtime set node --unknown",
                                  "pnpm test --unknown"),self.specs,shell_mode="structured")
        self.assertEqual((rows,n),([],0))


if __name__=="__main__":
    unittest.main()
