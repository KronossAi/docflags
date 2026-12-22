"""Regression tests using authentic, versioned help captures."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from docflags import parse_help, source_lint

FIXTURES = Path(__file__).parent.parent / "fixtures" / "help-formats"


class HelpFormatsTests(unittest.TestCase):
    def help(self, file, family="auto"):
        return parse_help((FIXTURES / file).read_text(), help_format=family)

    def test_clap_uv(self):
        flags = self.help("uv-pip-install-0.13.15.txt")
        self.assertEqual(flags["-r"], ("--requirements", True))
        self.assertEqual(flags["--no-deps"], ("--no-deps", False))
        self.assertEqual(flags["-q"], ("--quiet", False))
        self.assertEqual(flags["--python"], ("--python", True))
        self.assertEqual(flags["--offline"], ("--offline", False))

    def test_clap_rg_grouped_sections_and_aliases(self):
        flags = self.help("rg-15.2.0.txt")
        self.assertEqual(flags["-e"], ("--regexp", True))
        self.assertEqual(flags["--pre"], ("--pre", True))
        self.assertEqual(flags["--json"], ("--json", False))
        self.assertEqual(flags["--count-matches"], ("--count-matches", False))

    def test_click_paired_booleans_and_custom_metavars(self):
        flags = self.help("uvicorn-0.52.1.txt")
        self.assertEqual(flags["--loop"], ("--loop", True))
        self.assertEqual(flags["--host"], ("--host", True))
        self.assertEqual(flags["--ws-per-message-deflate"], ("--ws-per-message-deflate", True))
        self.assertEqual(flags["--access-log"], ("--access-log", False))
        self.assertEqual(flags["--no-access-log"], ("--no-access-log", False))
        self.assertNotEqual(flags["--access-log"][0], flags["--no-access-log"][0])

    def test_argparse_repeated_alias_metavar(self):
        flags = self.help("python-http-server-3.12.16.txt")
        self.assertEqual(flags["-b"], ("--bind", True))
        self.assertEqual(flags["--cgi"], ("--cgi", False))
        self.assertEqual(flags["--protocol"], ("--protocol", True))

    def test_gnu_attached_optional_and_fixed_alias(self):
        flags = self.help("ls-9.7.txt")
        self.assertEqual(flags["--color"], ("--color", False))
        self.assertEqual(flags["--block-size"], ("--block-size", True))
        self.assertEqual(flags["--indicator-style"], ("--indicator-style", True))
        self.assertEqual(flags["-p"], ("--indicator-style", False))
        flags = self.help("grep-3.11.txt")
        self.assertEqual(flags["--color"], ("--color", False))
        self.assertEqual(flags["--regexp"], ("--regexp", True))
        self.assertEqual(flags["--silent"], ("--quiet", False))

    def test_description_examples_not_options(self):
        text = """Usage: tool [OPTIONS]

Options:
  --flag      Actual flag.
              --example TEXT
      --other in the example

Examples:
  --not-a-flag
"""
        flags = parse_help(text, help_format="click")
        self.assertEqual(flags, {"--flag": ("--flag", False)})
        text = """Usage: tool [OPTIONS]

Options:
  -r, --real <VALUE>
          --invented
      --another
"""
        flags = parse_help(text, help_format="clap")
        self.assertNotIn("--invented", flags)
        self.assertIn("--another", flags)

    def test_argparse_optional_metavar_does_not_consume_option(self):
        flags = parse_help("usage: app [options]\n\noptions:\n  --mode [MODE]  mode\n")
        result, count = source_lint("```bash\napp --mode --unknown\n```", {("app",): flags})
        self.assertEqual(count, 1)
        self.assertEqual(result[0]["flag"], "--unknown")

    def test_import_catalog_cli_and_hash_guard(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            manifest = path / "catalog.json"
            snapshot = path / "help.txt"
            snapshot.write_text((FIXTURES / "uvicorn-0.52.1.txt").read_text())
            docs = path / "demo.md"
            docs.write_text("```bash\nuvicorn app:app --no-access-log --port 8000\nuvicorn app:app --not-real\n```")
            cmd = [sys.executable, "-m", "docflags"]
            common = ["--entry", "uvicorn", str(snapshot), "0.52.1",
                      "https://github.com/Kludex/uvicorn/releases/tag/0.52.1", "click"]
            init = subprocess.run(cmd + ["import-catalog", "--output", str(manifest)] + common,
                                  text=True, capture_output=True)
            self.assertEqual(init.returncode, 0, init.stderr)
            # Refuse to overwrite an existing manifest.
            overwrite = subprocess.run(cmd + ["import-catalog", "--output", str(manifest)] + common,
                                       text=True, capture_output=True)
            self.assertEqual(overwrite.returncode, 2)
            lint = subprocess.run(cmd + ["--catalog", str(manifest), "--format", "json", str(docs)],
                                  text=True, capture_output=True)
            self.assertEqual(lint.returncode, 1, lint.stderr)
            result = json.loads(lint.stdout)
            self.assertEqual(result["matched_examples"], 2)
            self.assertEqual([x["flag"] for x in result["findings"]], ["--not-real"])
            snapshot.write_text(snapshot.read_text() + "\n")
            lint = subprocess.run(cmd + ["--catalog", str(manifest), str(docs)],
                                  text=True, capture_output=True)
            self.assertEqual(lint.returncode, 2)
            self.assertIn("checksum mismatch", lint.stderr)

    def test_import_catalog_multiple_sources_and_conflicts(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            a, b = path / "a.txt", path / "b.txt"
            a.write_text("Usage: foo [OPTIONS]\n\nOptions:\n  --flag      Example.\n")
            b.write_text("Usage: foo [OPTIONS]\n\nOptions:\n  --extra TEXT  Example.\n")
            manifest = path / "catalog.json"
            cmd = [sys.executable, "-m", "docflags", "import-catalog",
                   "--output", str(manifest)]
            entries = ["--entry", "foo", str(a), "1.0", "local help A", "click",
                       "--entry", "foo", str(b), "1.0", "local help B", "click"]
            result = subprocess.run(cmd + entries, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            from docflags import normalize_catalog
            flags = normalize_catalog(manifest)[("foo",)]
            self.assertEqual(flags["--flag"], ("--flag", False))
            self.assertEqual(flags["--extra"], ("--extra", True))
            manifest.unlink()
            entries[9] = "2.0"
            result = subprocess.run(cmd + entries, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(manifest.exists())
            entries[9] = "1.0"
            b.write_text("Usage: foo [OPTIONS]\n\nOptions:\n  --flag TEXT  Conflict.\n")
            result = subprocess.run(cmd + entries, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(manifest.exists())


if __name__ == "__main__":
    unittest.main()
