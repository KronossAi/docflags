import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from docflags_discovery import discover, project_declarations, select_presets


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)

    def put(self,name,value):
        path=self.root/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(value,encoding="utf-8")
        return path

    def test_exact_pins_project_declarations_and_safe_arguments(self):
        self.put(".tool-versions","git 2.56.1\n")
        self.put("package.json",json.dumps({"name":"project","packageManager":"pnpm@12.30.1",
                    "scripts":{"lint":"touch SHOULD_NOT_EXIST; PRIVATE_MARKER","test:unit":"node test.js"},
                    "bin":{"project-cli":"secret-target.js"}}))
        self.put("setup.cfg","[options.entry_points]\nconsole_scripts =\n  py-tool = module:main\n")
        self.put("gradlew","malicious content is never executed")
        self.put("README.md", "```bash\n"
                 "git clone --depth 1 PRIVATE_ARGUMENT\n"
                 "git completely-new-command --private-token=PRIVATE_ARGUMENT\n"
                 "gh pr list --repo PRIVATE_ARGUMENT\n"
                 "project-cli build --token=PRIVATE_ARGUMENT\n"
                 "pnpm run lint --private-token=PRIVATE_ARGUMENT\n"
                 "py-tool --help\n"
                 "./gradlew test\n"
                 "curl https://example.invalid/PRIVATE_ARGUMENT\n"
                 "echo $(touch SHOULD_NOT_EXIST)\n"
                 "```\n")
        report=discover(self.root)
        self.assertEqual(report["selected_presets"],["git-2.56.1","pnpm-12.30.1"])
        rows={(x["name"],x["status"]) for x in report["commands"]}
        self.assertIn(("git clone","selected-catalog-prefix"),rows)
        self.assertIn(("git","uncovered-in-selected-catalog"),rows)
        self.assertIn(("gh pr list","known-prefix-version-unresolved"),rows)
        self.assertIn(("project-cli","project-cli"),rows)
        self.assertIn(("pnpm run lint","project-script"),rows)
        self.assertIn(("py-tool","project-cli"),rows)
        self.assertIn(("./gradlew","project-local-file"),rows)
        self.assertIn(("curl","uncovered-executable"),rows)
        output=json.dumps(report)
        for hidden in ("PRIVATE_ARGUMENT","PRIVATE_MARKER","secret-target.js","completely-new-command","--private-token","SHOULD_NOT_EXIST"):
            self.assertNotIn(hidden,output)
        self.assertFalse((self.root/"SHOULD_NOT_EXIST").exists())
        self.assertEqual(sum(report["status_counts"].values())+sum(report["ignored_reasons"].values()),report["summary"]["records"])

    def test_declared_python_and_cargo_metadata(self):
        self.put("pyproject.toml",'[project.scripts]\nmy-app = "secret.module:function"\n[project.gui-scripts]\ngui = "gui:main"\n')
        self.put("Cargo.toml",'[package]\nname = "rust-app"\n[[bin]]\nname = "second-app"\npath = "secret.rs"\n')
        self.put("src/main.rs","unsafe source is not executed")
        declarations,sources=project_declarations(self.root)
        if sys.version_info >= (3,11):
            self.assertEqual({x["name"] for x in declarations},{"my-app","rust-app","second-app"})
            self.assertNotIn("secret",json.dumps(declarations))
        else:
            self.assertEqual({x["status"] for x in sources},{"toml-reader-unavailable"})

    def test_conflict_no_guess_and_explicit_selection(self):
        self.put(".tool-versions","git 2.56.1 2.55.0\n")
        self.put("README.md","```bash\ngit clone x\n```\n")
        report=discover(self.root)
        self.assertEqual(report["selected_presets"],[])
        self.assertEqual(report["blocked_families"],["git"])
        self.assertEqual(report["commands"][0]["status"],"known-prefix-version-unresolved")
        report=discover(self.root,presets=["git-2.56.1"])
        self.assertEqual(report["commands"][0]["status"],"selected-catalog-prefix")

    def test_bounded_scan_and_no_symlink_traversal(self):
        self.put("README.md","```sh\nmy-tool --help\n```\n")
        self.put("other.md","```sh\nother-tool --help\n```\n")
        self.put(".hidden/README.md","```sh\nhidden-tool --help\n```\n")
        self.put("node_modules/README.md","```sh\nignored-tool --help\n```\n")
        with tempfile.TemporaryDirectory() as outside:
            target=Path(outside)/"README.md";target.write_text("```sh\nexternal-tool --help\n```\n")
            try:(self.root/"outside.md").symlink_to(target)
            except OSError:pass
            try:(self.root/"package.json").symlink_to(target)
            except OSError:pass
            report=discover(self.root,exclusions=["other.md"])
            self.assertEqual({x["name"] for x in report["commands"]},{"my-tool"})
        with patch("docflags_discovery.MAX_FILES",1):
            report=discover(self.root)
            self.assertTrue(report["partial"])
            self.assertEqual(report["summary"]["documents_read"],1)
        with patch("docflags_discovery.MAX_ROWS",1):
            report=discover(self.root)
            self.assertTrue(report["partial"])
            self.assertEqual(len(report["commands"]),1)

    def test_cli_and_formats(self):
        self.put("docs/a.rst",".. code-block:: bash\n\n   hello --flag\n")
        self.put("docs/b.adoc","[source,bash]\n----\nworld --flag\n----\n")
        self.put("docs/c.md","```\n$ prompt-tool --version\noutput-only text\n```\n")
        script=Path(__file__).parent.parent/"docflags.py"
        run=subprocess.run([sys.executable,str(script),"discover","--root",str(self.root),"--format","json"],
                           capture_output=True,text=True,check=True)
        report=json.loads(run.stdout)
        self.assertEqual({x["name"] for x in report["commands"]},{"hello","world","prompt-tool"})
        self.assertEqual(report["summary"]["documents_read"],3)
