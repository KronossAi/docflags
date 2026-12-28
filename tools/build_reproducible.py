"""Build twice, normalize sdist metadata, and compare exact distribution bytes.

Run only in a reviewed checkout with a fixed, already installed build backend.
No network, publication, or installation of the resulting distributions.
"""
import argparse
import gzip
import hashlib
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tarfile
import tempfile
import os

if __package__:
    from .sdist_modes import file_mode
else:
    from sdist_modes import file_mode


def digest(path):
    with path.open('rb') as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def normalize_sdist(source,target,epoch,*,mode_for=None):
    """Preserve file bytes and apply an optional project mode policy."""
    if not 0 <= epoch < 2**32:raise ValueError('epoch is outside gzip timestamp range')
    with tarfile.open(source,'r:gz') as old, target.open('xb') as raw:
        members=old.getmembers();names=set();roots=set()
        for member in members:
            name=PurePosixPath(member.name)
            if name.is_absolute() or '..' in name.parts or not name.parts or str(name)!=member.name or '\\' in member.name or any(ord(x)<32 for x in member.name):
                raise ValueError(f'unsafe source archive member {member.name!r}')
            if member.name in names or not (member.isfile() or member.isdir()):
                raise ValueError(f'unsupported or duplicate source archive member {member.name!r}')
            names.add(member.name);roots.add(name.parts[0])
        if len(roots)!=1 or not members:raise ValueError('archive must have one project root')
        with gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=epoch,compresslevel=9) as stream:
            with tarfile.open(fileobj=stream,mode='w',format=tarfile.PAX_FORMAT) as new:
                for member in sorted(members,key=lambda m:m.name):
                    info=tarfile.TarInfo(member.name);info.type=tarfile.DIRTYPE if member.isdir() else tarfile.REGTYPE
                    info.uid=info.gid=0;info.uname=info.gname='';info.mtime=epoch
                    info.mode=0o755 if member.isdir() or member.mode & 0o111 else 0o644
                    if member.isfile() and mode_for is not None:
                        info.mode=mode_for(member.name.partition('/')[2])
                    info.size=0 if member.isdir() else member.size
                    if member.isdir():new.addfile(info)
                    else:
                        with old.extractfile(member) as f:new.addfile(info,f)


def build_once(root,work,epoch):
    raw=work/'raw';raw.mkdir(parents=True)
    env={**os.environ,'SOURCE_DATE_EPOCH':str(epoch),'PYTHONHASHSEED':'0'}
    subprocess.run([sys.executable,'-m','build','--no-isolation','--outdir',str(raw)],cwd=root,env=env,check=True)
    wheels=list(raw.glob('*.whl'));sdists=list(raw.glob('*.tar.gz'))
    if len(wheels)!=1 or len(sdists)!=1:raise ValueError('expected exactly one wheel and sdist')
    normalized=work/sdists[0].name;normalize_sdist(sdists[0],normalized,epoch,mode_for=file_mode)
    return {f.name:f for f in (wheels[0],normalized)}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('.'));p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--epoch',type=int,required=True)
    args=p.parse_args(argv);root=args.root.resolve(strict=True);out=args.output_dir.resolve()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):p.error('output directory must be absent or empty')
    try:
        with tempfile.TemporaryDirectory(prefix='docflags-repro-') as name:
            work=Path(name);a=build_once(root,work/'a',args.epoch);b=build_once(root,work/'b',args.epoch)
            if a.keys()!=b.keys() or any(digest(a[k])!=digest(b[k]) for k in a):
                raise ValueError('distribution hashes differ across builds')
            out.mkdir(parents=True,exist_ok=True)
            for k,f in sorted(a.items()):
                shutil.copyfile(f,out/k);print(f'{digest(f)}  {k}')
    except (OSError,ValueError,subprocess.CalledProcessError) as err:
        print(f'reproducible build: {err}',file=sys.stderr);return 1
    return 0

if __name__=='__main__':raise SystemExit(main())
