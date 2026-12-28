"""Tests through the DocFlags CLI entry point."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags_onboarding import merge_presets


CLI = Path(__file__).resolve().parents[1] / "docflags.py"


class OnboardingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args):
        return subprocess.run([sys.executable, str(CLI), *args], cwd=self.root,
                              capture_output=True, text=True, timeout=10)

    def write(self, name, text):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def test_import_existing_help_and_read_from_distinct_folder(self):
        self.write("help.txt", "FLAGS\n  --parents    Include parents\n")
        self.write("docs/start.md", "~~~bash\ngh ruleset view --no-parents\n~~~")
        a = self.cli("init-catalog", "--output", "docs/options.json",
                     "--entry", "gh ruleset view", "help.txt")
        self.assertEqual(a.returncode, 0, a.stderr)
        self.assertEqual(json.loads((self.root / "docs/options.json").read_text()),
                         {"gh ruleset view": "../help.txt"})
        b = self.cli("--catalog", "docs/options.json", "--format", "json", "docs/start.md")
        self.assertEqual(b.returncode, 1, b.stderr)
        self.assertEqual(json.loads(b.stdout)["findings"][0]["suggestion"], "--parents=false")

    def test_native_paths_round_trip_through_catalog_and_github(self):
        help_file = Path("help files") / "gh.txt"
        catalog = Path("docs") / "config" / "options.json"
        document = Path("docs") / "config" / "use,100%.md"
        self.write(help_file, "FLAGS\n  --parents    Include parents\n")
        self.write(document, "~~~bash\ngh ruleset view --no-parents\n~~~")
        created = self.cli("init-catalog", "--output", str(catalog),
                           "--entry", "gh ruleset view", str(help_file))
        self.assertEqual(created.returncode, 0, created.stderr)
        self.assertEqual(json.loads((self.root / catalog).read_text()),
                         {"gh ruleset view": "../../help files/gh.txt"})
        for spelling in sorted({str(document), document.as_posix()}):
            with self.subTest(path=spelling):
                result = self.cli("--catalog", str(catalog), "--format", "github", spelling)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("::error file=docs/config/use%2C100%25.md,line=2::", result.stdout)
        result = self.cli("--catalog", str(catalog), "--format", "json", str(document))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["findings"][0]["file"], str(document))

    def test_import_refuses_duplicates_bad_help_and_overwrite(self):
        self.write("invalid.txt", "not a help snapshot")
        self.write("help.txt", "FLAGS\n  --all    All items\n")
        p = self.write("existing.json", "do not replace")
        options = ("--entry", "gh ruleset view", "help.txt")
        for argv in [("--output", str(p), *options),
                     (*options, *options), ("--entry", "gh ruleset view", "invalid.txt")]:
            x = self.cli("init-catalog", *argv)
            self.assertEqual(x.returncode, 2, x.stderr)
        self.assertEqual(p.read_text(), "do not replace")
        self.assertFalse((self.root / "cli-help.json").exists())

    def test_recursive_exclusions_symlinks_and_preset_merge(self):
        self.write("docs/top.md", "~~~bash\ngh ruleset view --no-parents\n~~~")
        self.write("docs/sub/another.markdown", "~~~bash\nhelm list --all-namespace\n~~~")
        self.write("docs/node_modules/dependency.md", "~~~bash\nhelm list --typo\n~~~")
        self.write("docs/generated/skip.md", "~~~bash\nhelm list --typo\n~~~")
        self.write("outside.md", "~~~bash\nhelm list --typo\n~~~")
        try:
            (self.root / "docs/link.md").symlink_to(self.root / "outside.md")
        except OSError:
            pass  # Some Windows setups deny creating symlinks.
        x = self.cli("--preset", "gh-2.46.0", "--preset", "helm-3.17.3",
                     "--recursive", "--exclude", "generated", "--format", "json",
                     "docs", "docs/top.md")
        self.assertEqual(x.returncode, 1, x.stderr)
        data = json.loads(x.stdout)
        self.assertEqual(data["matched_examples"], 2)
        self.assertEqual([v["flag"] for v in data["findings"]],
                         ["--no-parents", "--all-namespace"])

    def test_recursive_mdx_checks_fences_but_not_jsx(self):
        self.write("docs/example.mdx", "<Example command={\"gh ruleset view --invalid\"}/>\n\n"
                   "~~~bash\ngh ruleset view --no-parents\n~~~\n")
        x = self.cli("--preset", "gh-2.46.0", "--recursive", "--format", "json", "docs")
        self.assertEqual(x.returncode, 1, x.stderr)
        data = json.loads(x.stdout)
        self.assertEqual(data["matched_examples"], 1)
        self.assertEqual([v["flag"] for v in data["findings"]], ["--no-parents"])

    def test_overlap_rejected_and_empty_recursive_root_errors(self):
        with self.assertRaisesRegex(ValueError, "overlap"):
            merge_presets(["old", "new"], lambda _: {("sample",): {}})
        (self.root / "empty").mkdir()
        x = self.cli("--preset", "gh-2.46.0", "--recursive", "empty")
        self.assertEqual(x.returncode, 2)
        self.assertIn("no Markdown files discovered", x.stderr)


if __name__ == "__main__":
    unittest.main()
