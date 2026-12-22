"""Regression: efficient lookup preserves longest exact command matching."""
import unittest
from docflags import source_lint

class PrefixLookupTests(unittest.TestCase):
    def test_longest_prefix_and_unmatched(self):
        specs = {
            ("foo",): {"--general": ("--general", False)},
            ("foo", "bar"): {"--specific": ("--specific", False)},
            ("foo", "bar", "baz"): {"--most": ("--most", False)},
        }
        text = """```bash
foo --general
foo bar --specific
foo bar baz --most
foo bar --general
other foo bar --most
```
"""
        findings, matched = source_lint(text, specs)
        self.assertEqual(matched, 4)
        self.assertEqual([(x["line"], x["command"], x["flag"]) for x in findings],
                         [(5, "foo bar", "--general")])
