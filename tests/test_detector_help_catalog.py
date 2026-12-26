"""Independent, hash-pinned help imports do not assert parser completeness."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags_catalog import detector_help_catalog
from docflags_discovery import discover, discover_projects, detection_exit

ROOT = Path(__file__).resolve().parents[1]


class DetectorHelpCatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        # Native authored parser, not a fixture copied from the scan corpus.
        parser = argparse.ArgumentParser(prog="custom-tool run", allow_abbrev=True)
        parser.add_argument("--target", "-t")
        parser.add_argument("--verbose", "-v", action="store_true")
        parser.add_argument("--hidden", help=argparse.SUPPRESS)
        self.parser = parser
        self.help = self.root / "help.txt"
        self.help.write_text(parser.format_help(), encoding="utf-8")
        self.doc = {"schema": "docflags-help-catalog/v1", "commands": {
            "custom-tool run": [{"path": "help.txt", "version": "2.3.4",
                "source": "https://example.invalid/?access_token=PRIVATE_SOURCE",
                "format": "argparse", "sha256": hashlib.sha256(self.help.read_bytes()).hexdigest()}]}}
        self.manifest = self.root / "manifest.json"
        self.write_manifest()

    def write_manifest(self):
        self.manifest.write_text(json.dumps(self.doc), encoding="utf-8")

    def readme(self, *lines, folder=None):
        target = (folder or self.root) / "README.md"
        target.write_text("```sh\n" + "\n".join(lines) + "\n```\n", encoding="utf-8")

    def load(self):
        return detector_help_catalog(self.root, self.manifest)

    def test_native_help_positive_and_unknown_not_invalid(self):
        self.assertTrue(self.parser.parse_args(["--verb", "--hidden", "PRIVATE"]).verbose)
        self.readme("custom-tool run --target PRIVATE --verbose",
                    "custom-tool run --hidden PRIVATE",
                    "custom-tool run --verb",
                    "custom-tool run --invented PRIVATE",
                    "custom-tool run --target \"$PRIVATE_ENV\"",
                    "custom-tool invented --target PRIVATE",
                    "custom-tool run -- --verbose",
                    "custom-tool run position --verbose")
        report = discover(self.root, interpret=True, help_catalog=self.load())
        details = report["interpretation"]
        self.assertEqual(report["status_counts"]["supplied-help-prefix"], 7)
        self.assertEqual(details["findings"], [])
        self.assertEqual(detection_exit(report), 2)
        obs = details["supplied_help_observations"]
        self.assertEqual([(x["flag"], x["status"]) for x in obs], [
            ("--target", "documented-spelling"), ("--verbose", "documented-spelling"),
            ("--hidden", "spelling-not-observed"), ("--verb", "spelling-not-observed"),
            ("--invented", "spelling-not-observed")])
        definition = details["definitions"][0]
        self.assertEqual(definition["command"], "custom-tool run")
        self.assertEqual(definition["provenance"]["declared_version"], "2.3.4")
        self.assertFalse(definition["provenance"]["version_verified"])
        self.assertFalse(definition["subcommands_complete"])
        self.assertNotIn("PRIVATE", json.dumps(report))
        self.assertEqual(details["summary"]["arguments-opaque"], 1)

    def test_native_import_cli_and_mixed_verified_builtin(self):
        # The existing import command generates the actual manifest format.
        target = self.root / "imported.json"
        base = [sys.executable, str(ROOT / "docflags.py")]
        run = subprocess.run(base + ["import-catalog", "--output", str(target),
            "--entry", "custom-tool run", str(self.help), "2.3.4", "authored help", "argparse"],
            capture_output=True, text=True, timeout=15)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.readme("custom-tool run --verbose", "curl --locatioon example.invalid")
        run = subprocess.run(base + ["detect-commands", "--root", str(self.root),
            "--help-catalog", "imported.json", "--preset", "curl-8.14.1", "--format", "json"],
            capture_output=True, text=True, timeout=15)
        self.assertEqual(run.returncode, 1, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result["interpretation"]["supplied_help_observations"][0]["flag"], "--verbose")
        self.assertEqual(result["interpretation"]["findings"][0]["flag"], "--locatioon")
        self.assertEqual(result["supplied_help_catalog"]["commands"], 1)

    def test_conflict_and_local_source_precedence(self):
        self.doc["commands"]["curl"] = self.doc["commands"].pop("custom-tool run")
        self.write_manifest()
        with self.assertRaises(ValueError):
            discover(self.root, presets=["curl-8.14.1"], interpret=True, help_catalog=self.load())
        self.doc["commands"]["custom-tool run"] = self.doc["commands"].pop("curl")
        self.write_manifest()
        (self.root / "setup.cfg").write_text("[options.entry_points]\nconsole_scripts =\n  custom-tool = cli:main\n")
        (self.root / "cli.py").write_text("import argparse\ndef main():\n    p=argparse.ArgumentParser(allow_abbrev=False)\n    p.add_argument('--local')\n    p.parse_args()\n")
        self.readme("custom-tool --local value", "custom-tool run --target value")
        result = discover(self.root, interpret=True, help_catalog=self.load())
        self.assertNotIn("supplied-help-prefix", result["status_counts"])

    def test_hash_paths_duplicates_and_version_conflicts(self):
        self.help.write_text("changed")
        with self.assertRaises(ValueError): self.load()
        self.help.write_text(self.parser.format_help())
        row = self.doc["commands"]["custom-tool run"][0]
        row["path"] = "../outside.txt"; self.write_manifest()
        with self.assertRaises(ValueError): self.load()
        row["path"] = "link.txt"
        try:
            (self.root / "link.txt").symlink_to(self.help)
        except OSError:
            pass
        else:
            self.write_manifest()
            with self.assertRaises(ValueError): self.load()
        row["path"] = "help.txt"
        self.doc["commands"]["custom-tool other"] = [{**row, "version": "3.0"}]
        self.write_manifest()
        with self.assertRaises(ValueError): self.load()
        self.manifest.write_text('{"schema":"docflags-help-catalog/v1","schema":"other"}')
        with self.assertRaises(ValueError): self.load()

    def test_multi_project_explicit_help(self):
        for name in ("app", "lib"):
            folder = self.root / name
            folder.mkdir()
            (folder / "package.json").write_text("{}")
            self.readme("custom-tool run --verbose", folder=folder)
        report = discover_projects(self.root, help_catalog=self.load())
        self.assertEqual(report["exit_code"], 2)
        self.assertEqual(report["status_counts"]["supplied-help-prefix"], 2)
        self.assertEqual([x["project_root"] for x in report["projects"]], [".", "app", "lib"])
