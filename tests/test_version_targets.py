import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from docflags_version_targets import scan_documents, Targets

ROOT=Path(__file__).parent.parent


class VersionTargetTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)

    def put(self,name,text):
        path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text,encoding="utf-8");return path

    def test_explicit_multiversion_regions_never_use_build_tool_as_doc_target(self):
        self.put("package.json",'{"packageManager":"pnpm@12.30.1"}')
        self.put("README.md",'''```bash
pnpm add PRIVATE_PAYLOAD
```
<!-- docflags:target pnpm=11.25.0 gh=2.46.0 -->
```bash
pnpm add package
 gh pr list
```
<!-- docflags:target pnpm=12.30.1 gh=2.108.0 -->
```bash
pnpm update --long
 gh pr list --limit 3
```
<!-- docflags:target pnpm=12.18.0 -->
```bash
pnpm add package
```
''')
        r=scan_documents(self.root)
        records={row["lines"][0]:row for row in r["documents"]}
        self.assertEqual(records[2]["target"]["status"],"no-document-target")
        self.assertIsNone(records[2]["target"]["preset"])
        self.assertEqual(records[2]["project_context"]["candidate_preset"],"pnpm-12.30.1")
        self.assertEqual(records[6]["target"]["preset"],"pnpm-11.25.0")
        self.assertEqual(records[6]["target"]["source"],{"kind":"document-directive","file":"README.md","line":4})
        self.assertEqual(records[7]["target"]["preset"],"gh-2.46.0")
        self.assertEqual(records[11]["target"]["preset"],"pnpm-12.30.1")
        self.assertEqual(records[12]["target"]["preset"],"gh-2.108.0")
        self.assertEqual(records[16]["target"]["status"],"target-catalog-unavailable")
        self.assertEqual(records[16]["target"]["versions"],["12.18.0"])
        self.assertIsNone(records[16]["target"]["preset"])
        self.assertNotIn("PRIVATE_PAYLOAD",json.dumps(r))
        self.assertEqual(r["target_status_counts"],{"exact-document-target":4,"no-document-target":1,"target-catalog-unavailable":1})

    def test_directives_inside_fences_raw_html_quotes_lists_and_comments_are_ignored(self):
        self.put("README.md",'''<!-- docflags:target gh=2.46.0 -->
```text
<!-- docflags:target gh=2.108.0 -->
```
<pre>
<!-- docflags:target gh=2.108.0 -->
</pre>
<!--
<!-- docflags:target gh=2.108.0 -->
> <!-- docflags:target gh=2.108.0 -->
- <!-- docflags:target gh=2.108.0 -->

    <!-- docflags:target gh=2.108.0 -->

```bash
gh pr list
```
''')
        r=scan_documents(self.root)
        self.assertEqual(r["summary"]["directive_count"],1)
        self.assertEqual(r["documents"][0]["target"]["preset"],"gh-2.46.0")
        # Non-Markdown formats have no directive grammar yet.
        self.put("guide.rst","<!-- docflags:target gh=2.108.0 -->\n\n.. code-block:: bash\n\n   gh pr list\n")
        r=scan_documents(self.root)
        rst=next(row for row in r["documents"] if row["file"]=="guide.rst")
        self.assertEqual(rst["target"]["status"],"no-document-target")

    def test_invalid_conflicting_unknown_and_recovery_are_fail_closed(self):
        self.put("README.md",'''<!-- docflags:target gh=2.46.0 helm=3.17.3 -->
```bash
gh pr list
```
<!-- docflags:target gh=2.108.0 gh=2.46.0 -->
```sh
gh pr list
helm list
```
<!-- docflags:target gh=PRIVATE_VERSION_OR_SECRET -->
```sh
gh pr list
```
<!-- docflags:target gh=2.46.0 malformed-secret -->
```sh
gh pr list
helm list
```
<!-- docflags:target gh=2.108.0 -->
```sh
gh pr list
helm list
```
''')
        r=scan_documents(self.root);rows={line:x["target"] for x in r["documents"] for line in x["lines"]}
        self.assertEqual(rows[7]["status"],"conflicting-document-targets")
        self.assertEqual(rows[8]["preset"],"helm-3.17.3")
        self.assertEqual(rows[12]["status"],"unresolved-document-target")
        self.assertEqual(rows[16]["status"],"malformed-target-context")
        self.assertEqual(rows[17]["status"],"malformed-target-context")
        self.assertEqual(rows[21]["preset"],"gh-2.108.0")
        self.assertEqual(rows[22]["status"],"malformed-target-context")
        self.assertNotIn("PRIVATE_VERSION_OR_SECRET",json.dumps(r));self.assertNotIn("malformed-secret",json.dumps(r))

    def test_nearest_project_context_is_not_implicit_authority(self):
        self.put(".tool-versions","pnpm 11.25.0\n")
        self.put("package/README.md","```bash\npnpm update\n```\n")
        self.put("package/package.json",'{"packageManager":"pnpm@12.30.1"}')
        self.put("other/README.md","```bash\npnpm update\n```\n")
        self.put("other/package.json",'{"packageManager":"pnpm@12.30.1","volta":{"pnpm":"11.25.0"}}')
        self.put("docs/README.md","```bash\npnpm update\n```\n")
        rows={row["file"]:row for row in scan_documents(self.root)["documents"]}
        self.assertEqual(rows["package/README.md"]["project_context"]["candidate_preset"],"pnpm-12.30.1")
        self.assertEqual(rows["package/README.md"]["project_context"]["evidence"][0]["file"],"package/package.json")
        self.assertEqual(rows["docs/README.md"]["project_context"]["candidate_preset"],"pnpm-11.25.0")
        self.assertEqual(rows["other/README.md"]["project_context"]["status"],"conflicting-versions")
        self.assertIsNone(rows["other/README.md"]["project_context"]["candidate_preset"])
        self.assertTrue(all(row["target"]["preset"] is None for row in rows.values()))

    def test_shared_executable_family_abstains_when_prefix_unresolved(self):
        self.put("README.md",'''<!-- docflags:target docker=27.5.1 compose=2.39.4 buildx=0.20.1 -->
```sh
docker compose ps
docker run example-image
docker --context PRIVATE_CONTEXT compose ps
```
''')
        rows={line:r for r in scan_documents(self.root)["documents"] for line in r["lines"]}
        self.assertEqual(rows[3]["target"]["preset"],"compose-2.39.4")
        self.assertEqual(rows[4]["target"]["preset"],"docker-27.5.1")
        self.assertEqual(rows[5]["target"]["status"],"ambiguous-command-family")
        self.assertEqual(rows[5]["families"],["buildx","compose","docker"])
        self.assertIsNone(rows[5]["target"]["preset"])
        self.assertNotIn("PRIVATE_CONTEXT",json.dumps(rows))

    def test_pinned_package_bin_provenance_matches_allowlist(self):
        from docflags_version_targets import PINNED_PACKAGE_PRESETS
        from docflags_suggest import EXACT_PRESETS
        evidence=json.loads((ROOT/"fixtures/benchmark/pinned-npm-invocation-evidence.json").read_text())
        self.assertEqual({(x["package"],x["version"]):x["catalog"] for x in evidence["packages"]},PINNED_PACKAGE_PRESETS)
        for row in evidence["packages"]:
            self.assertIn(row["package"],row["bin"])
            self.assertEqual(EXACT_PRESETS[row["package"]][row["version"]],row["catalog"])
            self.assertTrue(row["dist_integrity"].startswith("sha512-"))
        native=next(x for x in evidence["packages"] if x["version"]=="12.30.1")
        self.assertEqual(native["native_optional_dependency"],{"@pnpm/exe.linux-x64":"12.30.1"})

    def test_code_fence_target_overrides_only_its_scope_and_expires(self):
        self.put("README.md",'''<!-- docflags:target gh=2.46.0 helm=3.17.3 -->
```bash docflags-target=gh@2.108.0
gh pr list
helm list
```
```bash
gh pr list
```
```bash docflags-target=gh@unknown
gh pr list
```
```bash docflags-target=invalid
helm list
```
> ```bash docflags-target=gh@2.108.0
> gh pr list
> ```
```text docflags-target=gh@2.108.0
$ gh pr list
```
```bash
gh pr list
```
''')
        r=scan_documents(self.root)
        rows={line:x["target"] for x in r["documents"] for line in x["lines"]}
        self.assertEqual(rows[3]["preset"],"gh-2.108.0")
        self.assertEqual(rows[3]["source"],{"kind":"code-fence-target","file":"README.md","line":2})
        self.assertEqual(rows[4]["preset"],"helm-3.17.3")
        self.assertEqual(rows[7]["preset"],"gh-2.46.0")
        self.assertEqual(rows[10]["status"],"unresolved-document-target")
        self.assertEqual(rows[13]["status"],"malformed-target-context")
        self.assertEqual(rows[16]["preset"],"gh-2.46.0")
        self.assertEqual(rows[19]["preset"],"gh-2.46.0")
        self.assertEqual(r["summary"]["directive_count"],4)
        self.assertEqual(sum(row["occurrences"] for row in r["documents"] if row["target"]["preset"]=="gh-2.46.0"),4)

    def test_bounds_and_cli_opt_in(self):
        self.put("README.md","<!-- docflags:target gh=2.108.0 -->\n```bash\ngh pr list\n```\n")
        self.put("another.md","```bash\ngh repo list\n```\n")
        self.put("docs/a.md","```bash\ngh repo list\n```\n")
        r=scan_documents(self.root,exclusions=["another.md","docs/*"])
        self.assertEqual(r["summary"]["documents_read"],1)
        with patch("docflags_version_targets.MAX_DOCUMENTS",1):
            self.assertTrue(scan_documents(self.root)["partial"])
        with patch("docflags_version_targets.MAX_CONTEXT_DIRS",0):
            self.assertTrue(scan_documents(self.root)["partial"])
        t=Targets("README.md")
        with patch("docflags_version_targets.MAX_DIRECTIVES",1):
            t.record(1,"<!-- docflags:target gh=2.108.0 -->")
            t.record(2,"<!-- docflags:target gh=2.46.0 -->")
            self.assertEqual(t.state("gh")["status"],"document-directive-limit")
        args=[sys.executable,str(ROOT/"docflags.py"),"suggest-presets","--root",str(self.root),"--format","json"]
        p=subprocess.run(args,capture_output=True,text=True,check=True)
        self.assertNotIn("document_versions",json.loads(p.stdout))
        p=subprocess.run([*args,"--documents"],capture_output=True,text=True,check=True)
        self.assertIn("document_versions",json.loads(p.stdout))


if __name__=="__main__":unittest.main()
