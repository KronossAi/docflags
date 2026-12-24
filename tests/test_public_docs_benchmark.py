"""Offline checks for pinned-corpus evidence and mutation selection."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from tools.evaluate_public_docs import manifest_paths, mutation_controls
from docflags_presets import load_preset


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "fixtures" / "benchmark"


class PublicDocsBenchmark(unittest.TestCase):
    def test_pinned_corpus_evidence_reconciles(self):
        manifest_path = FIXTURES / "public-docs-manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        result = json.loads((FIXTURES / "public-docs-results.json").read_bytes())
        self.assertEqual(hashlib.sha256(manifest_path.read_bytes()).hexdigest(), result["manifest_sha256"])
        self.assertEqual(result["source_count"], len(manifest["sources"]))
        self.assertEqual(result["repository_count"], len({r["repo"] for r in manifest["sources"]}))
        self.assertEqual(result["excluded_count"], len(manifest["excluded"]))
        listed = {r["repo"] + "/" + r["path"] for r in manifest["sources"]}
        self.assertEqual(listed, {r["file"] for r in result["structured_file_comparison"]})
        for engine in ("stable", "candidate"):
            totals = result[engine]["modes"]["structured"]["summary"]
            for key in ("read", "checked", "uncatalogued", "ignored", "findings"):
                self.assertEqual(totals[key], sum(r[engine][key] for r in result["structured_file_comparison"]))
            for mode in result[engine]["modes"].values():
                s = mode["summary"]
                self.assertEqual(s["read"], s["checked"] + s["uncatalogued"] + s["ignored"])
        mutations = result["mutation_controls"]
        self.assertEqual(mutations["tested"], len(mutations["controls"]))
        self.assertEqual(mutations["detected_exactly"], sum(r["detected_exactly"] for r in mutations["controls"]))
        self.assertEqual(mutations["tested"], mutations["detected_exactly"])
        self.assertEqual(len(result["finding_review"]), result["candidate"]["modes"]["structured"]["summary"]["findings"])

    def test_manifest_validation_and_real_text_mutation(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            file = root / "example/repo/README.md"
            file.parent.mkdir(parents=True)
            data = b"```bash\ngh pr list --state open\n```\n"
            file.write_bytes(data)
            row = {"repo": "example/repo", "path": "README.md", "revision": "a" * 40,
                   "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
            manifest = {"sources": [row]}
            self.assertEqual(manifest_paths(manifest, root), [file])
            result = mutation_controls([file], root, load_preset("gh-2.108.0"), {"example/repo/README.md"})
            self.assertEqual((result["tested"], result["detected_exactly"]), (1, 1))
            self.assertEqual(result["controls"][0]["line"], 2)
            with self.assertRaises(ValueError):
                manifest_paths({"sources": [{**row, "sha256": "0" * 64}]}, root)
            with self.assertRaises(ValueError):
                manifest_paths({"sources": [{**row, "path": "../../README.md"}]}, root)
            with self.assertRaises(ValueError):
                manifest_paths({"sources": [row, row]}, root)


if __name__ == "__main__":
    unittest.main()
