"""Versioned system CLI schemas and explicit dispatch boundaries."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from docflags import command_records, source_lint
from docflags_discovery import discover
from docflags_onboarding import merge_presets
from docflags_presets import load_preset

ROOT=Path(__file__).resolve().parents[1]


def fenced(*rows,language="bash"):
    return "```"+language+"\n"+"\n".join(rows)+"\n```\n"


class BashCatalogTests(unittest.TestCase):
    def setUp(self):
        self.specs=load_preset("bash-5.2.37")

    def test_exact_inventory_payload_and_scope(self):
        self.assertEqual(len(self.specs),10)
        self.assertEqual(sum(map(len,self.specs.values())),46)
        states=[]
        f,n=source_lint(fenced("cd -P directory","export NAME=value",
                              ". script --not-an-option","command -p executable --child-option",
                              "cd -z","pwd --invented","read -p prompt variable",
                              "cd --help --unknown"),self.specs,shell_mode="structured",
                        strict_options=True,on_check_status=lambda _,state:states.append(state))
        self.assertEqual(n,8)
        self.assertEqual([x["flag"] for x in f],["-z","--invented"])
        self.assertEqual(states.count("positional-payload-boundary"),5)
        self.assertEqual(states[-1],"early-exit-option")
        for lang in ("powershell","cmd","zsh","fish"):
            self.assertEqual(source_lint(fenced("type --invented",language=lang),
                                         self.specs,shell_mode="structured"),([],0))

    def test_native_help_and_unknown_option_diagnostics(self):
        bash=Path("/usr/bin/bash")
        if not bash.is_file():
            self.skipTest("native Bash unavailable")
        version=subprocess.check_output([str(bash),"--version"],text=True,timeout=5).splitlines()[0]
        if "version 5.2.37(" not in version:
            self.skipTest("exact Bash version unavailable")
        with tempfile.TemporaryDirectory() as d:
            env={"LC_ALL":"C","PATH":"/usr/bin:/bin","HOME":d,"BASH_ENV":"/dev/null"}
            for (name,) in self.specs:
                with self.subTest(name=name):
                    # Only fixed builtin help and an invented option; no
                    # sourced files, user input, or executable payload.
                    help_run=subprocess.run([str(bash),"--noprofile","--norc","-c",name+" --help"],
                                            cwd=d,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=5)
                    self.assertEqual(help_run.returncode,2)
                    self.assertTrue(help_run.stdout.startswith((name+":").encode()))
                    unknown=subprocess.run([str(bash),"--noprofile","--norc","-c",name+" --docflags-absent"],
                                           cwd=d,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=5)
                    self.assertNotEqual(unknown.returncode,0)
                    self.assertIn(b"invalid option",unknown.stderr)

    def test_dot_builtin_detected_with_exact_preset(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/"README.md").write_text(fenced(". script --payload"))
            r=discover(p,presets=["bash-5.2.37"],interpret=True)
            self.assertEqual(r["status_counts"],{"selected-catalog-prefix":1})
            self.assertEqual(r["interpretation"]["summary"]["parser:positional-payload-boundary"],1)
            self.assertEqual(r["interpretation"]["definitions"][0]["command"],".")


class DpkgCatalogTests(unittest.TestCase):
    def setUp(self):
        self.specs=load_preset("dpkg-1.22.22")

    def test_native_root_and_delegated_boundaries(self):
        self.assertEqual(len(self.specs),3)
        self.assertEqual(sum(map(len,self.specs.values())),258)
        states=[]
        f,n=source_lint(fenced("dpkg -i package.deb","dpkg --force-statoverride-remove -i package.deb",
                              "dpkg --invented","dpkg --force-something","dpkg --contents archive --invented",
                              "dpkg-deb --compression-level 3 --build directory",
                              "dpkg-query --showformat=format --show package",
                              "dpkg --version --invented"),self.specs,shell_mode="structured",
                        strict_options=True,on_check_status=lambda _,state:states.append(state))
        self.assertEqual(n,8)
        self.assertEqual([x["flag"] for x in f],["--invented","--invented"])
        self.assertIn("delegated-or-dynamic-option-unresolved",states)
        self.assertIn("conditional-option-unverified",states)
        self.assertEqual(states[-1],"unknown-option")

    def test_native_help_and_diagnostic_without_an_action(self):
        with tempfile.TemporaryDirectory() as d:
            env={"LC_ALL":"C","PATH":"/usr/bin:/bin","HOME":d}
            for (name,) in self.specs:
                binary=Path("/usr/bin")/name
                if not binary.is_file():
                    self.skipTest("native dpkg suite unavailable")
                version=subprocess.check_output([str(binary),"--version"],env=env,text=True,timeout=5).splitlines()[0]
                if "version 1.22.22 " not in version:
                    self.skipTest("exact native dpkg version unavailable")
                help_run=subprocess.run([str(binary),"--help"],cwd=d,env=env,stdin=subprocess.DEVNULL,
                                         capture_output=True,timeout=5)
                self.assertEqual(help_run.returncode,0)
                bad=subprocess.run([str(binary),"--docflags-absent"],cwd=d,env=env,stdin=subprocess.DEVNULL,
                                    capture_output=True,timeout=5)
                self.assertNotEqual(bad.returncode,0)
                self.assertIn(b"unknown option --docflags-absent",bad.stderr)


class KustomizeCatalogTests(unittest.TestCase):
    def setUp(self):
        self.specs=load_preset("kustomize-5.4.2")

    def test_all_leaves_match_native_help_inventory(self):
        proof=json.loads((ROOT/"fixtures/presets/kustomize-542-provenance.json").read_text())
        self.assertEqual(len(self.specs),42)
        self.assertEqual(sum(map(len,self.specs.values())),252)
        self.assertEqual({" ".join(k) for k in self.specs},set(proof["commands"]))
        self.assertTrue(all(x["unknown_flag_rejected"] for x in proof["commands"].values()))
        self.assertEqual(proof["archive_sha256"],"881c6e9007c7ea2b9ecc214d13f4cdd1f837635dcf4db49ce4479898f7d911a3")

    def test_verified_global_routing_and_home_path(self):
        states=[]
        f,n=source_lint(fenced("kustomize --stack-trace build --output output.yaml .",
                              "kustomize build --outputt output.yaml .",
                              "kustomize build ~/someApp/overlays/production"),self.specs,
                        shell_mode="structured",strict_options=True,
                        on_check_status=lambda _,state:states.append(state))
        self.assertEqual(n,3)
        self.assertEqual([x["flag"] for x in f],["--outputt"])
        self.assertEqual(f[0]["suggestion"],"--output")
        self.assertEqual(states[-1],"opaque-argument")
