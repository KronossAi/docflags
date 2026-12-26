"""Audit explicitly scoped locked npm shims, not the environment's PATH."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from docflags_discovery import discover,discover_projects,detection_exit
from docflags_suggest import suggest_from_metadata


def npm_data(version="12.30.1"):
    manifest={"name":"sample","version":"1.0.0","packageManager":"npm@12.2.3",
              "volta":{"pnpm":"11.25.0"},"devDependencies":{"pnpm":"^12.0.0"}}
    lock={"lockfileVersion":3,"packages":{"":dict(manifest),
        "node_modules/pnpm":{"version":version,"resolved":f"https://registry.npmjs.org/pnpm/-/pnpm-{version}.tgz",
                              "integrity":"sha512-"+"A"*88,"bin":{"pnpm":"pnpm"}}}}
    return manifest,lock


class LockedLocalInvocation(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.manifest,self.lock=npm_data()
        self.put("package.json",json.dumps(self.manifest));self.put("package-lock.json",json.dumps(self.lock))

    def put(self,name,text):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)

    def test_isolated_local_and_global_versions(self):
        self.put("README.md","~~~sh\n./node_modules/.bin/pnpm update --long\npnpm update --long\nnode_modules/.bin/pnpm update --invented\n~~~")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"locked-local-invocation-resolved":2,"selected-catalog-prefix":1})
        local=[x for x in r["commands"] if x["status"]=="locked-local-invocation-resolved"]
        self.assertTrue(all(x["version_target"]["preset"]=="pnpm-12.30.1" for x in local))
        self.assertTrue(all(x["version_target"]["source"]["runtime_verified"] is False for x in local))
        self.assertEqual([(x["flag"],x.get("preset"),x["line"]) for x in r["interpretation"]["findings"]],
                         [("--long",None,3),("--invented","pnpm-12.30.1",4)])
        self.assertEqual(detection_exit(r),1)

    def test_duplicate_bin_and_other_lock_abstain(self):
        self.put("README.md","~~~sh\n./node_modules/.bin/pnpm update --long\n~~~")
        for extra in ({"bin":{"pnpm":"fake.js"}},{"link":True},{"bin":"whatever","name":"pnpm"}):
            lock=copy.deepcopy(self.lock);lock["packages"]["node_modules/other"]=extra
            self.put("package-lock.json",json.dumps(lock))
            r=discover(self.root,interpret=True)
            self.assertEqual(r["status_counts"],{"document-target-unresolved":1})
            self.assertEqual(r["interpretation"]["findings"],[])
        substituted=copy.deepcopy(self.lock)
        substituted["packages"]["node_modules/pnpm"]["bin"]["pnpm"]="../../unrelated"
        self.put("package-lock.json",json.dumps(substituted))
        self.assertEqual(discover(self.root,interpret=True)["status_counts"],{"document-target-unresolved":1})
        self.put("package-lock.json",json.dumps(self.lock))
        self.put("pnpm-lock.yaml","lockfileVersion: '9.0'\nimporters: {.: {}}\n")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-conflict":1})

    def test_context_abstention_and_conflict(self):
        self.put("README.md","~~~sh\ncd other\n./node_modules/.bin/pnpm update --long\n~~~")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"]["document-target-unsupported-context"],1)
        self.put("README.md","~~~sh\nsudo ./node_modules/.bin/pnpm update --long\n~~~")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-unsupported-context":1})
        self.put("README.md","<!-- docflags:target pnpm=11.25.0 -->\n~~~sh\n./node_modules/.bin/pnpm update --long\n~~~")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-conflict":1})
        self.assertEqual(r["interpretation"]["findings"],[])
        self.put("README.md","~~~sh\n./node_modules/.bin/pnpm update --long\n~~~")
        r=discover(self.root,presets=["pnpm-11.25.0"],interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-conflict":1})

    def test_nested_scope_no_inheritance_and_no_install_needed(self):
        self.put("docs/README.md","~~~sh\n./node_modules/.bin/pnpm update --long\n~~~")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-unsupported-context":1})
        m,l=npm_data()
        self.put("child/package.json",json.dumps(m));self.put("child/package-lock.json",json.dumps(l))
        self.put("child/README.md","~~~sh\n./node_modules/.bin/pnpm update --long\n~~~")
        project=discover_projects(self.root)
        results={p["project_root"]:p["report"] for p in project["projects"]}
        self.assertEqual(results["child"]["status_counts"],{"locked-local-invocation-resolved":1})
        self.assertEqual(detection_exit(results["child"]),0)
        self.assertFalse((self.root/"child/node_modules").exists())


class ClassicYarn(unittest.TestCase):
    def test_direct_classic_descriptor_context(self):
        manifest={"name":"sample","devDependencies":{"pnpm":"11.25.0"}}
        lock='''# THIS IS AN AUTOGENERATED FILE. DO NOT EDIT THIS FILE DIRECTLY.
# yarn lockfile v1

pnpm@11.25.0, pnpm@^11.0.0:
  version "11.25.0"
  resolved "https://registry.yarnpkg.com/pnpm/-/pnpm-11.25.0.tgz#aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  integrity sha512-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA==
  dependencies:
    foo "^1.0.0"
'''
        def report(text):return suggest_from_metadata({"package.json":json.dumps(manifest),"yarn.lock":text})
        result=report(lock)
        self.assertEqual(result["tools"][0]["locked_presets"],["pnpm-11.25.0"])
        self.assertEqual(result["suggested_presets"],[])
        for bad in (lock.replace("registry.yarnpkg.com","secret.example"),
                    lock.replace("pnpm@11.25.0, pnpm@^11.0.0","pnpm@^11.0.0"),
                    lock.replace('version "11.25.0"','version "11.25.1"'),
                    lock+'\npnpm@11.25.0:\n  version "11.25.0"\n'):
            self.assertEqual(report(bad)["tools"],[])
