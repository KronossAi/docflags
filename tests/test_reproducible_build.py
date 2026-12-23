import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from tools.build_reproducible import normalize_sdist, digest


def make_archive(path,stamp,uid,*,bad=None):
    with tarfile.open(path,'w:gz') as archive:
        entry=tarfile.TarInfo('pkg/file.py' if bad is None else bad);entry.mode=0o775;entry.mtime=stamp;entry.uid=uid;entry.gid=uid;entry.uname='example';entry.gname='example'
        data=b'print("example")\n';entry.size=len(data);archive.addfile(entry,io.BytesIO(data))


class ReproducibleBuildTests(unittest.TestCase):
    def test_metadata_normalization_preserves_bytes_and_executable(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            a=root/'a.gz';b=root/'b.gz';x=root/'x.gz';y=root/'y.gz'
            make_archive(a,10,200);make_archive(b,20,300)
            normalize_sdist(a,x,1700000000);normalize_sdist(b,y,1700000000)
            self.assertEqual(digest(x),digest(y))
            with tarfile.open(x) as archive:
                item=archive.getmember('pkg/file.py');self.assertEqual((item.uid,item.gid,item.mtime,item.mode),(0,0,1700000000,0o755))
                self.assertEqual(archive.extractfile(item).read(),b'print("example")\n')
    def test_unsafe_archive_members_are_rejected(self):
        for name in ('../outside','/absolute','pkg/../../outside','pkg//file.py'):
            with tempfile.TemporaryDirectory() as work:
                root=Path(work);a=root/'a.gz';x=root/'x.gz';make_archive(a,10,200,bad=name)
                with self.assertRaisesRegex(ValueError,'unsafe'):
                    normalize_sdist(a,x,100)
