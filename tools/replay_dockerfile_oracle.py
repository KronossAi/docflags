"""Compare controlled RUN extraction against the checksummed BuildKit parser.

Supply the pinned parser probe built from tools/dockerfile_oracle, not a Docker
engine. It only parses fixture text and never pulls images or executes RUN.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docflags_dockerfile import records,exec_tokens

FIXTURE='''FROM alpine
RUN gh pr list --unverified
SHELL ["/bin/sh","-c"]
RUN gh pr list \\
  --bad
RUN ["gh","pr","list","--search","$LITERAL"]
RUN --mount=type=cache,target=/tmp gh pr list --bad-mount
RUN <<EOF
RUN not-a-command
EOF
RUN gh pr list --after
FROM other
RUN gh pr list --reset
# docflags:shell=sh
RUN gh pr list --declared
'''

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('parser_probe',type=Path);args=p.parse_args()
    native=json.loads(subprocess.check_output([str(args.parser_probe.resolve(strict=True))],input=FIXTURE,text=True,timeout=10))
    runs={r['start']:r for r in native if r['instruction']=='RUN'}
    checked=skipped=0
    for line,body,origins,lang in records(FIXTURE):
        n=runs.pop(line)
        if lang=='dockerfile-exec':
            assert n['json'] and n['args']==exec_tokens(body);checked+=1
        elif lang.startswith('dockerfile-'):skipped+=1
        else:assert not n['json'] and n['args']==[body];checked+=1
    assert not runs and checked==5 and skipped==3
    print(json.dumps({'native_parser':'moby/buildkit v0.20.2','literal_RUN_matches':checked,'explicit_abstentions':skipped}))

if __name__=='__main__':main()
