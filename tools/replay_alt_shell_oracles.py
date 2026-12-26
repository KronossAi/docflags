"""Run controlled argv probes under exact Fish and Zsh binaries, not repository code."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docflags_alt_shells import tokens
from docflags_shell import command_segments

FISH_SHA='15d72f07f808a8f879950e7474b5344db12bb6d5f5493b370273e98ca3811929'
CASES=['--name plain','--path "/tmp/a b"','--mode="two words" --empty ""',"--choice 'alpha beta' --count=5",'--flag --value=abc_123']

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--fish',type=Path,required=True);p.add_argument('--zsh',type=Path,required=True);args=p.parse_args()
    fish=args.fish.resolve(strict=True);zsh=args.zsh.resolve(strict=True)
    if hashlib.sha256(fish.read_bytes()).hexdigest()!=FISH_SHA:raise ValueError('fish must match the pinned official 4.0.9 binary')
    if subprocess.check_output([str(fish),'--version'],text=True).strip()!='fish, version 4.0.9':raise ValueError('incorrect fish version')
    print(subprocess.check_output([str(zsh),'--version'],text=True).strip(),hashlib.sha256(zsh.read_bytes()).hexdigest())
    with tempfile.TemporaryDirectory() as work:
        probe=Path(work)/'probe.py';probe.write_text('import json,sys; print(json.dumps(sys.argv[1:]))\n')
        env={'HOME':work,'XDG_CONFIG_HOME':work,'PATH':'/usr/bin:/bin','LC_ALL':'C'}
        for args in CASES:
            command='python3 probe.py '+args
            result=subprocess.check_output([str(fish),'--no-config','-c',command],text=True,cwd=work,env=env,timeout=10)
            if json.loads(result)!=tokens(command,'fish')[2:]:raise ValueError('fish argv mismatch')
            result=subprocess.check_output([str(zsh),'-f','-c',command],text=True,cwd=work,env=env,timeout=10)
            if json.loads(result)!=command_segments(command)[0][2:]:raise ValueError('zsh argv mismatch')
    print('5 Fish and 5 Zsh literal native argv controls matched')

if __name__=='__main__':main()
