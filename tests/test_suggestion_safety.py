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

    def test_no_invented_cobra_boolean_for_non_cobra_or_untyped_catalog(self):
        samples=[('argparse','usage: demo [options]\noptions:\n  --parents  Include parents'),
                 ('click','Usage: demo [OPTIONS]\nOptions:\n  --parents  Include parents'),
                 ('gnu','Usage: demo [OPTION]\nOptions:\n  --parents  Include parents')]
        for family,help_text in samples:
            flags=parse_help(help_text,family)
            rows,n=source_lint('```bash\ndemo --no-parents\n```',{('demo',):flags})
            self.assertEqual(n,1);self.assertIsNone(rows[0]['suggestion'],family)
        rows,_=source_lint('```bash\ndemo --no-parents\n```',{('demo',):{'--parents':('--parents',False)}})
        self.assertIsNone(rows[0]['suggestion'])
    def test_count_and_optional_attached_value_do_not_consume_following_option(self):
        flags=parse_help('Flags:\n  -v, --verbose count  Increase verbosity\n  --dry-run string[="client"]  Mode\n  --parents  Include parents','cobra')
        self.assertEqual(flags['--verbose'],('--verbose',False));self.assertEqual(flags['--dry-run'],('--dry-run',False))
        doc='```bash\ndemo --verbose --unknown\ndemo --dry-run --unknown\ndemo --no-dry-run\ndemo --no-parents\n```'
        rows,n=source_lint(doc,{('demo',):flags},shell_mode='structured');self.assertEqual(n,4)
        self.assertEqual([x['flag'] for x in rows],['--unknown','--unknown','--no-dry-run','--no-parents'])
        self.assertIsNone(rows[2]['suggestion']);self.assertEqual(rows[3]['suggestion'],'--parents=false')

    def test_typo_within_same_polarity_still_suggested(self):
        self.assertEqual(self.suggestion("--enable-isues", "--enable-issues  Toggle issues"),
                         "--enable-issues")
