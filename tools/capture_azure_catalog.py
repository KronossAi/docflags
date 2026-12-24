"""Capture Azure CLI metadata without dispatching handlers or parsing user arguments.

Run against SHA-verified official azure-cli and azure-cli-core wheels in a
fresh isolated HOME/AZURE_CONFIG_DIR, no credentials or registered extensions.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

VERSION = '2.94.1'
WHEELS = {
    'azure_cli': '51d79175ffeef3dbb4abe4aba16d0cd951dd128a892aa4a2331179119b679b98',
    'azure_cli_core': 'c8ac8b157754aa888151d528ab650a667422d9bb3d83e162e603d4db8344ed30',
}
GROUPS = ('account','acr','ad','aks','appconfig','appservice','container','cosmosdb',
          'deployment','disk','eventgrid','eventhubs','functionapp','group','identity',
          'keyvault','monitor','network','policy','redis','resource','role','servicebus',
          'sql','storage','vm','vmss','webapp','tag','lock','rest')
PROBES = {'vm':'vm create','storage':'storage blob upload','aks':'aks create',
          'network':'network vnet create','group':'group create','acr':'acr create',
          'functionapp':'functionapp create','webapp':'webapp create','keyvault':'keyvault create',
          'account':'account show','deployment':'deployment group create','sql':'sql server create'}


def verify_wheels(directory):
    for dist, expected in WHEELS.items():
        wheel = directory / f'{dist}-{VERSION}-py3-none-any.whl'
        if hashlib.sha256(wheel.read_bytes()).hexdigest() != expected:
            raise ValueError(f'wheel SHA-256 mismatch: {dist}')
        installed = importlib.metadata.distribution(dist.replace('_','-'))
        if installed.version != VERSION:
            raise ValueError(f'installed version mismatch: {dist}')
        with zipfile.ZipFile(wheel) as archive:
            for name in archive.namelist():
                if name.startswith('azure/cli/') and name.endswith('.py'):
                    if archive.read(name) != installed.locate_file(name).read_bytes():
                        raise ValueError(f'installed source mismatch: {name}')


def flags(parser):
    if not parser.allow_abbrev:
        raise ValueError('unexpected parser abbreviation policy')
    result = {}
    for action in parser._actions:
        names = action.option_strings
        if not names:
            continue
        canonical = next((name for name in names if name.startswith('--')), names[0])
        takes = action.nargs not in (0, '?', '*')
        for name in names:
            result[name] = (canonical, takes)
    return result


def capture(scope, exact=False):
    from azure.cli.core import get_default_cli
    from azure.cli.core.commands.events import EVENT_INVOKER_PRE_LOAD_ARGUMENTS, EVENT_INVOKER_POST_LOAD_ARGUMENTS
    from azure.cli.core.commands import ExtensionCommandSource
    from knack.events import EVENT_INVOKER_POST_CMD_TBL_CREATE
    ctx = get_default_cli()
    ctx.invocation = ctx.invocation_cls(cli_ctx=ctx, parser_cls=ctx.parser_cls,
        commands_loader_cls=ctx.commands_loader_cls, help_cls=ctx.help_cls)
    inv = ctx.invocation
    loader = inv.commands_loader
    loader.load_command_table(scope.split())
    if exact:
        loader.command_table = {scope: loader.command_table[scope]}
    else:
        loader.command_table = {k:v for k,v in loader.command_table.items()
                                if k == scope or k.startswith(scope+' ')}
    if not loader.command_table:
        raise ValueError('empty command table')
    if any(isinstance(v.command_source, ExtensionCommandSource) for v in loader.command_table.values()):
        raise ValueError('external extension command encountered')
    inv.data['command_string'] = scope if exact else ''
    loader.command_name = scope if exact else None
    ctx.raise_event(EVENT_INVOKER_PRE_LOAD_ARGUMENTS, commands_loader=loader)
    loader.load_arguments(scope if exact else None)
    ctx.raise_event(EVENT_INVOKER_POST_LOAD_ARGUMENTS, commands_loader=loader)
    ctx.raise_event(EVENT_INVOKER_POST_CMD_TBL_CREATE, commands_loader=loader)
    inv.parser.load_command_table(loader)
    # The actual leaf parser registers global flags too. Do not infer prefix
    # routing: Azure's command discovery stops at the first option token.
    leaves, malformed = {}, []
    for key, command_parser in sorted(inv.parser.subparser_map.items()):
        options = flags(command_parser)
        if any(any(c.isspace() or c in ':=' for c in spelling) or spelling.startswith('---')
               or spelling in {'-', '--'} for spelling in options):
            malformed.append(key)
            continue
        leaves['az '+key] = options
    return {'leaves': leaves, 'omitted': sorted(set(loader.command_table)-set(inv.parser.subparser_map)),
            'unrepresentable_options': malformed}


def encode(options):
    return ' '.join((canon[2:] if canon.startswith('--') else canon)+('=' if takes else '')
                    for spelling,(canon,takes) in sorted(options.items()) if spelling==canon)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('.'))
    parser.add_argument('--wheels',type=Path)
    parser.add_argument('--worker')
    parser.add_argument('--exact',action='store_true')
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.worker:
        args.output.write_text(json.dumps(capture(args.worker,args.exact),sort_keys=True))
        return
    if not args.wheels:
        parser.error('--wheels required')
    verify_wheels(args.wheels)
    leaves, skipped, omitted, probes, malformed = {}, {}, {}, {}, {}
    with tempfile.TemporaryDirectory() as work:
        result = Path(work)/'result.json'
        def run(scope,exact=False):
            result.unlink(missing_ok=True)
            cmd = [sys.executable,str(Path(__file__).resolve()),'--worker',scope,'--output',str(result)]
            if exact:
                cmd.append('--exact')
            completed = subprocess.run(cmd,capture_output=True,text=True,timeout=90)
            if completed.returncode:
                error = completed.stderr.strip().splitlines()[-1] if completed.stderr.strip() else 'worker failed'
                raise ValueError(error[:180])
            return json.loads(result.read_text())
        for group in GROUPS:
            try:
                data = run(group)
                candidates = data['leaves']
                probe = PROBES.get(group, next(iter(candidates)).removeprefix('az '))
                if 'az '+probe not in candidates:
                    raise ValueError('probe absent')
                exact = run(probe,True)['leaves']
                if exact != {'az '+probe:candidates['az '+probe]}:
                    raise ValueError('bulk/exact parser registration mismatch')
                probes[probe] = len(exact['az '+probe])
                omitted[group] = data['omitted']
                malformed[group] = data['unrepresentable_options']
                leaves.update(candidates)
            except (ValueError, KeyError, subprocess.TimeoutExpired) as exc:
                skipped[group] = str(exc)
            print(group, len(leaves), skipped.get(group,''), flush=True)
    if not leaves:
        raise ValueError('no scopes captured')
    common = dict(next(iter(leaves.values())))
    common = {f:spec for f,spec in common.items() if all(v.get(f)==spec for v in leaves.values())}
    commands = {k:encode({f:spec for f,spec in v.items() if f not in common}) for k,v in sorted(leaves.items())}
    aliases = {k:{f:canon for f,(canon,_) in sorted(v.items()) if f!=canon and f not in common} for k,v in sorted(leaves.items())}
    common_aliases = {f:canon for f,(canon,_) in sorted(common.items()) if f!=canon}
    sources = (f'https://pypi.org/project/azure-cli/{VERSION}/#files',f'https://pypi.org/project/azure-cli-core/{VERSION}/#files')
    text = '"""Generated Azure CLI registered parser options, no command dispatch."""\n\n'
    text += 'COMMON = '+repr(encode(common))+'\nCOMMON_ALIASES = '+repr(common_aliases)+'\n'
    # Reuse identical leaf scopes to keep the embedded WASM wheel small.
    for name,obj in [('LOCAL',commands),('ALIASES',aliases)]:
        unique, refs = {}, {}
        for key, value in obj.items():
            sig = tuple(value.items()) if isinstance(value,dict) else value
            refs[key] = unique.setdefault(sig, len(unique))
        values = [dict(sig) for sig in unique] if name=='ALIASES' else list(unique)
        text += name+'_VALUES = '+repr(values)+'\n'
        text += name+'_IDS = {\n'+''.join(f'    {k!r}: {v!r},\n' for k,v in refs.items())+'}\n'
        text += name+' = {k: '+name+'_VALUES[i] for k,i in '+name+'_IDS.items()}\n'
    text += f'SOURCE = {sources!r}\nAZURE_PRESETS = {{"azure-cli-{VERSION}": {{"commands": {{k: COMMON + " " + v for k,v in LOCAL.items()}}, "aliases": {{k: {{**COMMON_ALIASES, **v}} for k,v in ALIASES.items()}}, "sources": {{k: SOURCE for k in LOCAL}}}}}}\n'
    (args.root/'docflags_azure_presets.py').write_text(text)
    proof = {'version':VERSION,'wheel_sha256':WHEELS,'knack_version':importlib.metadata.version('knack'),
             'requested_scopes':GROUPS,'skipped_scopes':skipped,'omitted_parser_commands':omitted,'unrepresentable_parser_commands':malformed,'exact_probe_spelling_counts':probes,
             'commands':{k:len(v) for k,v in sorted(leaves.items())},
             'flag_inventory_sha256':hashlib.sha256(json.dumps(leaves,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
             'capture':'Actual leaf parser construction only, bulk scope checked against one exact parser per retained group. No command handler, argument validator or completion executed.'}
    (args.root/'fixtures/presets/azure-provenance.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
    print(len(leaves),sum(len(v) for v in leaves.values()),'skipped',len(skipped))


if __name__ == '__main__':
    main()
