"""Public presentation stays synchronized with the reviewed catalog inventory."""
import json
from pathlib import Path
import re
import struct
import unittest

from tools.render_pypi_readme import render

ROOT = Path(__file__).resolve().parents[1]


class PresentationTests(unittest.TestCase):
    def test_pypi_copy_has_absolute_links_and_ownership_marker(self):
        actual = (ROOT / "README.pypi.md").read_text(encoding="utf-8")
        self.assertEqual(actual, render(ROOT))
        self.assertIn("mcp-name: io.github.KronossAi/docflags", actual)
        self.assertIn("https://raw.githubusercontent.com/KronossAi/docflags/main/assets/docflags-hero.svg", actual)
        for link in re.findall(r"\]\(([^ )]+)\)", actual):
            self.assertTrue(link.startswith(("https://", "http://", "#", "mailto:")), link)

    def test_candidate_stats_match_machine_inventory(self):
        snapshot = json.loads((ROOT / "fixtures/presets/catalog-maintenance-snapshot.json").read_text())
        rows = snapshot["presets"]
        prefix_count = sum(r["command_prefixes"] for r in rows)
        option_count = sum(r["option_spellings"] for r in rows)
        readme = (ROOT / "README.md").read_text()
        coverage = (ROOT / "docs/catalog-coverage.md").read_text()
        self.assertIn("Version 1.5.0", readme)
        self.assertIn("docflags==1.5.0", readme)
        self.assertNotIn("This development checkout", readme)
        for count in (f"{len(rows):,}", f"{prefix_count:,}", f"{option_count:,}"):
            self.assertIn(count, readme)
            self.assertIn(count, coverage)
        for record in rows:
            self.assertIn(f"`{record['preset']}` | {record['command_prefixes']:,} | {record['option_spellings']:,}", coverage)

    def test_social_image_and_extension_icon(self):
        for file, dimensions in (("assets/docflags-social-preview.png", (1280,640)),
                                 ("integrations/vscode/icon.png", (512,512))):
            data = (ROOT / file).read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II",data[16:24]),dimensions)
        pkg = json.loads((ROOT / "integrations/vscode/package.json").read_text())
        self.assertEqual(pkg["icon"], "icon.png")

    def test_public_page_keeps_verified_engine_config(self):
        page=(ROOT/"docs/index.html").read_text()
        self.assertEqual(len(re.findall(r'id="engine-version"',page)),1)
        self.assertEqual(len(re.findall(r'id="bad"',page)),1)
        self.assertIn("example execution",(ROOT/"README.md").read_text())
        current=json.loads((ROOT/"docs/playground-config.json").read_text())
        self.assertEqual(current["version"],"1.4.0")


if __name__ == "__main__":
    unittest.main()
