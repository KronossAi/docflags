"""Public presentation stays synchronized with the reviewed catalog inventory."""
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path
import re
import struct
import unittest
import zipfile

from tools.release_preflight import check_readme_version, project_version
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
        for count in (f"{len(rows):,}", f"{prefix_count:,}", f"{option_count:,}"):
            self.assertIn(count, readme)
            self.assertIn(count, coverage)
        for record in rows:
            self.assertIn(f"`{record['preset']}` | {record['command_prefixes']:,} | {record['option_spellings']:,}", coverage)

    def test_candidate_presentation_matches_project_release_mode(self):
        version = project_version(ROOT / "pyproject.toml")
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        development = bool(re.search(r"^## Unreleased[ \t]*$", changelog, re.M))
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        check_readme_version(readme, version, development=development)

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
        site = ROOT / "docs"
        reviewed = json.loads((site / "playground-deployment.json").read_text(encoding="utf-8"))
        version, digest = reviewed["version"], reviewed["sha256"]
        self.assertRegex(version, r"\A[0-9]+\.[0-9]+\.[0-9]+\Z")
        self.assertRegex(digest, r"\A[0-9a-f]{64}\Z")
        wheel_path = f"./assets/docflags-{version}-py3-none-any.whl"
        current = json.loads((site / "playground-config.json").read_text(encoding="utf-8"))
        self.assertEqual(current, {"schema": 1, "version": version, "wheel": wheel_path, "sha256": digest},
                         "the generated config must match the reviewed Pages deployment")
        wheel = site / wheel_path
        if not wheel.is_file():
            # Release sdists carry both manifests and deliberately exclude site wheels.
            package_metadata = ROOT / "PKG-INFO"
            self.assertTrue(package_metadata.is_file(), f"missing tracked Pages wheel: {wheel_path}")
            info = BytesParser().parsebytes(package_metadata.read_bytes())
            self.assertEqual(info["Name"], "docflags")
            self.assertEqual(info["Version"], project_version(ROOT / "pyproject.toml"))
            return
        self.assertEqual(hashlib.sha256(wheel.read_bytes()).hexdigest(), digest)
        with zipfile.ZipFile(wheel) as archive:
            metadata = f"docflags-{version}.dist-info/METADATA"
            info = BytesParser().parsebytes(archive.read(metadata))
            self.assertEqual(info["Name"], "docflags")
            self.assertEqual(info["Version"], version)


if __name__ == "__main__":
    unittest.main()
