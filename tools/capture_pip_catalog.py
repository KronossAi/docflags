"""Capture optparse registrations from a checksum-matched official pip wheel.

This explicit developer command runs only pip's parser construction and --help
in an isolated temporary home. It does not install pip or execute examples.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import pprint
import re
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docflags import parse_help
from tools.review_catalog_update import expected_artifacts, verify_local_artifact
from tools import plan_catalog_updates as planner

NATIVE = r'''
import json,sys
sys.path.insert(0,sys.argv[1])
import pip
from pip._internal.commands import commands_dict,create_command
from pip._internal.cli.main_parser import create_main_parser
assert pip.__version__==sys.argv[2] and pip.__file__.replace('\\','/').startswith(sys.argv[1].replace('\\','/')+'/pip/')
def registry(parser):
    out=[]
    for option in parser._get_all_options():
        if option._short_opts or option._long_opts:
            out.append([option._short_opts,option._long_opts,option.takes_value()])
    return out
names=sorted(name for name in commands_dict if name!='help')
print(json.dumps({'version':pip.__version__,'commands':{name:registry(create_command(name,isolated=True).parser) for name in names},'globals':registry(create_main_parser())},sort_keys=True))
'''
HELP = r'''
import sys
sys.path.insert(0,sys.argv.pop(1))
from pip._internal.cli.main import main
sys.argv=['pip',*sys.argv[1:]]
raise SystemExit(main(sys.argv[1:]))
'''
FLAG = re.compile(r'--[a-z][a-z0-9-]*\Z')
SHORT = re.compile(r'-[A-Za-z0-9]\Z')


def encode_registered(rows):
    """Independently preserve exact long primary, short alias and hidden aliases."""
    flags={}; aliases={}; encoded=[]
    for shorts,longs,takes in rows:
        if type(takes) is not bool or not isinstance(shorts,list) or not isinstance(longs,list) or len(shorts)>1 or not longs or any(not FLAG.fullmatch(s) for s in longs) or any(not SHORT.fullmatch(s) for s in shorts):
            raise ValueError('unsupported native optparse shape')
        canonical=longs[0]
        for name in [*shorts,*longs]:
            if name in flags:raise ValueError('duplicate native parser spelling')
            flags[name]=(canonical,takes)
        for alias in longs[1:]:aliases[alias]=canonical
        encoded.append((shorts[0][1:]+':' if shorts else '')+canonical[2:]+('=' if takes else ''))
    return ' '.join(sorted(encoded,key=lambda x:x.split(':')[-1])), aliases, flags


def native_capture(wheel,version,artifact):
    verify_local_artifact(wheel,artifact)
    with tempfile.TemporaryDirectory() as tmp:
        home=Path(tmp); local=home/artifact['filename'];shutil.copyfile(wheel,local)
        verify_local_artifact(local,artifact)
        env={'HOME':str(home),'USERPROFILE':str(home),'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','PIP_CONFIG_FILE':os.devnull,'PIP_DISABLE_PIP_VERSION_CHECK':'1','PIP_NO_INDEX':'1','PIP_NO_INPUT':'1','NO_COLOR':'1','TERM':'dumb','COLUMNS':'120'}
        def run(code,*words):
            return subprocess.check_output([sys.executable,'-I','-S','-c',code,str(local),*words],cwd=home,env=env,stderr=subprocess.PIPE,timeout=20).decode('utf-8')
        native=json.loads(run(NATIVE,version))
        if native['version']!=version or not 1<=len(native['commands'])<=100:raise ValueError('unexpected pip version/inventory')
        commands={};aliases={};proof={}
        for name,rows in sorted(native['commands'].items()):
            if not re.fullmatch(r'[a-z][a-z0-9-]*',name):raise ValueError('invalid native command name')
            options,extra,flags=encode_registered(rows)
            raw=run(HELP,name,'--help');parsed=parse_help(raw,'pip')
            if not parsed or not all(flags.get(flag)==spec for flag,spec in parsed.items()):
                differences={flag:[spec,flags.get(flag)] for flag,spec in parsed.items() if flags.get(flag)!=spec}
                raise ValueError(f'help/native parser disagreement for {name}: {differences}')
            commands[name]=options;aliases[name]=extra
            proof[name]={'option_spellings':len(flags),'help_option_spellings':len(parsed),'additional_parser_spellings':sorted(flags.keys()-parsed.keys()),
                         'help_sha256':hashlib.sha256(raw.replace(str(home),'<HOME>').encode()).hexdigest(),
                         'parser_options_sha256':hashlib.sha256(json.dumps(flags,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
        globals_rows=[row for row in native['globals'] if not set(row[1])&{'--python','--help','--version'}]
        global_options,_,global_flags=encode_registered(globals_rows)
        # Do not advertise a prefix-local option if any exact command shadows it.
        for name,rows in native['commands'].items():
            _,_,local_flags=encode_registered(rows)
            for flag,spec in global_flags.items():
                if local_flags.get(flag)!=spec:raise ValueError(f'global option shadowed in {name}: {flag}')
    return commands,aliases,global_options,proof


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--wheel',type=Path,required=True);p.add_argument('--version',required=True);p.add_argument('--metadata-dir',type=Path,required=True);p.add_argument('--release-metadata',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    metadata,row,artifacts=expected_artifacts('pip',a.version,a.metadata_dir)
    if len(artifacts)!=1:raise ValueError('expected one exact pip wheel')
    artifact=artifacts[0]; exact_raw=planner.local_bytes(a.release_metadata)
    if planner.parse('pip',exact_raw)!=[(a.version,artifact)]:raise ValueError('exact PyPI metadata differs from captured latest metadata')
    exact_url=f'https://pypi.org/pypi/pip/{a.version}/json'; sources=(artifact['url'],exact_url)
    commands,aliases,global_options,proof=native_capture(a.wheel,a.version,artifact)
    output=a.output_dir;output.mkdir(parents=False,exist_ok=False)
    module='"""Exact pip optparse catalog from checksum-matched official wheel."""\n\n'
    for name,value in [('VERSION',a.version),('OPTIONS',commands),('ALIASES',aliases),('GLOBALS',global_options),('SOURCES',sources)]:module+=name+' = '+pprint.pformat(value,width=115,sort_dicts=True)+'\n\n'
    (output/'pip_catalog.py').write_text(module,encoding='utf-8')
    evidence={'version':a.version,'filename':artifact['filename'],'url':artifact['url'],'sha256':artifact['digest'],'metadata_url':exact_url,'exact_metadata_sha256':hashlib.sha256(exact_raw).hexdigest(),'latest_metadata_sha256':metadata['metadata_sha256'],'commands':proof,'capture':'Native pip optparse registration and literal --help only; no installation or example execution.'}
    (output/'pip-provenance.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(len(commands),sum(r['option_spellings'] for r in proof.values()),'native command prefixes and spellings')


if __name__=='__main__':main()
