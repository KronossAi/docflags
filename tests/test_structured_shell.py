"""Opt-in structured lexer, scanner and real CLI dispatch."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags import command_records, parse_help, source_lint
from docflags_shell import command_segments


FLAGS = parse_help("Flags:\n  -a, --all  All\n  -i, --interactive  Interactive\n"
                   "  -n, --namespace string  Namespace\n  --title string  Title\n"
                   "  --privileged  Privileged\n  --rm  Remove\n")
SPECS = {("tool", "list"): FLAGS, ("docker", "run"): FLAGS}


class StructuredShellTests(unittest.TestCase):
    def lint(self, text, mode="structured"):
        return source_lint("```bash\n" + text + "\n```\n", SPECS, shell_mode=mode)

    def test_multiple_records_and_nonmatch(self):
        text = 'tool list --title "a | b" | cat && env FOO="a b" tool list --misspelled; sudo -n -- tool list --other'
        results, count = self.lint(text)
        self.assertEqual(count, 3)
        self.assertEqual([(i["line"], i["flag"]) for i in results],
                         [(2, "--misspelled"), (2, "--other")])
        self.assertEqual(self.lint(text, "conservative"), ([], 0))
        records = list(command_records(f"```bash\n{text}\n```", SPECS, shell_mode="structured"))
        self.assertEqual([r[2] for r in records], [("tool", "list"), None, ("tool", "list"), ("tool", "list")])

    def test_quotes_escapes_literals_and_assignment(self):
        self.assertEqual(command_segments(r"""NAME='one two' tool list --title "a\$b" '|' a\&b '#x' # comment"""),
                         [["tool", "list", "--title", "a$b", "|", "a&b", "#x"]])
        self.assertEqual(command_segments("'NAME=x' tool list"), [["NAME=x", "tool", "list"]])
        self.assertEqual(self.lint(r"""tool list --title '$LITERAL' --bad || tool list -- --payload""")[1], 2)

    def test_unsupported_syntax_does_not_leak_segments(self):
        for line in [
            'tool list --noise | $(echo x; tool list --not-a-command)',
            'tool list --noise && other "$DYNAMIC"',
            'tool list --noise > out; tool list --not-a-command',
            'tool list --noise |& cat', 'tool list --noise &&', 'tool list --noise *',
            'tool list --noise || ( echo foo )', 'tool list --noise; if foo; then bar; fi',
            'tool list "unterminated', 'tool list --noise & tool list --other',
        ]:
            with self.subTest(line=line):
                self.assertEqual(self.lint(line), ([], 0))

    def test_unrecognized_wrapper_options_not_guessed(self):
        self.assertEqual(self.lint('env -S "tool list --bad"; sudo -u root tool list --bad'), ([], 0))

    def test_docker_boundary_and_known_short_clusters(self):
        results, count = self.lint(
            "docker run --rm --privileged image --install all | cat; "
            "tool list -ain team --unknown || tool list -anprod --other; "
            "tool list -az --not-reported"
        )
        self.assertEqual(count, 4)
        self.assertEqual([r["flag"] for r in results], ["--unknown", "--other"])

    def test_cli_mode(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as work:
            markdown = Path(work) / "sample.md"
            markdown.write_text("```bash\ntrue && gh ruleset view --no-parents | cat\n```\n", encoding="utf-8")
            cmd = [sys.executable, "-m", "docflags", "--preset", "gh-2.46.0",
                   "--format", "json", "--require-match", str(markdown)]
            result = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            result = subprocess.run(cmd + ["--shell-mode", "structured"], cwd=root,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            report = json.loads(result.stdout)
            self.assertEqual(report["matched_examples"], 1)
            self.assertEqual(report["findings"][0]["suggestion"], "--parents=false")

    def test_continuation_does_not_insert_space_in_word(self):
        results, count = self.lint("tool list --mis" + chr(92) + "\nspelled")
        self.assertEqual(count, 1)
        self.assertEqual(results[0]["flag"], "--misspelled")

    def test_multiline_data_never_linted_as_following_commands(self):
        for text in ("cat <<EOF\ntool list --fake\nEOF",
                     "printf '%s\ntool list --fake\n'",
                     "echo $(printf ''\ntool list --fake\n)"):
            with self.subTest(text=text):
                self.assertEqual(self.lint(text), ([], 0))
