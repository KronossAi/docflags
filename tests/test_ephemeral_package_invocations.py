"""Ephemeral package targets are version-specific and never executed."""
import json
from pathlib import Path
import tempfile
import unittest

from docflags_discovery import discover
from docflags_version_targets import literal_package_invocation, PYTHON_PACKAGE_ROOTS, PYTHON_PACKAGE_VERSIONS
from docflags_target_audit import audit_targets
from docflags_presets import PRESETS

ROOT=Path(__file__).resolve().parents[1]


class EphemeralPackages(unittest.TestCase):
    def test_known_wrapper_targets(self):
        cases=[
            (["pnpm","dlx","npm@12.2.3","install","--unknown"],"npm-12.2.3","npm"),
            (["pnpm","--package=npm@12.2.3","dlx","npm","install"],"npm-12.2.3","npm"),
            (["pnpm","dlx","--package=npm@12.2.3","npm","install"],"npm-12.2.3","npm"),
            (["pnx","pnpm@11.25.0","update","--long"],"pnpm-11.25.0","pnpm"),
            (["pnpx","pnpm@12.30.1","update","--long"],"pnpm-12.30.1","pnpm"),
            (["npm","exec","--package=pnpm@12.30.1","--","pnpm","update"],"pnpm-12.30.1","pnpm"),
            (["npx","--package","pnpm@11.25.0","--","pnpm","update"],"pnpm-11.25.0","pnpm"),
            (["yarn","dlx","-p","@yarnpkg/cli-dist@4.19.0","yarn","install"],"yarn-4.19.0","yarn"),
            (["uvx","pip@26.3","install"],"pip-26.3","pip"),
            (["uv","tool","run","--from","ansible-core==2.21.7","ansible-playbook","--help"],"ansible-core-2.21.7","ansible-playbook"),
            (["uvx","--from=awscli==1.46.3","aws","s3","ls"],"awscli-1.46.3","aws"),
            (["uvx","--from","azure-cli==2.94.1","az","account","show"],"azure-cli-2.94.1","az"),
            (["uvx","uv@0.14.0","sync"],"uv-0.14.0","uv"),
            (["pipx","run","--spec","pip==26.3","pip","install"],"pip-26.3","pip"),
            (["pipx","run","pip==25.3","install"],"pip-25.3","pip"),
        ]
        for words,preset,command in cases:
            with self.subTest(words=words):
                result=literal_package_invocation(words)
                self.assertEqual((result[2],result[3],result[5][0]),(preset,"exact-invocation-target",command))

    def test_ranges_unknown_binary_and_provenance(self):
        for words,status in [
            (["pnpm","dlx","pnpm@PRIVATE_TAG","update"],"unresolved-invocation-target"),
            (["uvx","--from","pip>=26","pip","install"],"unresolved-invocation-target"),
            (["uvx","--from","awscli==2.44.8","aws","s3","ls"],"unverified-package-binary"),
            (["pipx","run","--spec","uv==0.14.0","uv","sync"],"unverified-package-binary"),
            (["uvx","--from","pip==26.3","SECRET_BINARY","install"],"unverified-package-binary"),
            (["yarn","dlx","@yarnpkg/cli-dist@4.19.0","install"],"unverified-package-binary"),
            (["npx","--package","npm@12.2.3","--","pnpm","install"],"unverified-package-binary"),
            (["uvx","--from","pip==99.0","pip","install"],"target-catalog-unavailable"),
        ]:
            with self.subTest(words=words):
                result=literal_package_invocation(words)
                self.assertEqual(result[3],status)
                self.assertIsNone(result[2])
                self.assertNotIn("SECRET_BINARY",repr(result))
                self.assertNotIn("PRIVATE_TAG",repr(result))
        self.assertIsNone(literal_package_invocation(["uvx","--with","unknown","pip@26.3","install"]))
        self.assertIsNone(literal_package_invocation(["npm","exec","--package","pnpm@12.30.1","pnpm","update"]))
        self.assertIsNone(literal_package_invocation(["uvx","--from","https://example.com/pip.whl","pip","install"]))

    def test_checked_by_both_entrypoints(self):
        text="""~~~sh
pnpm dlx npm@12.2.3 install --made-up-option
uvx --from 'pip==26.3' pip install --made-up-option
pipx run --spec 'pip==25.3' pip install --made-up-option
npx --package pnpm@12.30.1 -- pnpm update --long
~~~
"""
        with tempfile.TemporaryDirectory() as work:
            root=Path(work);(root/"README.md").write_text(text)
            report=discover(root,interpret=True)
            self.assertEqual(report["status_counts"],{"literal-invocation-version-resolved":4})
            self.assertEqual([x["preset"] for x in report["interpretation"]["findings"]],["npm-12.2.3","pip-26.3","pip-25.3"])
            self.assertTrue(all(x["version_target"]["source"]["runtime_verified"] is False for x in report["commands"]))
            audit=audit_targets(root)
            self.assertEqual(audit["summary"]["checked"],4)
            self.assertEqual([x["preset"] for x in audit["findings"]],["npm-12.2.3","pip-26.3","pip-25.3"])

    def test_conflicting_document_and_explicit_versions(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            (root/"README.md").write_text("<!-- docflags:target pip=25.3 -->\n~~~sh\nuvx pip@26.3 install --made-up-option\n~~~")
            r=discover(root,interpret=True)
            self.assertEqual(r["status_counts"],{"document-target-conflict":1})
            self.assertEqual(r["interpretation"]["findings"],[])
            (root/"README.md").write_text("~~~sh\nuvx pip@26.3 install --made-up-option\n~~~")
            r=discover(root,presets=["pip-25.3"],interpret=True)
            self.assertEqual(r["status_counts"],{"document-target-conflict":1})

    def test_attested_wheel_binary_inventory(self):
        proof=json.loads((ROOT/"fixtures/benchmark/pinned-python-invocation-evidence.json").read_text())
        self.assertEqual({(p["package"],p["version"]) for p in proof["packages"]},
                         {(package,version) for package,versions in PYTHON_PACKAGE_VERSIONS.items() for version in versions})
        for row in proof["packages"]:
            family,commands=PYTHON_PACKAGE_ROOTS[row["package"]]
            self.assertIn(f"{family}-{row['version']}",PRESETS)
            self.assertTrue(set(commands)<=set(row["console_scripts"]+row["script_files"]))
            self.assertEqual(len(row["sha256"]),64)
