"""Regression tests for the expanded, versioned command catalogs."""
import json
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest

from docflags import parse_help
from docflags_presets import PRESETS, load_preset


FIXTURES = Path(__file__).parent.parent / "fixtures" / "presets"


class ExpandedPresetTests(unittest.TestCase):
    def lint(self, preset, command):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "example.md"
            path.write_text(f"```bash\n{command}\n```\n", encoding="utf-8")
            run = subprocess.run(
                [sys.executable, "-m", "docflags", "--preset", preset,
                 "--format", "json", "--require-match", str(path)],
                capture_output=True, text=True, check=False,
            )
        return run.returncode, json.loads(run.stdout)

    def test_authentic_modern_gh_help(self):
        for command in ("gh pr diff", "gh pr create"):
            with self.subTest(command=command):
                captured = parse_help(
                    (FIXTURES / (command.replace(" ", "-") + "-help.txt")).read_text()
                )
                preset = load_preset("gh-2.108.0")[tuple(command.split())]
                self.assertEqual(preset, captured)
        self.assertEqual(self.lint("gh-2.108.0", "gh pr diff --name-only=false"),
                         (0, {"matched_examples": 1, "findings": []}))
        status, result = self.lint("gh-2.108.0", "gh pr diff --name-only --stat")
        self.assertEqual(status, 1)
        self.assertEqual(result["findings"][0]["flag"], "--stat")

    def test_helm_optional_dry_run_and_required_values(self):
        args = load_preset("helm-3.17.3")[("helm", "upgrade")]
        self.assertFalse(args["--dry-run"][1])
        self.assertTrue(args["--values"][1])
        self.assertEqual(self.lint("helm-3.17.3",
                                  "helm upgrade demo ./chart -f values.yaml --dry-run=client -n local"),
                         (0, {"matched_examples": 1, "findings": []}))
        status, result = self.lint("helm-3.17.3", "helm upgrade demo ./chart --dry-run --not-real")
        self.assertEqual(status, 1)
        self.assertEqual(result["findings"][0]["flag"], "--not-real")

    def test_kubectl_global_and_nested_commands(self):
        flags = load_preset("kubectl-1.35")[("kubectl", "get")]
        self.assertEqual(flags["-n"], ("--namespace", True))
        self.assertEqual(flags["--all-namespaces"], ("--all-namespaces", False))
        self.assertEqual(self.lint("kubectl-1.35",
                                  "kubectl rollout status deployment/demo --namespace local --timeout 10s"),
                         (0, {"matched_examples": 1, "findings": []}))
        status, result = self.lint("kubectl-1.35", "kubectl apply -f demo.yaml --validate --not-real")
        self.assertEqual(status, 1)
        self.assertEqual(result["findings"][0]["flag"], "--not-real")

    def test_docker_documented_values_and_payload(self):
        flags = load_preset("docker-27.5.1")[("docker", "run")]
        self.assertEqual(flags["-h"], ("--hostname", True))
        self.assertEqual(flags["--help"], ("--help", False))
        self.assertEqual(self.lint("docker-27.5.1",
                                  "docker run --hostname demo -d alpine echo --payload-flag"),
                         (0, {"matched_examples": 1, "findings": []}))
        status, result = self.lint("docker-27.5.1", "docker pull --not-real alpine")
        self.assertEqual(status, 1)
        self.assertEqual(result["findings"][0]["flag"], "--not-real")

    def test_all_entries_have_sources(self):
        for name, metadata in PRESETS.items():
            self.assertEqual(set(metadata["sources"]), set(metadata["commands"]), name)
            self.assertTrue(all(metadata["sources"].values()), name)


if __name__ == "__main__":
    unittest.main()
