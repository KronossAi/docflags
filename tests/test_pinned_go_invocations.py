"""Versioned Go main-package routing never compiles or runs source."""
import json
from pathlib import Path
import tempfile
import unittest

from docflags_discovery import discover
from docflags_suggest import EXACT_PRESETS
from docflags_target_audit import audit_targets
from docflags_version_targets import GO_PACKAGE_ROOTS, literal_package_invocation, scan_documents

ROOT=Path(__file__).resolve().parents[1]
INVOCATIONS=[
    ("sigs.k8s.io/kind@v0.33.0","kind-0.33.0","create cluster"),
    ("helm.sh/helm/v3/cmd/helm@v3.17.2","helm-3.17.2","install release chart"),
    ("helm.sh/helm/v3/cmd/helm@v3.17.3","helm-3.17.3","list"),
    ("sigs.k8s.io/kustomize/kustomize/v5@v5.4.2","kustomize-5.4.2","build ."),
    ("github.com/go-task/task/v3/cmd/task@v3.55.0","task-3.55.0",""),
    ("github.com/cli/cli/v2/cmd/gh@v2.46.0","gh-2.46.0","pr list"),
    ("github.com/cli/cli/v2/cmd/gh@v2.108.0","gh-2.108.0","repo list"),
]


class PinnedGoInvocations(unittest.TestCase):
    def test_archives_and_main_package_identity(self):
        proof=json.loads((ROOT/"fixtures/benchmark/pinned-go-invocation-evidence.json").read_text())
        self.assertEqual({(p["package_path"],p["version"][1:]) for p in proof["packages"]},
                         {(path,v) for path,(_,versions) in GO_PACKAGE_ROOTS.items() for v in versions})
        for row in proof["packages"]:
            family,_=GO_PACKAGE_ROOTS[row["package_path"]]
            self.assertEqual(row["executable"],family)
            self.assertIn(row["version"][1:],EXACT_PRESETS[family])
            self.assertTrue(row["module_checksum"].startswith("h1:"))
            self.assertTrue(row["go_mod_checksum"].startswith("h1:"))
            self.assertEqual(len(row["zip_sha256"]),64)
            self.assertEqual(len(row["main_blob"]),40)
            self.assertEqual(len(row["go_mod_blob"]),40)

    def test_only_exact_tag_and_main_import_path(self):
        for spec,preset,args in INVOCATIONS:
            with self.subTest(spec=spec):
                child=args.split()+["--invented"]
                result=literal_package_invocation(["go","run",spec,*child])
                self.assertEqual(result[2:5],(preset,"exact-invocation-target","go run"))
                self.assertEqual(result[5],[preset.rsplit("-",1)[0],*child])
        known="sigs.k8s.io/kind"
        for version in ("latest","PRIVATE_TAG","v0.33","0.33.0","v00.33.0","v0.33.0-beta.1","v0.33.0+build","master"):
            result=literal_package_invocation(["go","run",f"{known}@{version}","--invented"])
            self.assertEqual(result[2:4],(None,"unresolved-invocation-target"))
            self.assertNotIn("PRIVATE_TAG",repr(result))
        result=literal_package_invocation(["go","run",f"{known}@v99.1.0"])
        self.assertEqual(result[2:4],(None,"target-catalog-unavailable"))
        for argv in (["go","run","./cmd/tool"],["go","run","tool.go"],
                     ["go","install",f"{known}@v0.33.0"],["go","run","-race",f"{known}@v0.33.0"],
                     ["go","run","github.com/kubernetes-sigs/kind@v0.33.0"],
                     ["go","run","helm.sh/helm/v3@v3.17.3"],
                     ["go","run",f"https://{known}@v0.33.0"],
                     ["go","run",f"{known}/...@v0.33.0"]):
            self.assertIsNone(literal_package_invocation(argv))

    def test_detection_and_target_audit_in_multiple_versions(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            lines=[f"go run {spec} {args} --invented".replace("  "," ") for spec,_,args in INVOCATIONS]
            (root/"README.md").write_text("~~~sh\n"+"\n".join(lines)+"\n~~~")
            candidates=discover(root,interpret=True)
            self.assertEqual(candidates["status_counts"],{"literal-invocation-version-resolved":7})
            expected=[(i,preset,"--invented") for i,(_,preset,_) in enumerate(INVOCATIONS,2)]
            for report in (candidates["interpretation"],audit_targets(root)):
                self.assertEqual([(x["line"],x["preset"],x["flag"]) for x in report["findings"]],expected)
            self.assertTrue(all(x["version_target"]["source"]["runtime_verified"] is False for x in candidates["commands"]))
            versions=scan_documents(root)
            self.assertEqual(versions["target_status_counts"],{"exact-invocation-target":7})

    def test_conflicts_never_fall_back_to_other_versions(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work); path=root/"README.md"
            command="go run helm.sh/helm/v3/cmd/helm@v3.17.3 list --invented"
            path.write_text("<!-- docflags:target helm=3.17.2 -->\n~~~sh\n"+command+"\n~~~")
            self.assertEqual(discover(root,interpret=True)["status_counts"],{"document-target-conflict":1})
            self.assertEqual(audit_targets(root)["summary"]["checked"],0)
            path.write_text("~~~sh\n"+command+"\n~~~")
            self.assertEqual(discover(root,presets=["helm-3.17.2"],interpret=True)["status_counts"],{"document-target-conflict":1})
            path.write_text("~~~sh\n"+command.replace("v3.17.3","latest")+"\n~~~")
            self.assertEqual(discover(root,presets=["helm-3.17.2"],interpret=True)["status_counts"],{"document-target-unresolved":1})
            self.assertEqual(audit_targets(root)["summary"]["checked"],0)
