"""Compare controlled extracted run scalar values with independent Go YAML v3 parser."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from docflags_workflows import blocks
FIXTURE='''name: test
on: push
jobs:
  linux:
    runs-on: ubuntu-latest
    steps:
      - run: gh pr list --state open
      - run: "gh pr list --state closed"
      - run: |-
          gh pr list --state merged
          gh pr list --state all
      - run: >
          gh pr list
          --state open
      - run: gh pr list --state ${{ inputs.state }}
  windows:
    runs-on: windows-latest
    steps:
      - run: gh pr list --state open
      - run: gh pr list --state closed
        shell: cmd
  dynamic:
    runs-on: ${{ matrix.os }}
    steps:
      - run: gh pr list --state open
'''

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('parser_probe',type=Path);args=p.parse_args()
    native=json.loads(subprocess.check_output([str(args.parser_probe.resolve(strict=True))],input=FIXTURE,text=True,timeout=10));assert len(native)==8
    found=list(blocks(FIXTURE));assert len(found)==len(native);checked=abstained=0
    for (line,language,values,indent),row in zip(found,native):
        if language.startswith('workflow-'):abstained+=1;assert line==row['line'];continue
        assert '\n'.join(values)==row['value'].rstrip('\n')
        assert line in (row['line'],row['line']+1);checked+=1
    assert checked==5 and abstained==3
    print(json.dumps({'native_parser':'gopkg.in/yaml.v3 v3.0.1','literal_run_matches':checked,'explicit_abstentions':abstained}))
if __name__=='__main__':main()
