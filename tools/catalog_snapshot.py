"""Deterministic catalog maintenance inventory and reviewed-drift gate.

Read only. No upstream requests, installers, target commands or publication.
A reference digest attests the checked-in bytes, not upstream release validity.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from docflags_presets import PRESETS,load_preset
from docflags_report import catalog_scope
from docflags_suggest import EXACT_PRESETS
from docflags_io import read_text,reject_duplicate_keys

SCHEMA='docflags-catalog-maintenance/v1'
DEFINITION='Local inventory of exact bundled versions, effective parser semantics, source references and checked-in evidence bytes; no claim that URLs or newer releases have been verified.'
_FIELDS=('family','version','command_prefixes','option_spellings','source_references','unique_source_references','catalog_digest','source_digest')
_NAME=re.compile(r'[a-z][a-z0-9-]*-[0-9][0-9.]*\Z')
_FILE=re.compile(r'[a-z0-9-]+\.json\Z')
_SHA=re.compile(r'[0-9a-f]{64}\Z')


def digest(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def snapshot():
    versions={name:(family,version) for family,rows in EXACT_PRESETS.items() for version,name in rows.items()}
    if set(versions)!=set(PRESETS):raise ValueError('incomplete exact-version inventory')
    result=[]
    for name,preset in sorted(PRESETS.items()):
        flags=load_preset(name);sources=preset['sources'];keys={' '.join(key) for key in flags}
        if set(sources)!=keys:raise ValueError(f'{name}: source coverage does not match effective prefixes')
        urls=[]
        for command,refs in sources.items():
            if not isinstance(refs,(tuple,list)) or not refs:raise ValueError(f'{name}: missing reference')
            for ref in refs:
                url=urlsplit(ref)
                if url.scheme!='https' or not url.hostname or url.username or url.password or url.query:
                    raise ValueError(f'{name}: unsupported source reference shape')
                urls.append(ref)
        family,version=versions[name]
        result.append({'preset':name,'family':family,'version':version,'command_prefixes':len(flags),'option_spellings':sum(map(len,flags.values())),
            'source_references':len(urls),'unique_source_references':len(set(urls)),'catalog_digest':catalog_scope(flags,'structured')['digest'],
            'source_digest':'sha256:'+digest({command:sorted(refs) for command,refs in sources.items()})})
    files=[]
    for path in sorted((ROOT/'fixtures/presets').glob('*.json')):
        if not (path.name.endswith('-provenance.json') or path.name=='gh-enum-contracts.json'):continue
        if path.is_symlink() or not path.is_file():raise ValueError('unverified local evidence path')
        raw=read_text(path,16*1024*1024);json.loads(raw,object_pairs_hook=reject_duplicate_keys)
        files.append({'file':path.name,'sha256':hashlib.sha256(raw.encode()).hexdigest()})
    return {'schema':SCHEMA,'definition':DEFINITION,'presets':result,'evidence_files':files}


def _index(doc,table,key,pattern):
    rows=doc.get(table)
    if not isinstance(rows,list) or len(rows)>512:raise ValueError('invalid reference rows')
    indexed={}
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get(key),str) or not pattern.fullmatch(row[key]) or row[key] in indexed:raise ValueError('invalid or duplicate reference key')
        if table=='presets':
            if set(row)!={key,*_FIELDS}:raise ValueError('invalid reference fields')
            for field in ('command_prefixes','option_spellings','source_references','unique_source_references'):
                if type(row[field]) is not int or row[field]<0:raise ValueError('invalid reference count')
            for field in ('catalog_digest','source_digest'):
                if not isinstance(row[field],str) or not row[field].startswith('sha256:') or not _SHA.fullmatch(row[field][7:]):raise ValueError('invalid reference digest')
            if not isinstance(row['family'],str) or not isinstance(row['version'],str) or not row[key].startswith(row['family']+'-'):raise ValueError('invalid version identity')
        elif set(row)!={key,'sha256'} or not isinstance(row['sha256'],str) or not _SHA.fullmatch(row['sha256']):raise ValueError('invalid evidence digest')
        indexed[row[key]]=row
    return indexed


def compare(before,after):
    for doc in (before,after):
        if not isinstance(doc,dict) or doc.get('schema')!=SCHEMA:raise ValueError('unsupported snapshot schema')
    a,b=(_index(d,'presets','preset',_NAME) for d in (before,after));e,f=(_index(d,'evidence_files','file',_FILE) for d in (before,after))
    return {'new_presets':sorted(b.keys()-a.keys()),'removed_presets':sorted(a.keys()-b.keys()),
        'changed_existing_presets':[{'preset':key,'fields':[field for field in _FIELDS if a[key][field]!=b[key][field]]} for key in sorted(a.keys()&b.keys()) if a[key]!=b[key]],
        'new_evidence_files':sorted(f.keys()-e.keys()),'removed_evidence_files':sorted(e.keys()-f.keys()),
        'changed_evidence_files':[key for key in sorted(e.keys()&f.keys()) if e[key]['sha256']!=f[key]['sha256']]}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',type=Path,help='check for drift against a reviewed JSON inventory');args=p.parse_args()
    try:
        current=snapshot()
        if not args.check:print(json.dumps(current,indent=2,sort_keys=True));return 0
        previous=json.loads(read_text(args.check,1024*1024),object_pairs_hook=reject_duplicate_keys);diff=compare(previous,current);print(json.dumps(diff,indent=2));return int(any(diff.values()))
    except (OSError,ValueError,RuntimeError) as exc:print(f'catalog maintenance: {exc}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
