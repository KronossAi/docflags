"""Read-only replay of pinned original Dockerfiles and explicit-shell sensitivity."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from docflags_report import inspect_document
from docflags_presets import load_preset

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--corpus',type=Path,required=True);args=p.parse_args()
    for row in json.loads((ROOT/'fixtures/benchmark/dockerfile-format-smoke.json').read_text()):
        root=args.corpus/row['repo'];file=root/row['file'];raw=file.read_bytes()
        assert subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()==row['commit']
        assert not subprocess.check_output(['git','-C',str(root),'status','--porcelain'],text=True).strip()
        assert hashlib.sha256(raw).hexdigest()==row['sha256'];text=raw.decode();specs=load_preset(row['preset'])
        def audit(value):return inspect_document(value,specs,shell_mode='structured',document_format='dockerfile')['summary']
        assert audit(text)==row['original']
        annotated='\n'.join(line+'\n# docflags:shell=sh' if line.startswith('FROM ') else line for line in text.splitlines())+'\n'
        assert audit(annotated)==row['explicit_sh_declaration_synthetic'];print(row['repo'],'original and declared-shell sensitivity matched')
if __name__=='__main__':main()
