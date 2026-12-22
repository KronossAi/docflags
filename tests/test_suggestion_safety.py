"""Typos may be suggested, but recommendations must not invert intent."""
import unittest

from docflags import parse_help, source_lint


class FlagSuggestionSafetyTests(unittest.TestCase):
    def suggestion(self, given, help_line):
        help_text = f"FLAGS\n  {help_line}\n"
        markdown = f"```bash\ngh repo edit {given}\n```\n"
        findings, matched = source_lint(markdown, {("gh", "repo", "edit"): parse_help(help_text)})
        self.assertEqual(matched, 1)
        self.assertEqual(len(findings), 1)
        return findings[0]["suggestion"]

    def test_enable_disable_are_not_interchangeable(self):
        self.assertIsNone(self.suggestion("--disable-issues", "--enable-issues  Toggle issues"))
        self.assertIsNone(self.suggestion("--enable-issues", "--disable-issues  Toggle issues"))

    def test_no_prefix_does_not_fuzzy_match_positive(self):
        self.assertIsNone(self.suggestion("--no-long-setting", "--long-setting string  Setting"))
        self.assertIsNone(self.suggestion("--long-setting", "--no-long-setting  Disable setting"))

    def test_explicit_exact_bool_negation_still_allowed(self):
        self.assertEqual(self.suggestion("--no-parents", "--parents  Include parents"),
                         "--parents=false")

    def test_typo_within_same_polarity_still_suggested(self):
        self.assertEqual(self.suggestion("--enable-isues", "--enable-issues  Toggle issues"),
                         "--enable-issues")
