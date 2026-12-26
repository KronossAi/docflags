"""pnpm/Yarn paired manifest discovery, YAML bounds and scope separation."""
import json
from pathlib import Path
import tempfile
import unittest

from docflags_discovery import select_presets
from docflags_suggest import suggest_from_metadata,scan
from docflags_version_targets import Contexts

try:
    import yaml
except ImportError:
    yaml=None

HASH="sha512-"+"A"*88
CHECKSUM="10c0/"+"a"*128
PROJECT=f"""lockfileVersion: '9.0'
importers:
  .:
    devDependencies:
      npm:
        specifier: ~12.2.0
        version: 12.2.3
packages:
  npm@12.2.3:
    resolution: {{integrity: {HASH}}}
    hasBin: true
snapshots:
  npm@12.2.3: {{}}
"""
BOOT=f"""lockfileVersion: '9.0'
importers:
  .:
    configDependencies: {{}}
    packageManagerDependencies:
      pnpm:
        specifier: ^12.30.0
        version: 12.30.1
packages:
  pnpm@12.30.1:
    resolution: {{integrity: {HASH}}}
    hasBin: true
snapshots:
  pnpm@12.30.1: {{}}
"""
YARN=f"""__metadata:
  version: 10
  cacheKey: 10c0
"sample@workspace:.":
  version: 0.0.0-use.local
  resolution: "sample@workspace:."
  dependencies:
    pnpm: "npm:~12.30.0"
  languageName: unknown
  linkType: soft
"pnpm@npm:~12.30.0, pnpm@npm:^12.0.0":
  version: 12.30.1
  resolution: "pnpm@npm:12.30.1"
  bin:
    pnpm: pnpm
  checksum: {CHECKSUM}
  languageName: node
  linkType: hard
"""


def report(file,text,manifest):
    return suggest_from_metadata({"package.json":json.dumps(manifest),file:text})


def rows(result):
    return {r["family"]:r for r in result["tools"]}


