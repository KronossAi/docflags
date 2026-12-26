"""Reproduce automatic interpretation on exact frozen documentation bytes."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from docflags_discovery import discover
from tools.evaluate_public_docs import manifest_paths

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--corpus',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--additional-preset',action='append',default=[],help='Explicit development replay catalog addition');a=p.parse_args();root=a.corpus.resolve(strict=True)
 m=(ROOT/'fixtures/benchmark/heldout-public-docs-manifest.json').read_bytes();manifest=json.loads(m);paths=manifest_paths(manifest,root);files=set(root.rglob('*'))
 if {x for x in files if x.is_file() or x.is_symlink()}!=set(paths) or any(x.is_symlink() for x in files):raise ValueError('unexpected corpus files or symlinks')
 presets=json.loads((ROOT/'fixtures/benchmark/heldout-curl-development-replay.json').read_text())['real_coverage_expanded']['presets'];presets=list(dict.fromkeys(presets+a.additional_preset));statuses=Counter();ignored=Counter();interp=Counter();repos=[]
 for repo in sorted({s['repo'] for s in manifest['sources']}):
  r=discover(root/repo,presets=presets,interpret=True);statuses.update(r['status_counts']);ignored.update(r['ignored_reasons']);interp.update(r['interpretation']['summary']);repos.append({'repository':repo,'status_counts':r['status_counts'],'ignored_reasons':r['ignored_reasons'],'interpretation':r['interpretation']['summary'],'definitions':len(r['interpretation']['definitions'])})
 result={'schema':'docflags-command-interpretation-replay/v1','definition':'Frozen document bytes with prompted fences; source trees absent. Definitions and check attempts are not runtime validity, and unknown candidates remain unresolved. Original flag benchmark unchanged.','manifest_sha256':hashlib.sha256(m).hexdigest(),'selected_presets':presets,'records':sum(statuses.values())+sum(ignored.values()),'statuses':dict(sorted(statuses.items())),'ignored_reasons':dict(sorted(ignored.items())),'interpretation':dict(sorted(interp.items())),'repositories':repos};a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(result['interpretation'])
if __name__=='__main__':main()
