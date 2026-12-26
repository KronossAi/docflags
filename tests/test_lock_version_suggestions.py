"""Lockfile context must agree with the direct manifest and never imply PATH."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from docflags_discovery import select_presets
from docflags_suggest import scan, suggest_from_metadata
from docflags_version_targets import Contexts
from docflags_lock_versions import npm_matches, py_terms, py_matches

try:
    import tomllib
except ImportError:
    tomllib=None


def npm_data(version="12.30.1", spec="^12.0.0"):
    manifest={"name":"sample","version":"1.0.0","devDependencies":{"pnpm":spec}}
    lock={"lockfileVersion":3,"packages":{"":dict(manifest),
        "node_modules/pnpm":{"version":version,"resolved":f"https://registry.npmjs.org/pnpm/-/pnpm-{version}.tgz",
                              "integrity":"sha512-"+"A"*88,"bin":{"pnpm":"bin/pnpm.cjs"}}}}
    return manifest,lock


def npm_report(manifest,lock,other=None):
    files={"package.json":json.dumps(manifest),"package-lock.json":json.dumps(lock)}
    if other is not None:files["npm-shrinkwrap.json"]=json.dumps(other)
    return suggest_from_metadata(files)


PYPROJECT='[project]\nname="sample"\nversion="1.0.0"\nrequires-python=">=3.12"\ndependencies=["uv>=0.13.0,<0.14.0"]\n'
UV_LOCK='''version = 1
revision = 5
requires-python = ">=3.12"
[[package]]
name = "sample"
version = "1.0.0"
source = { virtual = "." }
dependencies = [{ name = "uv" }]
[package.metadata]
requires-dist = [{ name = "uv", specifier = "<0.14.0,>=0.13.0" }]
[[package]]
name = "uv"
version = "0.13.15"
source = { registry = "https://pypi.org/simple" }
'''


class LockVersionTests(unittest.TestCase):
    def test_npm_direct_context_only_and_document_context(self):
        manifest,lock=npm_data()
        report=npm_report(manifest,lock)
        row=report["tools"][0]
        self.assertEqual(row["status"],"lockfile-resolved-candidate")
        self.assertEqual(row["locked_presets"],["pnpm-12.30.1"])
        self.assertEqual(select_presets(report,[]),([],[]))
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            (root/"package.json").write_text(json.dumps(manifest))
            (root/"package-lock.json").write_text(json.dumps(lock))
            self.assertEqual(scan(root),report)
            self.assertEqual(Contexts(root).candidate(root,"pnpm")["candidate_preset"],"pnpm-12.30.1")

    def test_npm_rejects_stale_nested_and_substituted_packages(self):
        manifest,lock=npm_data()
        for change in (
            lambda x:x["packages"][""].update(devDependencies={"pnpm":"^11.0.0"}),
            lambda x:x["packages"][""].update(name="other"),
            lambda x:x["packages"]["node_modules/pnpm"].update(resolved="https://secret.test/KEY"),
            lambda x:x["packages"]["node_modules/pnpm"].update(link=True),
            lambda x:x["packages"]["node_modules/pnpm"].update(name="different"),
            lambda x:x["packages"]["node_modules/pnpm"].update(bin={"fake":"bin/pnpm.cjs"}),
            lambda x:x["packages"].update({"node_modules/other/node_modules/pnpm":x["packages"].pop("node_modules/pnpm")}),
        ):
            bad=copy.deepcopy(lock);change(bad)
            result=npm_report(manifest,bad)
            self.assertEqual(result["tools"],[])
            self.assertNotIn("secret.test",json.dumps(result))
        manifest["devDependencies"]["pnpm"]="^11.0.0"
        lock["packages"][""]["devDependencies"]={"pnpm":"^11.0.0"}
        self.assertEqual(npm_report(manifest,lock)["tools"],[])
        self.assertEqual(suggest_from_metadata({"package-lock.json":json.dumps(lock)})["tools"],[])

    def test_npm_conflicting_locks_and_explicit_manager(self):
        manifest,lock=npm_data(version="12.30.1",spec="^12.0.0")
        _,alternative=npm_data(version="12.2.0",spec="^12.0.0")
        row=npm_report(manifest,lock,alternative)["tools"][0]
        self.assertEqual(row["status"],"conflicting-lock-candidates")
        self.assertTrue(row["lockfile_version_mismatch"])
        manifest["packageManager"]="pnpm@11.25.0"
        result=npm_report(manifest,lock)
        self.assertEqual(result["suggested_presets"],["pnpm-11.25.0"])
        self.assertTrue(result["tools"][0]["lockfile_version_mismatch"])

    def test_supported_range_boundary(self):
        self.assertTrue(npm_matches("^0.2.0","0.2.15"))
        self.assertFalse(npm_matches("^0.2.0","0.3.0"))
        self.assertFalse(npm_matches("^0.0.2","0.0.3"))
        self.assertTrue(npm_matches("~12.30.0","12.30.1"))
        self.assertFalse(npm_matches("~12.30.0","12.31.0"))
        self.assertFalse(npm_matches("npm:other@12.30.1","12.30.1"))
        self.assertTrue(py_matches(py_terms("~=26.3"),"26.3.1"))
        self.assertFalse(py_matches(py_terms("~=26.3"),"27.0"))
        self.assertFalse(py_matches(py_terms(">=0.13.0,<0.14.0"),"0.14.0"))

    @unittest.skipIf(tomllib is None,"requires TOML")
    def test_uv_root_resolved_context_and_stale_lock(self):
        report=suggest_from_metadata({"pyproject.toml":PYPROJECT,"uv.lock":UV_LOCK})
        self.assertEqual(report["tools"][0]["status"],"lockfile-resolved-candidate")
        self.assertEqual(report["tools"][0]["locked_presets"],["uv-0.13.15"])
        self.assertEqual(report["suggested_presets"],[])
        for bad in (UV_LOCK.replace("0.13.15","0.14.0"),
                    UV_LOCK.replace(">=3.12",">=3.13"),
                    UV_LOCK.replace("revision = 5","revision = 999"),
                    UV_LOCK.replace('specifier = "<0.14.0,>=0.13.0"','specifier = ">=0.1.0"'),
                    UV_LOCK.replace('dependencies = [{ name = "uv" }]','dependencies = [{ name = "uv", marker = "sys_platform == \'linux\'" }]'),
                    UV_LOCK.replace('https://pypi.org/simple','https://secret.test/KEY'),
                    UV_LOCK+'\n[[package]]\nname="uv"\nversion="0.14.0"\nsource={registry="https://pypi.org/simple"}\n'):
            result=suggest_from_metadata({"pyproject.toml":PYPROJECT,"uv.lock":bad})
            self.assertNotIn("locked_versions",result["tools"][0])
            self.assertNotIn("secret.test",json.dumps(result))
        result=suggest_from_metadata({"pyproject.toml":PYPROJECT.replace("uv>=0.13.0,<0.14.0","uv>=0.13.0,<0.14.0; python_version > '3.10'"),"uv.lock":UV_LOCK})
        self.assertNotIn("locked_versions",result["tools"][0])

    def test_literal_mcp_never_opens_paths(self):
        manifest,lock=npm_data()
        with patch("pathlib.Path.open",side_effect=AssertionError("path access")),patch("subprocess.Popen",side_effect=AssertionError("execution")):
            result=npm_report(manifest,lock)
        self.assertEqual(result["tools"][0]["locked_versions"],["12.30.1"])