@unittest.skipIf(yaml is None,"optional YAML reader")
class YamlLockTests(unittest.TestCase):
    def test_pnpm_root_and_boot_are_distinct(self):
        manifest={"name":"sample","devDependencies":{"npm":"~12.2.0"},
                  "devEngines":{"packageManager":{"name":"pnpm","version":"^12.30.0"}}}
        r=report("pnpm-lock.yaml","---\n"+BOOT+"---\n"+PROJECT,manifest)
        self.assertEqual(rows(r)["npm"]["locked_versions"],["12.2.3"])
        manager=rows(r)["pnpm"]
        self.assertEqual(manager["locked_manager_versions"],["12.30.1"])
        self.assertNotIn("locked_versions",manager)
        self.assertEqual(manager["status"],"lockfile-manager-resolved-candidate")
        self.assertEqual(select_presets(r,[]),([],[]))
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);(root/"package.json").write_text(json.dumps(manifest))
            (root/"pnpm-lock.yaml").write_text("---\n"+BOOT+"---\n"+PROJECT)
            self.assertEqual(scan(root),r)
            self.assertEqual(Contexts(root).candidate(root,"pnpm")["candidate_preset"],"pnpm-12.30.1")

    def test_pnpm_single_doc_and_boot_never_substitutes_project(self):
        m={"devDependencies":{"npm":"~12.2.0"}}
        self.assertEqual(rows(report("pnpm-lock.yaml",PROJECT,m))["npm"]["locked_presets"],["npm-12.2.3"])
        bad=report("pnpm-lock.yaml",BOOT,m)
        self.assertEqual(bad["tools"],[])
        self.assertEqual(bad["sources"][-1]["status"],"skipped-invalid-or-unreadable")
        # A boot entry cannot establish a direct dependency at the project root.
        m={"devDependencies":{"pnpm":"^12.30.0"}}
        self.assertEqual(report("pnpm-lock.yaml","---\n"+BOOT+"---\n"+PROJECT,m)["tools"],[])

    def test_pnpm_rejects_stale_link_revision_and_peer_variants(self):
        m={"devDependencies":{"npm":"~12.2.0"}}
        for bad in (PROJECT.replace("~12.2.0","^12.2.0"),
                    PROJECT.replace("version: 12.2.3","version: link:../other"),
                    PROJECT.replace("version: 12.2.3","version: 12.2.3(peer@1.0.0)"),
                    PROJECT.replace("hasBin: true","hasBin: false"),
                    PROJECT.replace("resolution: {integrity:","resolution: {revision: 1, integrity:"),
                    PROJECT.replace("resolution: {integrity:","resolution: {tarball: https://secret.example/KEY, integrity:"),
                    PROJECT.replace("snapshots:\n  npm@12.2.3: {}","snapshots: {}")):
            r=report("pnpm-lock.yaml",bad,m)
            self.assertEqual(r["tools"],[])
            self.assertNotIn("secret.example",json.dumps(r))

    def test_yaml_rejects_duplicate_anchors_tags_and_extra_documents(self):
        m={"devDependencies":{"npm":"~12.2.0"}}
        for bad in (PROJECT+"\npackages: {}\n",
                    PROJECT.replace("hasBin: true","hasBin: &a true"),
                    PROJECT.replace("hasBin: true","hasBin: !!python/object/apply:os.system ['touch NEVER_EXECUTE']"),
                    "---\n"+BOOT+"---\n"+PROJECT+"---\n"+PROJECT,
                    PROJECT.replace("hasBin: true","hasBin: *missing")):
            r=report("pnpm-lock.yaml",bad,m)
            self.assertEqual(r["sources"][-1]["status"],"skipped-invalid-or-unreadable")
            self.assertEqual(r["tools"],[])
            self.assertNotIn("NEVER_EXECUTE",json.dumps(r))

    def test_yarn_direct_locator_and_grouped_descriptors(self):
        m={"name":"sample","devDependencies":{"pnpm":"~12.30.0"}}
        r=report("yarn.lock",YARN,m)
        self.assertEqual(rows(r)["pnpm"]["locked_presets"],["pnpm-12.30.1"])
        self.assertEqual(r["suggested_presets"],[])
        self.assertEqual(rows(report("yarn.lock",YARN.replace("version: 10","version: 8"),m))["pnpm"]["locked_versions"],["12.30.1"])

    def test_yarn_stale_root_alias_missing_checksum_and_duplicate(self):
        m={"name":"sample","devDependencies":{"pnpm":"~12.30.0"}}
        for bad in (YARN.replace("sample@workspace:.","other@workspace:."),
                    YARN.replace('pnpm: "npm:~12.30.0"','pnpm: "npm:^11.0.0"'),
                    YARN.replace("resolution: \"pnpm@npm:12.30.1\"","resolution: \"other@npm:12.30.1\""),
                    YARN.replace("checksum: "+CHECKSUM,"checksum: absent"),
                    YARN.replace("pnpm: pnpm","fake: pnpm"),
                    YARN+'\n"pnpm@npm:~12.30.0": {}\n'):
            result=report("yarn.lock",bad,m)
            self.assertEqual(result["tools"],[])
        self.assertEqual(report("yarn.lock",YARN,{"name":"sample","dependencies":{"pnpm":"npm:other@12.30.1"}})["tools"],[])

    def test_scoped_yarn_package_identity_maps_only_to_known_cli(self):
        m={"name":"sample","dependencies":{"@yarnpkg/cli-dist":"4.19.0"}}
        lock=YARN.replace('pnpm: "npm:~12.30.0"','"@yarnpkg/cli-dist": "npm:4.19.0"').replace(
            'pnpm@npm:~12.30.0, pnpm@npm:^12.0.0','@yarnpkg/cli-dist@npm:4.19.0').replace(
            '12.30.1','4.19.0').replace('pnpm@npm:4.19.0','@yarnpkg/cli-dist@npm:4.19.0').replace('pnpm: pnpm','yarn: bin/yarn.js')
        self.assertEqual(rows(report("yarn.lock",lock,m))["yarn"]["locked_presets"],["yarn-4.19.0"])
