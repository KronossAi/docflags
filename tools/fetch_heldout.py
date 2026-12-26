"""Fetch only exact pinned public-document bytes, for offline benchmark replay.

This explicit developer command does not resolve new HEADs, run examples or
trust file content. It rejects redirects, unexpected paths, sizes and digests.
"""
import argparse
import hashlib
import json
from pathlib import Path,PurePosixPath
import re
import urllib.request

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError('unexpected redirect')

def fetch(manifest,output):
    if output.exists():raise ValueError('output directory must be new')
    rows=manifest['sources']
    if not isinstance(rows,list) or len(rows)>128:raise ValueError('invalid manifest')
    validated=[];seen=set()
    for row in rows:
        repo,revision,path,size,digest=(row[key] for key in ('repo','revision','path','size','sha256'))
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo) or not re.fullmatch(r'[a-f0-9]{40}',revision):raise ValueError('invalid repository or revision')
        if not re.fullmatch(r'[A-Za-z0-9_./-]+',path) or not re.fullmatch(r'[a-f0-9]{64}',digest) or type(size) is not int or not 0<=size<=1024*1024:raise ValueError('invalid path, size or digest')
        rel=PurePosixPath(repo,path)
        if rel.is_absolute() or '..' in rel.parts or rel in seen:raise ValueError('unsafe or duplicate path')
        seen.add(rel);validated.append((repo,revision,path,rel,size,digest))
    output.mkdir(parents=True,exist_ok=False)
    opener=urllib.request.build_opener(NoRedirect())
    for repo,revision,path,rel,size,digest in validated:
        url=f'https://raw.githubusercontent.com/{repo}/{revision}/{path}'
        request=urllib.request.Request(url,headers={'User-Agent':'DocFlags pinned heldout benchmark replay'})
        with opener.open(request,timeout=20) as response:
            if response.geturl()!=url:raise ValueError('unexpected source URL')
            raw=response.read(1024*1024+1)
        if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=digest:raise ValueError(f'pinned byte mismatch: {rel}')
        raw.decode('utf-8');file=output/rel;file.parent.mkdir(parents=True,exist_ok=True)
        with file.open('xb') as f:f.write(raw)
    return len(validated)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    print('Verified documents:',fetch(json.loads(a.manifest.read_text()),a.output_dir))
if __name__=='__main__':main()
