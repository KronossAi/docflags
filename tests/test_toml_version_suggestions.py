"""Read-only TOML declarations, independent of installed CLI or release identity."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from docflags_suggest import scan, suggest_from_metadata
from docflags_discovery import select_presets
from docflags_version_targets import Contexts

try:
    import tomllib
except ImportError:
    tomllib = None


def families(report):
    return {row["family"]: row for row in report["tools"]}


@unittest.skipIf(tomllib is None, "standard TOML parser requires Python 3.11+")
class TomlVersionSuggestions(unittest.TestCase):
    def test_literal_mise_and_pinned_dependencies(self):
        report=suggest_from_metadata({
            "mise.toml": '[tools]\n"github:BurntSushi/ripgrep"="16.0.0"\nhelm={version="3.17.3"}\npython="3.13.5"\n',
            "pyproject.toml": '[project]\ndependencies=["uv==0.13.15","pip==26.3","uvicorn==1.0"]\n[project.optional-dependencies]\nci=["awscli==1.46.3"]\n',
        })
        expected=["helm-3.17.3","pip-26.3","python-3.13.5","ripgrep-16.0.0","uv-0.13.15"]
        self.assertEqual(report["suggested_presets"],expected)
        self.assertEqual(select_presets(report,[]),(expected,[]))
        self.assertNotIn("awscli",families(report))

    def test_conflicts_and_unresolved_mise_options(self):
        report=suggest_from_metadata({
            "mise.toml": '[tools]\nhelm=["3.17.3","3.17.2"]\nuv={version="0.13.15",os=["linux"]}\npython="{{env.SECRET}}"\n',
            ".mise.toml": '[tools]\nhelm="3.17.3"\n',
            ".tool-versions": "uv 0.13.15\n",
            "pyproject.toml": "[project]\ndependencies=[\"pip==26.3; python_version > '3.10'\"]\n",
        })
        self.assertEqual(report["suggested_presets"],[])
        for name in ("helm","uv","python","pip"):
            self.assertEqual(families(report)[name]["status"],"unresolved-version")
        self.assertNotIn("SECRET",json.dumps(report))

    def test_overrides_invalid_and_unrecognized_backend(self):
        report=suggest_from_metadata({"mise.toml": '[tools]\nhelm="3.17.3"\n"npm:fake"="12.2.3"\n[plugins]\nhelm="https://secret.test/credential"\n'})
        self.assertEqual(report["suggested_presets"],[])
        self.assertNotIn("secret.test",json.dumps(report))
        self.assertNotIn("npm",families(report))
        bad=suggest_from_metadata({"mise.toml":'[tools]\nhelm="3.17.3"\nhelm="3.17.2"\n'})
        self.assertEqual(bad["sources"][0]["status"],"skipped-invalid-or-unreadable")

    def test_own_release_is_not_an_environment_pin(self):
        cargo='[package]\nname="ripgrep"\nversion="16.0.0"\nrepository="https://github.com/BurntSushi/ripgrep"\n[[bin]]\nname="rg"\npath="crates/core/main.rs"\n'
        report=suggest_from_metadata({"Cargo.toml":cargo})
        row=families(report)["ripgrep"]
        self.assertEqual(row["status"],"project-release-candidate")
        self.assertEqual(row["project_release_presets"],["ripgrep-16.0.0"])
        self.assertEqual(select_presets(report,[]),([],[]))
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);(root/"Cargo.toml").write_text(cargo)
            self.assertEqual(scan(root),report)
            context=Contexts(root).candidate(root,"ripgrep")
            self.assertEqual(context["candidate_preset"],"ripgrep-16.0.0")
            self.assertEqual(context["status"],"project-release-candidate")
            (root/".docflags.json").write_text(json.dumps({"schema":"docflags-project/v1",
                                                           "presets":["ripgrep-15.2.0"]}))
            context=Contexts(root).candidate(root,"ripgrep")
            self.assertEqual(context["status"],"conflicting-context")
            self.assertIsNone(context["candidate_preset"])
        pinned=suggest_from_metadata({"Cargo.toml":cargo,".tool-versions":"ripgrep 15.2.0\n"})
        self.assertEqual(pinned["suggested_presets"],["ripgrep-15.2.0"])
        self.assertEqual(families(pinned)["ripgrep"]["project_release_presets"],["ripgrep-16.0.0"])
        for bad in (cargo.replace("BurntSushi","unrelated"),cargo.replace('name="rg"','name="other"'),cargo.replace('version="16.0.0"','version.workspace=true')):
            self.assertEqual(families(suggest_from_metadata({"Cargo.toml":bad})),{})

    def test_dynamic_dependencies_and_no_execution(self):
        with patch("subprocess.Popen",side_effect=AssertionError("execution")):
            report=suggest_from_metadata({"pyproject.toml": '[project]\ndynamic=["dependencies"]\ndependencies=["pip==26.3"]\n',
                                          "mise.toml": '[tools]\nuv="0.13.15"\n[hooks]\nenter="touch NEVER_RUN"\n'})
        self.assertEqual(report["suggested_presets"],["uv-0.13.15"])
        self.assertNotIn("NEVER_RUN",json.dumps(report))

    def test_cli_target_selection(self):
        # Public CLI integration is tested separately by subprocess below.
        import subprocess,sys
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);(root/"mise.toml").write_text('[tools]\nripgrep="16.0.0"\n')
            (root/"README.md").write_text('~~~sh\nrg --definitely-invalid sample\n~~~\n')
            cli=Path(__file__).resolve().parents[1]/"docflags.py"
            run=subprocess.run([sys.executable,str(cli),"detect-commands","--root",work,"--format","json"],text=True,capture_output=True)
            self.assertIn(run.returncode,(1,2),run.stderr)
            report=json.loads(run.stdout)
            self.assertEqual(report["selected_presets"],["ripgrep-16.0.0"])
            self.assertTrue(report["interpretation"]["findings"])
