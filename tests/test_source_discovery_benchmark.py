"""Small offline regression corpus for every source-derived catalog family."""
import sys
import json
import hashlib
from pathlib import Path
import unittest

from tools.evaluate_source_discovery import controls


@unittest.skipUnless(sys.version_info >= (3,11),"Cargo metadata discovery requires Python 3.11+")
class SourceDiscoveryBenchmark(unittest.TestCase):
    def test_controlled_catalogs_detect_all_mutations(self):
        rows=controls()
        self.assertEqual(len(rows),11)
        self.assertEqual(sum(r["valid_examples"] for r in rows),33)
        self.assertEqual(sum(r["valid_checked"] for r in rows),33)
        self.assertEqual(sum(r["false_findings"] for r in rows),0)
        self.assertEqual(sum(r["mutations_tested"] for r in rows),33)
        self.assertEqual(sum(r["mutations_detected"] for r in rows),33)
        self.assertEqual(sum(r["exported_prefixes"] for r in rows),33)
    def test_recorded_benchmark_reconciles(self):
        root=Path(__file__).parent.parent/"fixtures/benchmark"
        d=json.loads((root/"source-discovery-benchmark-results.json").read_text())
        public=d["public_docs"]
        self.assertEqual(public["manifest_sha256"],hashlib.sha256((root/"public-docs-manifest.json").read_bytes()).hexdigest())
        self.assertEqual(public["source_count"],76)
        for label in ("stable","candidate","candidate_pnpm12_sensitivity"):
            scope=public[label]
            self.assertEqual(len(scope["structured_files"]),76)
            for k in ("read","checked","uncatalogued","ignored","findings"):
                self.assertEqual(sum(f[k] for f in scope["structured_files"]),scope["modes"]["structured"]["summary"][k])
            controls=scope["mutation_controls"]
            if controls:
                self.assertEqual(controls["tested"],len(controls["controls"]))
                self.assertEqual(controls["detected_exactly"],sum(x["detected_exactly"] for x in controls["controls"]))
        source=d["source_discovery"]
        self.assertEqual(len(source["real_projects"]),11)
        self.assertEqual(source["summary"]["literal_option_spellings"],sum(x["evidence"].get("option_spellings",0)+x["evidence"].get("supplemental_option_spellings",0) for x in source["real_projects"]))
        self.assertEqual(source["summary"]["real_catalog_prefixes"],0)
        self.assertEqual(source["summary"]["mutations_detected"],33)


if __name__=="__main__":unittest.main()
