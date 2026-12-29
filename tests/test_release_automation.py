from contextlib import contextmanager, redirect_stdout
from hashlib import sha256
from http.client import IncompleteRead
from io import BytesIO, StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.prepare_release_metadata import prepare
from tools.release_candidate import artifact_paths, check_public_tag, digest, verify_bundle
from tools.release_preflight import check_readme_version
from tools.release_promote import github_state, mcp_state, pypi_state, reconcile


COMMIT = "a" * 40
TAG = "v2.0.0"
NAME = "io.github.KronossAi/docflags"
WHEEL = "docflags-2.0.0-py3-none-any.whl"
SDIST = "docflags-2.0.0.tar.gz"


class ReleaseAutomationTests(unittest.TestCase):
    def test_readme_distinguishes_draft_from_stable_and_rejects_stale_stable_pin(self):
        install = "python -m pip install --only-binary=:all: docflags=="
        draft = f"> **Version 1.6.0:** previous release\n\n**This development checkout**\n\n{install}1.6.0\n"
        check_readme_version(draft, "1.6.1.dev2", development=True)
        with self.assertRaisesRegex(ValueError, "ahead of the candidate"):
            check_readme_version(draft.replace("==1.6.0", "==1.6.2"), "1.6.1.dev2", development=True)
        stable = f"> **Release 1.6.1** · See changelog\n\n{install}1.6.1\n"
        check_readme_version(stable, "1.6.1", development=False)
        with self.assertRaisesRegex(ValueError, "installation pin"):
            check_readme_version(stable.replace("==1.6.1", "==1.6.0"), "1.6.1", development=False)
        with self.assertRaisesRegex(ValueError, "release title"):
            check_readme_version(stable.replace("Release 1.6.1", "Release 1.6.0"), "1.6.1", development=False)
        with self.assertRaisesRegex(ValueError, "development README notice"):
            check_readme_version(stable, "1.6.1", development=True)

    def test_candidate_rejects_modified_file_or_wrong_pin(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            files = {}
            for rel in artifact_paths("2.0.0", "0.5.0"):
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"validated candidate")
                files[rel] = digest(path)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps(dict(schema=1, development=False, commit=COMMIT, tag=TAG,
                                                version="2.0.0", editor_version="0.5.0", files=files)))
            manifest_sha = digest(manifest)
            self.assertEqual(verify_bundle(root, COMMIT, TAG, manifest_sha)["version"], "2.0.0")
            with self.assertRaisesRegex(ValueError, "commit, tag or release mode"):
                verify_bundle(root, "b" * 40, TAG, manifest_sha)
            with self.assertRaisesRegex(ValueError, "approved fingerprint"):
                verify_bundle(root, COMMIT, TAG, "b" * 64)
            (root / "notes.md").write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "file hash mismatch"):
                verify_bundle(root, COMMIT, TAG, manifest_sha)

    def test_remote_annotated_tag_must_resolve_to_exact_commit(self):
        with patch("tools.release_candidate.git", return_value=f'{"b" * 40} refs/tags/{TAG}\n{COMMIT} refs/tags/{TAG}^{{}}'):
            check_public_tag(Path("."), COMMIT, TAG)
            with self.assertRaisesRegex(ValueError, "public tag"):
                check_public_tag(Path("."), "b" * 40, TAG)

    def test_pypi_resume_only_stages_missing_files_and_rejects_collisions(self):
        wheel = "docflags-2.0.0-py3-none-any.whl"
        sdist = "docflags-2.0.0.tar.gz"
        details = {"version": "2.0.0", "mcp_name": NAME, "files": {"dist/" + wheel: "aaa", "dist/" + sdist: "bbb"}}
        document = {"info": {"name": "docflags", "version": "2.0.0", "description": f"mcp-name: {NAME}"},
                    "urls": [{"filename": wheel, "digests": {"sha256": "aaa"}, "yanked": False}]}
        self.assertEqual(pypi_state(details, None), [wheel, sdist])
        self.assertEqual(pypi_state(details, document), [sdist])
        document["urls"].append({"filename": sdist, "digests": {"sha256": "bbb"}, "yanked": False})
        self.assertEqual(pypi_state(details, document), [])
        document["urls"][0]["digests"]["sha256"] = "ccc"
        with self.assertRaisesRegex(ValueError, "conflicting"):
            pypi_state(details, document)

    def test_registry_and_github_skip_only_matching_active_versions(self):
        expected = {"name": NAME, "version": "2.0.0"}
        official = {"status": "active"}
        result = {"server": expected, "_meta": {"io.modelcontextprotocol.registry/official": official}}
        self.assertEqual(mcp_state(expected, None), "missing")
        self.assertEqual(mcp_state(expected, result), "verified")
        official["status"] = "deprecated"
        with self.assertRaisesRegex(ValueError, "not active"):
            mcp_state(expected, result)
        release = {"tag_name": TAG, "draft": False, "prerelease": False, "body": "Notes\r\n"}
        self.assertEqual(github_state(TAG, "Notes\n", release), "verified")
        with self.assertRaisesRegex(ValueError, "existing GitHub Release"):
            github_state(TAG, "Different notes", release)
        with self.assertRaisesRegex(ValueError, "existing GitHub Release"):
            github_state(TAG, "# DocFlags 2.0.0\n\nNotes\n", release)

    @contextmanager
    def metadata_fixture(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name) / "checkout"
            files = {
                "pyproject.toml": '[project]\nversion = "2.0.0"\n',
                "docflags.py": '__version__ = "2.0.0"\n',
                "CHANGELOG.md": "# Changelog\n\n## Unreleased\n\n- Reviewed feature.\n\n## 1.6.0\n\n- Old notes.\n",
                "README.md": "# DocFlags\n\n**This development checkout** is a candidate.\n\n## Usage\n\n"
                             "python -m pip install --only-binary=:all: docflags==1.6.0\n\n"
                             "- uses: KronossAi/docflags@v1.6.0\n",
                "README.pypi.md": "",
                "docs/reference-overview.md": "python -m pip install --only-binary=:all: docflags==1.6.0\n",
                "docs/mcp.md": "uvx --from 'docflags[mcp]==1.6.0' docflags --mcp\n",
                "docs/agent-skill.md": "Install the DocFlags 1.6.0 CLI once available on PyPI "
                                       "(or a separately reviewed local 1.6.0 wheel)\n"
                                       "python -m pip install docflags==1.6.0\nFeatures require 1.6.0.\n",
                "docs/presentation-platforms.md": "# Distribution\n\nHistorical copy.\n",
                "integrations/vscode/package.json": '{"version":"0.5.0"}',
                "server.json": '{"version":"1.6.0","packages":[{"identifier":"docflags","registryType":"pypi",'
                               '"version":"1.6.0","runtimeArguments":[{"name":"--from","value":"docflags[mcp]==1.6.0"}]}]}',
                "plugin.json": '{"version":"1.6.0"}',
                ".claude-plugin/plugin.json": '{"version":"1.6.0"}',
                ".claude-plugin/marketplace.json": '{"plugins":[{"name":"docflags","version":"1.6.0"}]}',
                "skills/docflags/SKILL.md": 'metadata:\n  version: "1.6.0"\n',
            }
            for rel, value in files.items():
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(value, encoding="utf-8")
            (root / ".github/releases").mkdir(parents=True)
            yield root

    def test_prepare_uses_reviewed_changelog_and_is_idempotent(self):
        with self.metadata_fixture() as root:
            guides = {p: p.read_bytes() for p in (root / "docs").iterdir()}
            prepare(root)
            self.assertEqual(guides, {p: p.read_bytes() for p in (root / "docs").iterdir()})
            self.assertIn("## 2.0.0", (root / "CHANGELOG.md").read_text())
            self.assertIn("## 1.6.0", (root / "CHANGELOG.md").read_text())
            self.assertIn("Reviewed feature.", (root / ".github/releases/v2.0.0.md").read_text())
            self.assertIn("docflags@v2.0.0", (root / "README.pypi.md").read_text(encoding="utf-8"))
            self.assertEqual(json.loads((root / "server.json").read_text())["packages"][0]["version"], "2.0.0")
            before = {p: digest(p) for p in root.rglob("*") if p.is_file()}
            prepare(root)
            self.assertEqual(before, {p: digest(p) for p in root.rglob("*") if p.is_file()})

    def test_release_guides_are_explicit_and_repeatable_outside_checkout(self):
        with self.metadata_fixture() as root:
            out = root.parent / "guides"
            original = {p.name: p.read_bytes() for p in (root / "docs").iterdir()}
            prepare(root, release_docs_dir=out)
            staged = {p.name: p.read_bytes() for p in out.iterdir()}
            self.assertEqual(set(staged), set(original))
            self.assertIn(b"docflags==2.0.0", staged["reference-overview.md"])
            self.assertIn(b"docflags[mcp]==2.0.0", staged["mcp.md"])
            self.assertIn(b"VS Code 0.5.0", staged["presentation-platforms.md"])
            self.assertIn(b"docflags==2.0.0", staged["agent-skill.md"])
            self.assertIn(b"Features require 1.6.0.", staged["agent-skill.md"])
            prepare(root, release_docs_dir=out)
            self.assertEqual(staged, {p.name: p.read_bytes() for p in out.iterdir()})
            self.assertEqual(original, {p.name: p.read_bytes() for p in (root / "docs").iterdir()})

    def test_release_guides_refuse_collisions_and_invalid_metadata_before_writing(self):
        with self.metadata_fixture() as root:
            out = root.parent / "guides"
            out.mkdir()
            (out / "agent-skill.md").write_bytes(b"reviewed text")
            before = {p: digest(p) for p in root.parent.rglob("*") if p.is_file()}
            with self.assertRaisesRegex(ValueError, "outside the checkout"):
                prepare(root, release_docs_dir=root / "docs" / "draft")
            with self.assertRaisesRegex(ValueError, "refusing to overwrite"):
                prepare(root, release_docs_dir=out)
            self.assertEqual(before, {p: digest(p) for p in root.parent.rglob("*") if p.is_file()})
            (root / "docflags.py").write_text('__version__ = "1.6.0"\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "matching stable"):
                prepare(root, release_docs_dir=root.parent / "invalid")
            self.assertFalse((root.parent / "invalid").exists())


class ReleaseReconciliationTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.bundle = self.root / "candidate"
        self.server = {"name": NAME, "version": "2.0.0"}
        self.contents = {WHEEL: b"expected wheel", SDIST: b"expected sdist"}
        files = {}
        for name in artifact_paths("2.0.0", "0.5.0"):
            path = self.bundle / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(self.contents.get(path.name, b"Release notes\n"))
            if name == "server.json":
                path.write_text(json.dumps(self.server), encoding="utf-8")
            files[name] = digest(path)
        manifest = self.bundle / "manifest.json"
        manifest.write_text(json.dumps(dict(schema=1, development=False, commit=COMMIT, tag=TAG,
                                            version="2.0.0", editor_version="0.5.0", files=files)))
        self.pin = digest(manifest)
        self.pypi = {"info": {"name": "docflags", "version": "2.0.0", "description": f"mcp-name: {NAME}"},
                     "urls": [{"filename": name, "digests": {"sha256": sha256(data).hexdigest()},
                               "yanked": False, "url": f"https://files.pythonhosted.org/packages/{name}"}
                              for name, data in self.contents.items()]}
        self.mcp = {"server": self.server, "_meta": {"io.modelcontextprotocol.registry/official": {"status": "active"}}}
        self.github = {"tag_name": TAG, "draft": False, "prerelease": False, "body": "Release notes\n"}
        self.start_patch(patch("tools.release_promote.os", environ={}))
        self.start_patch(patch("tools.release_promote.check_public_tag"))
        self.start_patch(patch("tools.release_promote.public_json", side_effect=self.public_record))
        self.downloads = []
        self.received = dict(self.contents)
        self.start_patch(patch("tools.release_promote.urlopen", side_effect=self.download))

    def start_patch(self, replacement):
        value = replacement.start()
        self.addCleanup(replacement.stop)
        return value

    def public_record(self, url):
        if url.startswith("https://pypi.org/"):
            return self.pypi
        if url.startswith("https://registry.modelcontextprotocol.io/"):
            return self.mcp
        self.assertTrue(url.startswith("https://api.github.com/"))
        return self.github

    def download(self, url, *, timeout):
        name = url.rsplit("/", 1)[-1]
        self.downloads.append(name)
        content = self.received[name]
        if isinstance(content, Exception):
            raise content
        return BytesIO(content)

    def test_plan_and_report_distinguish_metadata_from_downloads(self):
        initial = StringIO()
        with redirect_stdout(initial):
            reconcile("plan", self.bundle, COMMIT, TAG, self.pin, None)
            self.assertEqual(self.downloads, [])
        self.assertIn("downloads not checked", json.loads(initial.getvalue())["PyPI"])
        final = StringIO()
        with redirect_stdout(final):
            reconcile("report", self.bundle, COMMIT, TAG, self.pin, None)
        self.assertCountEqual(self.downloads, self.contents)
        self.assertEqual(set(json.loads(final.getvalue()).values()), {"verified"})

    def test_report_flags_bad_bytes_and_transport_failure_but_checks_other_channels(self):
        for name, broken, error in ((WHEEL, b"wrong bytes", "hash mismatch"),
                                    (SDIST, IncompleteRead(b"truncated", 10), "could not download")):
            with self.subTest(name=name):
                self.received = {**self.contents, name: broken}
                report = StringIO()
                with redirect_stdout(report), self.assertRaisesRegex(ValueError, "could not be verified"):
                    reconcile("report", self.bundle, COMMIT, TAG, self.pin, None)
                state = json.loads(report.getvalue())
                self.assertIn(error, state["PyPI"])
                self.assertIn(name, state["PyPI"])
                self.assertEqual(state["MCP Registry"], "verified")
                self.assertEqual(state["GitHub Releases"], "verified")

    def test_stage_rechecks_public_files_and_destinations_before_copying(self):
        with redirect_stdout(StringIO()):
            reconcile("plan", self.bundle, COMMIT, TAG, self.pin, None)
        self.pypi["urls"].pop()
        stage = self.root / "stage"
        self.received[WHEEL] = b"wrong bytes"
        with self.assertRaisesRegex(ValueError, "download hash mismatch"):
            reconcile("stage-pypi", self.bundle, COMMIT, TAG, self.pin, stage)
        self.assertFalse(stage.exists())
        self.received[WHEEL] = self.contents[WHEEL]
        for document, key, value, error in ((self.mcp, "server", {}, "conflicting metadata"),
                                            (self.github, "body", "drift", "existing GitHub Release")):
            with self.subTest(key=key):
                original = document[key]
                document[key] = value
                with self.assertRaisesRegex(ValueError, error):
                    reconcile("stage-pypi", self.bundle, COMMIT, TAG, self.pin, stage)
                self.assertFalse(stage.exists())
                document[key] = original
        with redirect_stdout(StringIO()):
            reconcile("stage-pypi", self.bundle, COMMIT, TAG, self.pin, stage)
        self.assertEqual({p.name: p.read_bytes() for p in stage.iterdir()}, {SDIST: self.contents[SDIST]})

    def test_first_publication_stages_both_and_matching_release_stages_nothing(self):
        existing = self.root / "existing"
        with redirect_stdout(StringIO()):
            reconcile("stage-pypi", self.bundle, COMMIT, TAG, self.pin, existing)
        self.assertCountEqual(self.downloads, self.contents)
        self.assertEqual(list(existing.iterdir()), [])
        self.pypi = self.mcp = self.github = None
        self.downloads.clear()
        new = self.root / "new"
        with redirect_stdout(StringIO()):
            reconcile("stage-pypi", self.bundle, COMMIT, TAG, self.pin, new)
        self.assertEqual(self.downloads, [])
        self.assertEqual({p.name: p.read_bytes() for p in new.iterdir()}, self.contents)
