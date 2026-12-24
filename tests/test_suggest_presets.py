"""Static project evidence, exact version suggestions and bounded path safety."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docflags_presets import PRESETS
from docflags_suggest import scan, MAX_BYTES


ROOT=Path(__file__).resolve().parents[1]


def by_family(report):
    return {row["family"]:row for row in report["tools"]}


class SuggestPresets(unittest.TestCase):
    def test_exact_preset_inventory_and_kubectl_patch_precision(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            for preset in PRESETS:
                family,version=preset.rsplit("-",1)
                if preset=="kubectl-1.35":
                    version="v1.35.0"
                (root/".tool-versions").write_text(f"{family} {version}\n")
                report=scan(root)
                self.assertEqual(report["suggested_presets"],[preset],preset)
                self.assertEqual(report["tools"][0]["command_count"],len(PRESETS[preset]["commands"]))
            (root/".tool-versions").write_text("kubectl 1.35\n")
            self.assertEqual(scan(root)["suggested_presets"],[])
            (root/".tool-versions").write_text("kubectl 1.35.1\n")
            self.assertEqual(by_family(scan(root))["kubectl"]["status"],"catalog-unavailable")

    def test_real_format_fields_keep_declared_versions_separate_from_runtime(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            package={"packageManager":"pnpm@12.30.1+sha224."+"a"*56,
                     "devEngines":{"packageManager":{"name":"pnpm","version":"12.30.1"}},
                     "volta":{"npm":"12.2.3"},"engines":{"pnpm":">=12","yarn":"4.19.0"},
                     "scripts":{"install":"touch never-execute"}}
            (root/"package.json").write_text(json.dumps(package))
            (root/".tool-versions").write_text("aws-cli 2.44.8\ngithub-cli 2.108.0\n"
                                                  "docker-compose 2.39.4\nnodejs 22.0.0\n")
            (root/"go.mod").write_text("module sample\n\ngo 1.25\ntoolchain go1.27.5\n")
            (root/".terraform-version").write_text("1.11.4\n")
            (root/"requirements.txt").write_text("pip==26.3 # build pin\nuv==0.13.15\npip-tools==1.0\n"
                                                   "awscli==1.46.3\n-r hidden.txt\n")
            (root/"hidden.txt").write_text("ansible-core==2.21.7\n")
            (root/".docflags.json").write_text('{"schema":"docflags-project/v1","presets":["pnpm-11.25.0"]}')
            report=scan(root);tools=by_family(report)
            self.assertEqual(report["suggested_presets"],sorted(["pnpm-12.30.1","npm-12.2.3","gh-2.108.0",
                            "compose-2.39.4","go-1.27.5","terraform-1.11.4","pip-26.3","uv-0.13.15"]))
            self.assertTrue(tools["pnpm"]["configured_version_mismatch"])
            self.assertEqual(tools["awscli"]["status"],"conflicting-versions")
            self.assertEqual(tools["yarn"]["status"],"constraint-only")
            self.assertNotIn("ansible-core",tools)
            self.assertNotIn("sha224",json.dumps(report))
            self.assertFalse((root/"never-execute").exists())

    def test_ranges_conflicts_and_unresolved_versions_never_guess(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            (root/"package.json").write_text('{"packageManager":"pnpm@12.30.1","volta":{"pnpm":"11.25.0"}}')
            (root/".tool-versions").write_text("git system\nhelm 3.17.3 system\nuv 0.13.16\n"
                                                  "cargo ref:main\n")
            (root/"requirements-dev.txt").write_text("pip>=25\nawscli==1.46.3 ; python_version > '3.10'\n")
            (root/"go.mod").write_text("go 1.28\ntoolchain go1.27.5\n")
            report=scan(root);tools=by_family(report)
            self.assertEqual(report["suggested_presets"],[])
            self.assertEqual(tools["pnpm"]["status"],"conflicting-versions")
            self.assertEqual(tools["go"]["status"],"conflicting-versions")
            self.assertEqual(tools["uv"]["status"],"catalog-unavailable")
            for family in ("git","helm","cargo","pip","awscli"):
                self.assertEqual(tools[family]["status"],"unresolved-version")

    def test_no_follow_symlinks_no_secret_values_no_partial_bad_file(self):
        with tempfile.TemporaryDirectory() as work:
            outer=Path(work);root=outer/"repo";root.mkdir()
            outside=outer/"secret.json";outside.write_text('{"packageManager":"pnpm@12.30.1","secret":"DO_NOT_EXPOSE"}')
            try:
                (root/"package.json").symlink_to(outside)
            except OSError:
                self.skipTest("symlinks unavailable")
            (root/".tool-versions").write_text("git 2.56.1\n")
            (root/"requirements.txt").write_text("uv==0.13.15\n"+"#x"*MAX_BYTES)
            (root/"requirements-dev.txt").write_text("pip==26.3\n"*129)
            (root/"requirements-ci.txt").write_text("awscli @ https://secret.example/KEY\n")
            (root/".docflags.json").write_text('{"duplicate":"TOPSECRET","duplicate":1}')
            report=scan(root)
            self.assertEqual(report["suggested_presets"],["git-2.56.1"])
            self.assertEqual(by_family(report)["awscli"]["status"],"unresolved-version")
            sources={x["file"]:x["status"] for x in report["sources"]}
            self.assertEqual(sources["package.json"],"skipped-symlink")
            for file in ("requirements.txt","requirements-dev.txt",".docflags.json"):
                self.assertEqual(sources[file],"skipped-invalid-or-unreadable")
            for secret in ("DO_NOT_EXPOSE","secret.example","TOPSECRET","KEY"):
                self.assertNotIn(secret,json.dumps(report))

    def test_real_metadata_smoke_evidence(self):
        proof=json.loads((ROOT/"fixtures/benchmark/preset-suggestions-smoke.json").read_text())
        rows={row["repo"]:row for row in proof["sources"]}
        self.assertEqual(rows["vitejs/vite"]["suggested_presets"],["pnpm-12.30.1"])
        self.assertEqual(rows["pnpm/pnpm.io"]["tools"][0]["status"],"catalog-unavailable")
        self.assertEqual(rows["golang/website"]["tools"][0]["status"],"constraint-only")
        self.assertEqual(rows["astral-sh/uv"]["status"],"retrieval-failed")

    def test_cli_no_writes_and_plain_text_and_invalid_root(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            (root/".tool-versions").write_text("pnpm 12.30.1\n")
            command=[sys.executable,str(ROOT/"docflags.py"),"suggest-presets","--root",work]
            run=subprocess.run([*command,"--format","json"],capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stderr)
            report=json.loads(run.stdout);self.assertEqual(report["suggested_presets"],["pnpm-12.30.1"])
            text=subprocess.run(command,capture_output=True,text=True)
            self.assertEqual(text.returncode,0,text.stderr)
            self.assertIn("Review before use: --preset pnpm-12.30.1",text.stdout)
            self.assertEqual(sorted(x.name for x in root.iterdir()),[".tool-versions"])
            bad=subprocess.run([sys.executable,str(ROOT/"docflags.py"),"suggest-presets","--root",str(root/"missing")],capture_output=True,text=True)
            self.assertEqual(bad.returncode,2)
            self.assertNotIn(str(root),bad.stderr)


if __name__=="__main__":
    unittest.main()
