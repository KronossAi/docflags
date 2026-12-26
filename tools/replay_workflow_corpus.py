"""Replay pinned real GitHub workflow audit and deterministic in-memory mutations."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from docflags import source_lint
from docflags_report import inspect_document
from docflags_presets import load_preset
from docflags_onboarding import merge_presets

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--corpus',type=Path,required=True);args=p.parse_args()
    evidence=json.loads((ROOT/'fixtures/benchmark/github-workflow-format-smoke.json').read_text());specs=merge_presets(evidence['presets'],load_preset);texts={}
    for row in evidence['files']:
        root=args.corpus/row['repo'];file=root/row['file'];raw=file.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256']
        assert subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()==row['commit'];assert not subprocess.check_output(['git','-C',str(root),'status','--porcelain'],text=True).strip()
        text=raw.decode();texts[(row['repo'],row['file'])]=text;r=inspect_document(text,specs,shell_mode='structured',document_format='github-workflow')
        assert (r['summary'],len(r['findings']),r['coverage_diagnostics']['record_reasons'])==(row['summary'],row['findings'],row['record_reasons'])
    for mutation in evidence['mutations']:
        lines=texts[(mutation['repo'],mutation['file'])].splitlines(keepends=True);row=mutation['line']-1;col=mutation['column']-1;old=mutation['old_flag'];assert lines[row][col:col+len(old)]==old
        lines[row]=lines[row][:col]+'--docflags-workflow-mutated'+lines[row][col+len(old):]
        found,_=source_lint(''.join(lines),specs,shell_mode='structured',document_format='github-workflow')
        assert sum(x['flag']=='--docflags-workflow-mutated' and x.get('flag_line')==row+1 for x in found)==1
    print(json.dumps({'files':len(texts),'checked':sum(x['summary']['checked'] for x in evidence['files']),'read':sum(x['summary']['read'] for x in evidence['files']),'mutations_detected':len(evidence['mutations'])}))
if __name__=='__main__':main()
