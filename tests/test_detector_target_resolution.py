"""Per-record version evidence is isolated from root defaults and sources."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import sys

from docflags_discovery import discover, discover_projects, detection_exit
from docflags import command_records, compile_scan
from docflags_onboarding import merge_presets
from docflags_presets import load_preset

ROOT=Path(__file__).resolve().parents[1]


class DetectorTargetResolutionTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def put(self,name,value):
        target=self.root/name;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(value,encoding="utf-8")

    def test_isolated_document_and_fence_versions(self):
        self.put("package.json",'{"packageManager":"pnpm@12.30.1"}')
        self.put("README.md",'''<!-- docflags:target pnpm=11.25.0 -->
```bash
pnpm update --long
```
```bash docflags-target=pnpm@12.30.1
pnpm update --long
```
<!-- docflags:target pnpm=12.30.1 -->
```bash
pnpm update --long
```
''')
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"document-version-resolved":3})
        self.assertEqual(r["selected_presets"],["pnpm-12.30.1"])
        d=r["interpretation"]
        self.assertEqual([(x["flag"],x["preset"],x["line"]) for x in d["findings"]],[("--long","pnpm-11.25.0",3)])
        self.assertEqual({x["provenance"]["preset"] for x in d["definitions"]},{"pnpm-11.25.0","pnpm-12.30.1"})
        targets=[x["version_target"] for x in r["commands"]]
        self.assertIn("code-fence-target",{x["source"]["kind"] for x in targets})
        self.assertEqual(r["resolution_plan"]["summary"]["proven_issue_records"],1)
        self.assertEqual(detection_exit(r),1)

    def test_literal_package_wrapper_pinned(self):
        self.put("README.md",'''```sh
npx --yes pnpm@11.25.0 update --long
npm exec -- pnpm@12.30.1 update --long
npx pnpm@12.18.0 update --long
npx pnpm@PRIVATE_TAG update --long
```
''')
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-unavailable":1,"document-target-unresolved":1,"literal-invocation-version-resolved":2})
        self.assertEqual([(x["preset"],x["flag"]) for x in r["interpretation"]["findings"]],[("pnpm-11.25.0","--long")])
        self.assertNotIn("PRIVATE_TAG",json.dumps(r))
        self.assertEqual(r["resolution_plan"]["reason_counts"]["version-catalog-missing"],1)

    def test_conflicts_no_fallback_to_project_or_explicit_defaults(self):
        self.put("package.json",'{"packageManager":"pnpm@12.30.1"}')
        self.put("README.md",'''<!-- docflags:target pnpm=11.25.0 pnpm=12.30.1 -->
```sh
pnpm update --long
```
<!-- docflags:target pnpm=11.25.0 -->
```sh
npx pnpm@12.30.1 update --long
pnpm update --long
```
''')
        r=discover(self.root,presets=["pnpm-12.30.1"],interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-conflict":3})
        self.assertEqual(r["interpretation"]["findings"],[])
        self.assertEqual(detection_exit(r),2)
        self.assertEqual(r["resolution_plan"]["reason_counts"],{"version-conflict":3})

    def test_opaque_malformed_and_default_ordinary_records(self):
        self.put("package.json",'{"packageManager":"pnpm@12.30.1"}')
        self.put("README.md",'''```bash
pnpm update --long
```
<!-- docflags:target pnpm=11.25.0 -->
```bash
pnpm update "$SECRET"
```
```bash docflags-target=pnpm@unknown
pnpm update --long
```
''')
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-unsupported-context":1,"document-target-unresolved":1,"selected-catalog-prefix":1})
        self.assertEqual(r["interpretation"]["findings"],[])
        self.assertNotIn("SECRET",json.dumps(r))
        self.assertEqual(detection_exit(r),2)

    def test_shared_executable_and_shell_constraints(self):
        self.put("README.md",'''<!-- docflags:target docker=27.5.1 -->
```sh
docker image ls --help
```
<!-- docflags:target docker=27.5.1 buildx=0.39.1 -->
```sh
docker --help
```
<!-- docflags:target curl-windows=8.21.0 -->
```sh
curl.exe --help
```
''')
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"document-target-conflict":1,"document-version-resolved":1,"document-target-catalog-unmatched":1})
        self.assertEqual(r["interpretation"]["findings"],[])

    def test_target_capacity_and_plain_discovery(self):
        self.put("README.md",'''<!-- docflags:target pnpm=11.25.0 -->
```sh
pnpm update --long
```
''')
        with patch("docflags_target_resolution.MAX_TARGET_CATALOGS",0):
            r=discover(self.root,interpret=True)
        self.assertTrue(r["partial"])
        self.assertEqual(r["status_counts"],{"document-target-capacity-limit":1})
        self.assertEqual(r["interpretation"]["findings"],[])
        self.assertNotIn("document-version-resolved",discover(self.root)["status_counts"])
        cmd=[sys.executable,str(ROOT/"docflags.py"),"detect-commands","--root",str(self.root),"--format","json"]
        p=subprocess.run(cmd,text=True,capture_output=True,timeout=10)
        self.assertEqual(p.returncode,1)
        self.assertEqual(json.loads(p.stdout)["status_counts"],{"document-version-resolved":1})

    def test_raw_route_context_preserves_original_order(self):
        specs=merge_presets(["docker-27.5.1","buildx-0.39.1"],load_preset)
        plan=compile_scan(specs,"structured")
        records=list(command_records("```sh\nDOCKER_BUILDKIT=1 docker build --help\n```",specs,shell_mode="structured",
                                    scan_plan=plan,with_diagnostics=True,with_prefix_evidence=True,with_route_context=True))
        self.assertEqual(records[0][2],("docker","buildx","build"))
        self.assertEqual(list(records[0][5]["words"][:2]),["docker","build"])

    def test_unlabeled_shell_block_keeps_document_target(self):
        self.put("README.md","<!-- docflags:target ripgrep=16.0.0 -->\n\n```\n$ rg --ignore-case pattern README.md\n```\n")
        r=discover(self.root,interpret=True)
        self.assertEqual(r["status_counts"],{"document-version-resolved":1})
        self.assertEqual(r["interpretation"]["findings"],[])
        self.assertEqual(detection_exit(r),0)

    def test_project_scopes_isolated(self):
        for name,version in (("app","11.25.0"),("lib","12.30.1")):
            self.put(f"{name}/package.json","{}")
            self.put(f"{name}/README.md",f"<!-- docflags:target pnpm={version} -->\n```sh\npnpm update --long\n```\n")
        r=discover_projects(self.root)
        results={p["project_root"]:p["report"] for p in r["projects"]}
        self.assertEqual(r["status_counts"],{"document-version-resolved":2})
        self.assertEqual(len(results["app"]["interpretation"]["findings"]),1)
        self.assertEqual(len(results["lib"]["interpretation"]["findings"]),0)
