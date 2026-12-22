"""Regression tests for gh help snapshots with explicit optional booleans."""
import unittest

from docflags import parse_help, source_lint


class BooleanHelpTests(unittest.TestCase):
    def setUp(self):
        self.flags = parse_help(
            "FLAGS\n"
            "      --name-only[=true|false]  Display filenames, e.g. --name-only x\n"
            "  -d, --draft[=true|false]      Filter drafts\n"
            "      --color string          Use selected color\n"
            "INHERITED FLAGS\n"
            "      --help[=true|false]       Show help for command\n"
        )

    def test_explicit_bool_rows_and_aliases(self):
        for flag, canonical in (("--name-only", "--name-only"), ("--draft", "--draft"),
                                ("-d", "--draft"), ("--help", "--help")):
            with self.subTest(flag=flag):
                self.assertEqual(self.flags[flag], (canonical, False))
        self.assertEqual(self.flags["--color"], ("--color", True))

    def test_does_not_consume_following_option(self):
        for given in ("--name-only", "--name-only=false", "-d"):
            with self.subTest(given=given):
                findings, matched = source_lint(
                    f"```bash\ngh pr diff {given} --unknown-option\n```",
                    {("gh", "pr", "diff"): self.flags},
                )
                self.assertEqual(matched, 1)
                self.assertEqual([item["flag"] for item in findings], ["--unknown-option"])
