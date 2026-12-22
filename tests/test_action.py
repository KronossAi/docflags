"""Exercise the actual composite Action shell entry point."""
import os
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("bash") and shutil.which("python"),
                     "composite Action requires Bash and Python")
class ActionTests(unittest.TestCase):
    def run_action(self, *, files="fixtures/valid.md", preset="", catalog="", require="true", exclude=""):
        env = dict(os.environ, DOCFLAGS_ACTION=str(ROOT), DOCFLAGS_FILES=files,
                   DOCFLAGS_PRESET=preset, DOCFLAGS_CATALOG=catalog,
                   DOCFLAGS_REQUIRE_MATCH=require, DOCFLAGS_EXCLUDE=exclude)
        return subprocess.run(["bash", str(ROOT / "action.sh")], cwd=ROOT, env=env,
                              capture_output=True, text=True, timeout=15)

    def test_existing_catalog(self):
        result = self.run_action(catalog="fixtures/catalog.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 finding(s)", result.stdout)

    def test_multiple_presets(self):
        result = self.run_action(preset="gh-2.46.0\nkubectl-1.35")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 finding(s)", result.stdout)

    def test_no_match_required_by_default_and_optional(self):
        result = self.run_action(preset="kubectl-1.35")
        self.assertEqual(result.returncode, 2, result.stdout)
        result = self.run_action(preset="kubectl-1.35", require="false")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 example(s) checked", result.stdout)

    def test_recursive_action_excludes_discovered_files(self):
        result = self.run_action(preset="gh-2.46.0", files="fixtures", exclude="known-bugs.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 finding(s)", result.stdout)

    def test_ambiguous_selection_and_invalid_boolean(self):
        result = self.run_action(preset="gh-2.46.0", catalog="fixtures/catalog.json")
        self.assertEqual(result.returncode, 2)
        result = self.run_action(preset="gh-2.46.0", require="maybe")
        self.assertEqual(result.returncode, 2)
