"""Capture exact Azure group help routes; never dispatch cloud operations."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.capture_azure_catalog import GROUPS, VERSION, WHEELS, verify_wheels


def capture(wheels):
    verify_wheels(wheels)
    rows={}
    with tempfile.TemporaryDirectory() as home:
        env={'HOME':home,'AZURE_CONFIG_DIR':home,'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8',
             'AZURE_CORE_COLLECT_TELEMETRY':'no','AZURE_EXTENSION_USE_DYNAMIC_INSTALL':'no','AZURE_CORE_NO_COLOR':'true'}
        def run(*words):
            return subprocess.run([sys.executable,'-m','azure.cli',*words],env=env,cwd=home,
                                  stdin=subprocess.DEVNULL,capture_output=True,timeout=30)
        for group in GROUPS:
            if group=='rest':
                continue  # callable leaf, already in the catalog
            short=run(group,'-h');long=run(group,'--help')
            if short.returncode or long.returncode or short.stdout!=long.stdout:
                raise ValueError('help route not equivalent: '+group)
            if not re.search(rb'^    az '+group.encode()+rb'\s*:',short.stdout,re.M) or not short.stdout.startswith(b'\nGroup\n'):
                raise ValueError('not a group help route: '+group)
            rows['az '+group]={'help_sha256':hashlib.sha256(short.stdout).hexdigest(),'short_exit':short.returncode,'long_exit':long.returncode}
            print('az '+group,flush=True)
        invalid=run('docflags-absent-group','-h')
        bypass=run('storage','--docflags-absent','-h')
        if invalid.returncode==0 or bypass.returncode!=0:
            raise ValueError('unexpected group help boundary')
    return {'version':VERSION,'wheel_sha256':WHEELS,'definition':'Official exact Azure CLI and core wheels; only fixed group help calls in empty configuration. No login, cloud resource operations, or document command execution. Extra tokens are not validated because native help bypasses unknown flags.',
            'groups':rows,'unknown_group_help_exit':invalid.returncode,'unknown_flag_with_group_help_exit':bypass.returncode}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--wheels',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=capture(a.wheels.resolve());a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')

if __name__=='__main__':main()
