import io
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

from tools.build_reproducible import normalize_sdist
from tools.sdist_modes import check_modes, EXECUTABLES, file_mode


class ArchiveModeTests(unittest.TestCase):
    def archive(self, overrides=None, missing=None):
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w") as archive:
            for path in sorted(EXECUTABLES | {"README.md"}):
                if path == missing:
                    continue
                item = tarfile.TarInfo("docflags/" + path)
                item.size = 1
                item.mode = (overrides or {}).get(path, file_mode(path))
                archive.addfile(item, io.BytesIO(b"x"))
        return stream.getvalue()

    def check(self, data):
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            check_modes(archive, "docflags/")

    def test_policy_matches_checkout(self):
        root = Path(__file__).resolve().parents[1]
        if not (root / ".git").exists():
            self.skipTest("Git metadata unavailable in source export")
        tree = subprocess.check_output(["git", "ls-tree", "-r", "-z", "HEAD"], cwd=root)
        paths = {r.split(b"\t", 1)[1].decode() for r in tree.split(b"\0") if r.startswith(b"100755 ")}
        self.assertEqual(paths, EXECUTABLES)

    def test_check_archive_without_git(self):
        self.check(self.archive())
        for path in EXECUTABLES:
            with self.assertRaisesRegex(ValueError, "missing executables"):
                self.check(self.archive(missing=path))
            for mode in (0o644, 0o775, 0o4755):
                with self.subTest(path=path, mode=mode), self.assertRaisesRegex(ValueError, "mode mismatch"):
                    self.check(self.archive({path: mode}))
        with self.assertRaisesRegex(ValueError, "mode mismatch"):
            self.check(self.archive({"README.md": 0o755}))

    def test_windows_normalization(self):
        import gzip
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/"source.gz", Path(tmp)/"dist.gz"
            src.write_bytes(gzip.compress(self.archive({k: 0o644 for k in EXECUTABLES})))
            normalize_sdist(src, dst, 1700000000, mode_for=file_mode)
            self.check(dst.read_bytes())
            with tarfile.open(dst) as archive:
                for m in archive:
                    self.assertEqual(archive.extractfile(m).read(), b"x")
