"""Capture the pinned ansible-core parser inventory without executing tasks.

Use the verified official wheel in an isolated HOME and environment. Only
construct CLI parsers; never call run(), parse_args(), or a playbook.
"""
import argparse
import importlib
import json
from pathlib import Path
import pprint

VERSION = '2.21.7'
WHEEL_HASH = '82ceaded82b8a4de1b7a76c3eb04014b99c009bb85c5f07c0288ab58fbdb719e'
CLIS = {'ansible': ('adhoc', 'AdHocCLI'), 'ansible-playbook': ('playbook', 'PlaybookCLI'),
        'ansible-inventory': ('inventory', 'InventoryCLI'), 'ansible-config': ('config', 'ConfigCLI'),
        'ansible-doc': ('doc', 'DocCLI'), 'ansible-galaxy': ('galaxy', 'GalaxyCLI'),
        'ansible-vault': ('vault', 'VaultCLI'), 'ansible-pull': ('pull', 'PullCLI'),
        'ansible-console': ('console', 'ConsoleCLI')}


def collect(parser):
    flags = {}
    for action in parser._actions:
        names = action.option_strings
        if not names:
            continue
        canonical = next((name for name in names if name.startswith('--')), names[0])
        takes = action.nargs not in (0, '?', '*')
        for name in names:
            if name in flags and flags[name] != (canonical, takes):
                raise ValueError(f'Conflicting registration: {name}')
            flags[name] = (canonical, takes)
    return flags


def capture():
    from ansible.release import __version__
    if __version__ != VERSION:
        raise ValueError('ansible-core version mismatch')
    leaves, drops = {}, {}
    def walk(parser, key, inherited):
        flags = collect(parser)
        subs = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
        if not subs:
            leaves[key] = flags
            drops[key] = inherited
            return
        available = {name: spec for name,spec in flags.items() if name not in {'--help','-h','--version'}}
        for action in subs:
            for name, child in action.choices.items():
                walk(child,key+(name,),{**inherited,len(key):available})
    for name,(module, cls) in CLIS.items():
        cli = getattr(importlib.import_module('ansible.cli.'+module),cls)([name])
        cli.init_parser()
        walk(cli.parser,(name,),{})
    return leaves,drops


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path('.'));args=p.parse_args()
    leaves,drops=capture();commands={};aliases={};sources={}
    for key, flags in sorted(leaves.items()):
        name=' '.join(key)
        commands[name]=' '.join((canon[2:] if canon.startswith('--') else canon)+('=' if takes else '') for spell,(canon,takes) in sorted(flags.items()) if spell==canon)
        aliases[name]={spell:canon for spell,(canon,_) in flags.items() if spell!=canon}
        sources[name]=(f'https://pypi.org/project/ansible-core/{VERSION}/#files',f'https://docs.ansible.com/projects/ansible/latest/cli/{key[0]}.html')
    metadata={'commands':commands,'aliases':aliases,'sources':sources}
    (args.root/'docflags_ansible_presets.py').write_text('"""Pinned ansible-core CLI parser metadata; no playbooks or tasks executed."""\n\nANSIBLE_PRESETS = '+pprint.pformat({f'ansible-core-{VERSION}':metadata},width=112,sort_dicts=True)+'\n\nANSIBLE_DROP_ROUTES = '+pprint.pformat({key:v for key,v in drops.items() if v},width=112,sort_dicts=True)+'\n',encoding='utf-8')
    proof={'version':VERSION,'wheel_sha256':WHEEL_HASH,'commands':{' '.join(k):len(v) for k,v in sorted(leaves.items())},'capture':'CLI argparse parser construction only in isolated HOME; no task execution.'}
    (args.root/'fixtures/presets/ansible-provenance.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(len(leaves),sum(len(f) for f in leaves.values()))


if __name__=='__main__':main()
