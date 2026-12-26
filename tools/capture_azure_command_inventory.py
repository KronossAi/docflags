"""Capture exact Azure built-in group child inventories and rejection controls.

The official CLI module registration table is read in an isolated configuration.
Only fixed help invocations are dispatched. Extensions and callable parents are
not closed scopes; no cloud command handler or documentation example is run.
"""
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

ABSENT='docflags-absent-child-5894'


def worker(group):
    from azure.cli.core import get_default_cli
    from azure.cli.core.commands import ExtensionCommandSource
    from azure.cli.core.commands.events import EVENT_INVOKER_PRE_LOAD_ARGUMENTS, EVENT_INVOKER_POST_LOAD_ARGUMENTS
    from knack.events import EVENT_INVOKER_POST_CMD_TBL_CREATE
    ctx=get_default_cli()
    ctx.invocation=ctx.invocation_cls(cli_ctx=ctx,parser_cls=ctx.parser_cls,commands_loader_cls=ctx.commands_loader_cls,help_cls=ctx.help_cls)
    loader=ctx.invocation.commands_loader
    loader.load_command_table([group])
    loader.command_table={k:v for k,v in loader.command_table.items() if k==group or k.startswith(group+' ')}
    ctx.invocation.data['command_string']=''
    loader.command_name=None
    ctx.raise_event(EVENT_INVOKER_PRE_LOAD_ARGUMENTS,commands_loader=loader)
    loader.load_arguments(None)
    ctx.raise_event(EVENT_INVOKER_POST_LOAD_ARGUMENTS,commands_loader=loader)
    ctx.raise_event(EVENT_INVOKER_POST_CMD_TBL_CREATE,commands_loader=loader)
    ctx.invocation.parser.load_command_table(loader)
    entries={k:v for k,v in loader.command_table.items() if k==group or k.startswith(group+' ')}
    if not entries or group in entries or any(isinstance(v.command_source,ExtensionCommandSource) for v in entries.values()):
        raise ValueError('group not verified as built-in non-callable parent')
    if any(not re.fullmatch(r'[a-z0-9][a-z0-9_-]*(?: [a-z0-9][a-z0-9_-]*)+',key) for key in entries):
        raise ValueError('unsupported registered command spelling')
    return sorted(entries)


def capture(wheels):
    verify_wheels(wheels)
    result={};omitted={}
    with tempfile.TemporaryDirectory() as home:
        env={'HOME':home,'AZURE_CONFIG_DIR':home,'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8',
             'AZURE_CORE_COLLECT_TELEMETRY':'no','AZURE_EXTENSION_USE_DYNAMIC_INSTALL':'no','AZURE_CORE_NO_COLOR':'true'}
        def cli(*words):
            return subprocess.run([sys.executable,'-m','azure.cli',*words],env=env,cwd=home,
                                  stdin=subprocess.DEVNULL,capture_output=True,timeout=30)
        for group in GROUPS:
            if group=='rest':continue
            metadata=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker',group],env=env,cwd=home,capture_output=True,timeout=30)
            if metadata.returncode:
                omitted[group]='registration not verified';continue
            registered=json.loads(metadata.stdout);children=sorted({x.split()[1] for x in registered})
            good=cli(group,'--help');bad=cli(group,ABSENT,'--help')
            if good.returncode or not bad.returncode or ABSENT.encode() not in bad.stderr+bad.stdout:
                omitted[group]='native rejection control not verified';continue
            # Visible help children must be included in the registration table;
            # hidden built-ins are retained in the table rather than rejected.
            visible=set();active=False
            for line in good.stdout.decode().splitlines():
                if line in ('Subgroups:','Commands:'):active=True;continue
                if line and not line.startswith(' '):active=False
                if active and (m:=re.match(r'^    ([a-z0-9][a-z0-9_-]*)\s+:',line)):visible.add(m[1])
            if not visible or not visible<=set(children):
                omitted[group]='visible help differs from registration';continue
            result['az '+group]={'registered_leaves':len(registered),'registered_path_sha256':hashlib.sha256(json.dumps(registered,separators=(',',':')).encode()).hexdigest(),
                                  'children':children,'visible_help_children':sorted(visible),'native_unknown_help_exit':bad.returncode,
                                  'native_help_sha256':hashlib.sha256(good.stdout).hexdigest()}
            print('az '+group,len(children),flush=True)
    return {'version':VERSION,'wheel_sha256':WHEELS,'definition':'Closed built-in immediate child sets from the exact native registration tables. Fixed unknown-child help calls rejected in an empty extension-disabled configuration. Runtime extensions, parent options and nested scopes are not inferred.','unknown_control':ABSENT,'groups':result,'omitted':omitted}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--worker');p.add_argument('--wheels',type=Path);p.add_argument('--output',type=Path);a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.worker)));return
    if not a.wheels or not a.output:p.error('--wheels and --output required')
    r=capture(a.wheels.resolve());a.output.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')

if __name__=='__main__':main()
