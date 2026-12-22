"""kubectl native help and explicit command-only console fences."""
import unittest

from docflags import parse_help, source_lint

# Reduced layout excerpt from kubectl v1.35.0 run --help and kubectl options.
RUN = """Options:
    --attach=false:
    -i, --stdin=false:
    --annotations=[]:
    --image='':
    --dry-run='none':

Usage:
  kubectl run NAME --image=image
"""
GLOBALS = """The following options can be passed to any command:

    -n, --namespace='':
    --warnings-as-errors=false:
    -v, --v=0:
    --cache-dir='/example/with:colon':
"""


class KubectlAndConsoleTests(unittest.TestCase):
    def setUp(self):
        self.opts = parse_help(RUN + "\n" + GLOBALS)
        self.specs = {("kubectl", "run"): self.opts}

    def test_native_local_and_global_option_arity(self):
        for flag, canonical, value in [
            ("--attach", "--attach", False), ("-i", "--stdin", False),
            ("--image", "--image", True), ("--annotations", "--annotations", True),
            ("-n", "--namespace", True), ("--warnings-as-errors", "--warnings-as-errors", False),
            ("-v", "--v", True), ("--cache-dir", "--cache-dir", True),
        ]:
            with self.subTest(flag=flag):
                self.assertEqual(self.opts[flag], (canonical, value))
        quoted_bool = parse_help("Options:\n    --mode='false':\n")
        self.assertEqual(quoted_bool["--mode"], ("--mode", True))

    def test_default_console_not_changed(self):
        text = "```console\nkubectl run nginx --generator=run-pod/v1\n```"
        self.assertEqual(source_lint(text, self.specs), ([], 0))

    def test_opt_in_console_matches_only_known_command_prefix(self):
        text = (
            "```console docflags-commands\n"
            "output: kubectl run nginx --generator=should-not-match\n"
            "kubectl run nginx --image nginx \\\n"
            "  --generator=run-pod/v1\n"
            "```\n"
        )
        results, count = source_lint(text, self.specs)
        self.assertEqual(count, 1)
        self.assertEqual([(x["line"], x["flag"]) for x in results], [(3, "--generator")])

    def test_opt_in_shell_session_keeps_shell_safety(self):
        text = (
            "```shell-session docflags-commands\n"
            "kubectl run nginx --image=nginx | cat\n"
            "kubectl run nginx --image=$IMAGE\n"
            "$ kubectl run nginx --image nginx -n demo -i --attach=false\n"
            "```"
        )
        self.assertEqual(source_lint(text, self.specs), ([], 1))
