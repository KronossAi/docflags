import json
from pathlib import Path
import subprocess
import sys
import unittest

from docflags import normalize_catalog, parse_help, source_lint

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "fixtures"


class DocFlagsTests(unittest.TestCase):
    def setUp(self):
        self.specs = normalize_catalog(FIXTURES / "catalog.json")

    def lint(self, line):
        return source_lint("~~~bash\n" + line + "\n~~~\n", self.specs)

    def test_two_historical_regressions(self):
        result, matched = source_lint((FIXTURES / "known-bugs.md").read_text(), self.specs)
        self.assertEqual(matched, 2)
        self.assertEqual([(i["line"], i["flag"]) for i in result],
                         [(6, "--no-parents"), (12, "--select")])
        self.assertEqual(result[0]["suggestion"], "--parents=false")
        self.assertIsNone(result[1]["suggestion"])

    def test_valid_documentation(self):
        self.assertEqual(source_lint((FIXTURES / "valid.md").read_text(), self.specs), ([], 2))

    def test_flag_like_value(self):
        self.assertEqual(self.lint('gh ruleset view --org "--not-a-flag"'), ([], 1))

    def test_inherited_option(self):
        self.assertEqual(self.lint("gh ruleset view --help -R cli/cli"), ([], 1))

    def test_end_of_options(self):
        self.assertEqual(self.lint("gh ruleset view -- --not-a-flag"), ([], 1))

    def test_unrelated_or_dynamic_commands(self):
        for command in ["other --no-parents", "gh ruleset view $FLAGS",
                        "gh ruleset view --no-parents | cat", 'gh ruleset view "']:
            with self.subTest(command=command):
                self.assertEqual(self.lint(command), ([], 0))

    def test_multiline_line_number(self):
        result, matched = self.lint("gh ruleset view \\\n    --no-parents")
        self.assertEqual(matched, 1)
        self.assertEqual(result[0]["line"], 2)

    def test_skip_non_shell_and_console_output(self):
        self.assertEqual(source_lint("~~~text\ngh ruleset view --no-parents\n~~~", self.specs), ([], 0))
        result, matched = source_lint("~~~console\ngh ruleset view --no-parents\n$ gh ruleset view --help\n~~~", self.specs)
        self.assertEqual((result, matched), ([], 1))

    def test_blockquoted_fenced_examples(self):
        text = "> > ~~~bash\n> > gh ruleset view --no-parents\n> > ~~~\n"
        result, matched = source_lint(text, self.specs)
        self.assertEqual(matched, 1)
        self.assertEqual([(i["line"], i["flag"]) for i in result], [(2, "--no-parents")])

    def test_leaving_quote_ends_its_unclosed_fence(self):
        text = "> ~~~bash\n> gh ruleset view --help\ngh ruleset view --no-parents\n"
        self.assertEqual(source_lint(text, self.specs), ([], 1))

    def test_inside_fence_quote_prefix_is_literal(self):
        text = "~~~bash\n> gh ruleset view --no-parents\n~~~\n"
        self.assertEqual(source_lint(text, self.specs), ([], 0))

    def test_adjacent_quote_and_top_level_fences(self):
        text = "> ~~~bash\n> gh ruleset view --help\n~~~bash\ngh ruleset view --no-parents\n~~~"
        findings, matched = source_lint(text, self.specs)
        self.assertEqual(matched, 2)
        self.assertEqual([(i["line"], i["flag"]) for i in findings], [(4, "--no-parents")])

    def test_invalid_help(self):
        with self.assertRaises(ValueError):
            parse_help("Examples:\n  --fake     not a flags section")

    def test_github_annotation(self):
        run = subprocess.run([sys.executable, "-m", "docflags", "--catalog",
                              "fixtures/catalog.json", "--format", "github",
                              "fixtures/known-bugs.md"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn("::error file=fixtures/known-bugs.md,line=6::gh ruleset view:", run.stdout)

    def test_exit_status_and_json(self):
        def run(name, *extra):
            return subprocess.run([sys.executable, "-m", "docflags", "--catalog",
                                   "fixtures/catalog.json", "--format", "json", *extra, name],
                                  cwd=ROOT, capture_output=True, text=True)
        broken = run("fixtures/known-bugs.md")
        self.assertEqual(broken.returncode, 1)
        self.assertEqual(len(json.loads(broken.stdout)["findings"]), 2)
        self.assertEqual(run("fixtures/valid.md").returncode, 0)
        self.assertEqual(run("README.md", "--require-match").returncode, 2)


if __name__ == "__main__":
    unittest.main()
