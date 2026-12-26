"""Static expected commands through scoped project managers."""
import json
from pathlib import Path
import tempfile
import unittest

from docflags_discovery import discover, detection_exit
from docflags_suggest import suggest_from_metadata

try:
    import yaml
except ImportError:
    yaml=None
try:
    import tomllib
except ImportError:
    tomllib=None

HASH="sha512-"+"A"*88
PNPM_LOCK=f"""lockfileVersion: '9.0'
importers:
  .:
    devDependencies:
      npm:
        specifier: 12.2.3
        version: 12.2.3
packages:
  npm@12.2.3:
    resolution: {{integrity: {HASH}}}
    hasBin: true
snapshots:
  npm@12.2.3: {{}}
"""
UV_MANIFEST='[project]\nname="sample"\nversion="1.0.0"\nrequires-python=">=3.12"\ndependencies=["pip==26.3"]\n'
UV_LOCK='''version = 1
revision = 5
requires-python = ">=3.12"
[[package]]
name = "sample"
version = "1.0.0"
source = { virtual = "." }
dependencies = [{ name = "pip" }]
[package.metadata]
requires-dist = [{ name = "pip", specifier = "==26.3" }]
[[package]]
name = "pip"
version = "26.3"
source = { registry = "https://pypi.org/simple" }
'''


class ManagedLocks(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
    def pnpm(self):
        self.put("package.json",json.dumps({"name":"sample","packageManager":"pnpm@11.25.0",
                                          "devDependencies":{"npm":"12.2.3"}}))
        self.put("pnpm-lock.yaml",PNPM_LOCK)
    def uv(self):
        self.put("pyproject.toml",UV_MANIFEST);self.put("uv.lock",UV_LOCK)

    @unittest.skipIf(yaml is None,"optional YAML")
    def test_pnpm_child_options_isolated_from_manager(self):
        self.pnpm()
        self.put("README.md","~~~sh\npnpm exec npm install --definitely-unknown\npnpm exec -- npm install --help\n~~~")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"locked-manager-invocation-resolved":2})
        self.assertEqual([(x["flag"],x["preset"]) for x in r["interpretation"]["findings"]],[("--definitely-unknown","npm-12.2.3")])
        self.assertTrue(all(x["version_target"]["source"]["manager_preset"]=="pnpm-11.25.0" for x in r["commands"]))
        self.assertTrue(all(x["version_target"]["source"]["runtime_verified"] is False for x in r["commands"]))

    @unittest.skipIf(yaml is None,"optional YAML")
    def test_pnpm_competing_binaries_and_custom_scope_abstain(self):
        self.pnpm()
        self.put("README.md","~~~sh\npnpm exec npm install --definitely-unknown\n~~~")
        self.put("package.json",json.dumps({"name":"sample","packageManager":"pnpm@11.25.0",
                                          "devDependencies":{"npm":"12.2.3","other":"1.0.0"}}))
        variant=PNPM_LOCK.replace("packages:", "      other:\n        specifier: 1.0.0\n        version: 1.0.0\npackages:",1).replace("snapshots:",f"  other@1.0.0:\n    resolution: {{integrity: {HASH}}}\n    hasBin: true\nsnapshots:",1)+"  other@1.0.0: {}\n"
        self.put("pnpm-lock.yaml",variant)
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-unresolved":1})
        self.assertEqual(r["interpretation"]["findings"],[])
        self.pnpm()
        self.put(".npmrc","node-linker=hoisted\n")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-unsupported-context":1})
        self.assertEqual(r["interpretation"]["findings"],[])

    @unittest.skipIf(yaml is None,"optional YAML")
    def test_pnpm_no_manager_pin_or_incompatible_explicit_manager(self):
        self.pnpm()
        self.put("README.md","~~~sh\npnpm exec npm install --help\n~~~")
        r=discover(self.root,presets=["pnpm-12.30.1"],interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-conflict":1})
        self.put("package.json",json.dumps({"name":"sample","devDependencies":{"npm":"12.2.3"}}))
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-unresolved":1})

    @unittest.skipIf(tomllib is None,"TOML parser")
    def test_uv_locked_exact_and_forwarded_arguments(self):
        self.uv()
        self.put("README.md","~~~sh\nuv run --locked --exact -- pip install --help\nuv run --locked pip install --definitely-unknown\n~~~")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"locked-manager-invocation-resolved":2})
        f=r["interpretation"]["findings"]
        self.assertEqual([(x["flag"],x["preset"]) for x in f],[("--definitely-unknown","pip-26.3")])
        self.assertEqual({x["version_target"]["source"]["exact_sync"] for x in r["commands"]},{True,False})
        self.assertEqual(detection_exit(r),1)

    @unittest.skipIf(tomllib is None,"TOML parser")
    def test_uv_alt_sources_or_extra_packages_abstain(self):
        self.uv()
        self.put("README.md","~~~sh\nuv run --locked pip install --definitely-unknown\n~~~")
        self.put("uv.lock",UV_LOCK+'\n[[package]]\nname="other"\nversion="1.0.0"\nsource={registry="https://pypi.org/simple"}\n')
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-unresolved":1})
        self.assertEqual(r["interpretation"]["findings"],[])
        self.uv()
        self.put("uv.toml","no-sync = true\n")
        self.assertEqual(discover(self.root,interpret=True)["status_counts"],{"document-target-unsupported-context":1})
        (self.root/"uv.toml").unlink()
        self.put("README.md","~~~sh\ncd other\nuv run --locked pip install --help\n~~~")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"]["document-target-unsupported-context"],1)

    @unittest.skipIf(tomllib is None,"TOML parser")
    def test_uv_unlocked_or_extra_wrapper_options_not_reinterpreted(self):
        self.uv()
        self.put("README.md","~~~sh\nuv run pip install --help\nuv run --locked --no-sync pip install --help\n~~~")
        r=discover(self.root,interpret=True)
        self.assertNotIn("locked-manager-invocation-resolved",r["status_counts"])
