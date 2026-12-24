"""Capture stable Cargo 1.101.0 built-in help from the verified Rust component.

Only --version, --help and an explicit allowlist of built-in help invocations
run in an isolated HOME with offline configuration. No examples, builds,
registry actions, or external subcommands are executed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import subprocess
import tarfile
import tempfile

VERSION='1.101.0'
COMMIT='6b5fa4792519f6f5da5af5cc67d7f00ae8170532'
ARCHIVE_HASH='3e345d27736d3fd84da125f6d9023c493bceaa3a8a6d5007cb3988a28fbca20e'
COMMANDS=['add','bench','build','check','clean','doc','fetch','fix','generate-lockfile','info','init','install','locate-project','login','logout','metadata','new','owner','package','pkgid','publish','remove','report future-incompatibilities','run','rustc','rustdoc','search','test','tree','uninstall','update','vendor','yank','b','c','d','r','rm','t']
ALIASES={'b':'build','c':'check','d':'doc','r':'run','rm':'remove','t':'test'}
LONG=re.compile(r'^\s{2,}(?:(-[A-Za-z0-9?]),\s+)?(--[A-Za-z0-9][\w-]*)(?:\.\.\.)?(?:\s+(\[?<[^>]+>\]?)(?:\.\.\.)?)?(?=\s|$)')
SHORT=re.compile(r'^\s{2,}(-[A-Za-z0-9?])(?:\s+(\[?<[^>]+>\]?)(?:\.\.\.)?)?(?=\s|$)')


def parse(help_text):
    flags={}
    for row in help_text.splitlines():
        if not re.match(r'^\s{2,}--?[A-Za-z0-9?]',row):continue
        m=LONG.match(row)
        if m:
            short,long,value=m.groups();takes=bool(value and not value.startswith('['));flags[long]=(long,takes)
            if short:flags[short]=(long,takes)
            continue
        m=SHORT.match(row)
        if not m:raise ValueError(f'Unrecognized declaration {row!r}')
        short,value=m.groups();flags[short]=(short,bool(value and not value.startswith('[')))
    return flags


def capture(archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=ARCHIVE_HASH:raise ValueError('Cargo archive hash mismatch')
    with tempfile.TemporaryDirectory() as name:
        work=Path(name);binary=work/'cargo'
        with tarfile.open(archive) as tar:
            members=[m for m in tar.getmembers() if m.isfile() and m.name.endswith('/cargo/bin/cargo')]
            if len(members)!=1:raise ValueError('Missing Cargo binary')
            binary.write_bytes(tar.extractfile(members[0]).read());binary.chmod(0o755)
        env={'HOME':name,'CARGO_HOME':str(work/'home'),'PATH':'/usr/bin:/bin','TERM':'dumb','LC_ALL':'C','CARGO_NET_OFFLINE':'true'}
        version=subprocess.check_output([str(binary),'--version'],cwd=work,env=env,text=True).strip()
        if version!='cargo 1.101.0 (6b5fa4792 2026-12-16)':raise ValueError('Cargo version mismatch')
        output={}
        for command in ['',*COMMANDS]:
            text=subprocess.check_output([str(binary),*command.split(),'--help'],cwd=work,env=env,text=True,timeout=10)
            if 'Usage:' not in text:raise ValueError(f'Missing help for {command}')
            output[command]=text
        return output,hashlib.sha256(binary.read_bytes()).hexdigest()


def emit(root,output,binary_hash):
    commands={};aliases={};sources={};proof={};flags_by_name={}
    for command in COMMANDS:
        name='cargo '+command;flags=parse(output[command]);flags_by_name[command]=flags
        commands[name]=' '.join((canonical[2:] if canonical.startswith('--') else canonical)+('=' if takes else '') for spelling,(canonical,takes) in sorted(flags.items()) if spelling==canonical)
        aliases[name]={spelling:canonical for spelling,(canonical,takes) in flags.items() if spelling!=canonical}
        canonical=ALIASES.get(command,command)
        sources[name]=(f'https://static.rust-lang.org/dist/2026-12-24/cargo-{VERSION}-x86_64-unknown-linux-gnu.tar.xz',f'https://github.com/rust-lang/cargo/tree/{COMMIT}/src/bin/cargo/commands',f'https://doc.rust-lang.org/{VERSION}/cargo/commands/cargo-{canonical.replace(" ","-")}.html')
        proof[name]={'help_sha256':hashlib.sha256(output[command].encode()).hexdigest(),'option_spellings':len(flags),'canonical':canonical}
    for alias,canonical in ALIASES.items():
        if flags_by_name[alias]!=flags_by_name[canonical]:raise ValueError(f'Alias option mismatch: {alias}')
    root_options={k:v for k,v in parse(output['']).items() if k not in {'--help','-h','--version','-V','--list','--explain'}}
    data={'commands':commands,'aliases':aliases,'sources':sources}
    (root/'docflags_cargo_presets.py').write_text('"""Cargo 1.101.0 help facts captured from verified Rust component."""\n\nCARGO_PRESETS = '+pprint.pformat({f'cargo-{VERSION}':data},width=112,sort_dicts=True)+'\n\nCARGO_ROOT_OPTIONS = '+pprint.pformat(root_options,width=112,sort_dicts=True)+'\n')
    evidence={'version':VERSION,'source_commit':COMMIT,'archive_sha256':ARCHIVE_HASH,'binary_sha256':binary_hash,'root_help_sha256':hashlib.sha256(output[''].encode()).hexdigest(),'commands':proof,'capture':'Official binary --help only with isolated HOME and offline mode; aliases independently captured.'}
    (root/'fixtures/presets/cargo-provenance.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
    print(len(commands),sum(x['option_spellings'] for x in proof.values()))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--root',type=Path,default=Path('.'));a=p.parse_args();emit(a.root,*capture(a.archive.resolve()))


if __name__=='__main__':main()
