"""Pin the CLI behavior and version-specific matching of built-in presets."""
import contextlib
import io
import json
from pathlib import Path
import sys
import types
import tempfile
import unittest
from unittest.mock import patch

import docflags
from docflags_presets import PRESETS, load_preset


class PresetTests(unittest.TestCase):
    def run_lint(self, preset, text):
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as work, contextlib.redirect_stdout(output):
            path=Path(work)/"doc.md"
            path.write_text(text,encoding="utf-8")
            code = docflags.main(["--preset", preset, "--format", "json", "--require-match", str(path)])
        return code, json.loads(output.getvalue())

    def test_scoped_kubectl_flag(self):
        code, result = self.run_lint(
            "kubectl-1.35",
            "```bash\nkubectl run demo --image=example --generator=run-pod/v1\n```\n",
        )
        self.assertEqual(code, 1)
        self.assertEqual(result["matched_examples"], 1)
        self.assertEqual(result["findings"][0]["flag"], "--generator")

    def test_optional_value_does_not_skip_next_flag(self):
        code, result = self.run_lint(
            "kubectl-1.35",
            "```bash\nkubectl run demo --image=example --dry-run --not-real\n```\n",
        )
        self.assertEqual(code, 1)
        self.assertEqual(result["findings"][0]["flag"], "--not-real")

    def test_known_options_all_five_presets(self):
        cases = {
            "kubectl-1.35": "kubectl run demo --image example --dry-run=client -n sandbox",
            "gh-2.46.0": "gh pr list -L 5 --state open --json number",
            "helm-3.17.2": "helm install demo ./chart -f values.yaml --set image.tag=1 --dry-run=client -n local",
            "helm-3.17.3": "helm list -A --output json --namespace example",
            "docker-27.5.1": "docker ps -a -n 2 --format json",
        }
        for preset, example in cases.items():
            with self.subTest(preset=preset):
                code, result = self.run_lint(preset, "```bash\n" + example + "\n```\n")
                self.assertEqual(code, 0)
                self.assertEqual(result, {"matched_examples": 1, "findings": []})

    def test_helm_install_legacy_name(self):
        code, result = self.run_lint(
            "helm-3.17.2",
            "~~~bash\nhelm install ./chart --dry-run --name old\n~~~\n",
        )
        self.assertEqual(code, 1)
        self.assertEqual(result["matched_examples"], 1)
        self.assertEqual([(i["line"], i["flag"]) for i in result["findings"]], [(2, "--name")])

    def test_helm_install_catalog_scope_and_arity(self):
        flags = load_preset("helm-3.17.2")[("helm", "install")]
        self.assertEqual(sum(name.startswith("--") for name in flags), 61)
        self.assertEqual(sum(not name.startswith("--") for name in flags), 6)
        self.assertNotIn("--name", flags)
        self.assertTrue(flags["-f"][1])
        self.assertTrue(flags["--set"][1])
        self.assertFalse(flags["--dry-run"][1])
        self.assertEqual(docflags.source_lint("~~~bash\nhelm list --name old\n~~~",
                                             load_preset("helm-3.17.2")), ([], 0))

    def test_explicit_and_mutually_exclusive(self):
        for argv in (["doc.md"], ["--preset", "kubectl", "doc.md"],
                     ["--preset", "kubectl-1.35", "--catalog", "c.json", "doc.md"]):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as failure:
                    docflags.main(argv)
                self.assertEqual(failure.exception.code, 2)

    def test_list_and_isolated_options(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(docflags.main(["--list-presets"]), 0)
        for name, metadata in PRESETS.items():
            self.assertIn(name, output.getvalue())
            for command in metadata["commands"]:
                self.assertIn(command, output.getvalue())
                self.assertTrue(metadata["sources"][command])
        flags = load_preset("docker-27.5.1")[("docker", "ps")]
        flags.clear()
        self.assertIn("--all", load_preset("docker-27.5.1")[("docker", "ps")])

    def test_mcp_dispatch_is_exact_and_lazy(self):
        stub = types.ModuleType("docflags_mcp")
        stub.main = lambda: 7
        with patch.dict(sys.modules, {"docflags_mcp": stub}):
            self.assertEqual(docflags.main(["--mcp"]), 7)
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                docflags.main(["--mcp", "doc.md"])


if __name__ == "__main__":
    unittest.main()
