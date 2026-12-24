"""Capture Yarn 4.19.0 built-in command usage from its verified npm archive.

Run only the official distribution's --version and --help in an isolated HOME
with network and telemetry disabled. Exclude opaque command wrappers.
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
import shutil

VERSION='4.19.0'
ARCHIVE_HASH='96a5c3ec72472c44e16042caded154ad4c5cf267ab42ed337a9aa1f501a4f735'
SKIP={'yarn workspace','yarn exec','yarn node'}


def capture(archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=ARCHIVE_HASH:raise ValueError('Yarn archive hash mismatch')
    with tempfile.TemporaryDirectory() as name:
        work=Path(name)
        with tarfile.open(archive) as tar:tar.extractall(work,filter='data')
        home=work/'home';home.mkdir();binary=work/'package/bin/yarn.js';node=shutil.which('node')
        if node is None:raise ValueError('Node is needed for capture')
        env={'HOME':str(home),'PATH':'/usr/bin:/bin','YARN_ENABLE_NETWORK':'false','YARN_ENABLE_TELEMETRY':'false'}
        def help_(*args):return subprocess.check_output([node,str(binary),*args],cwd=home,env=env,text=True,timeout=30)
        if help_('--version').strip()!=VERSION:raise ValueError('Yarn version mismatch')
        root=help_('--help')
        if 'yarn add' not in help_('--cwd',str(home),'add','--help') or 'yarn add' not in help_('--cwd='+str(home),'add','--help'):
            raise ValueError('Yarn root --cwd help route changed')
        return root,hashlib.sha256(binary.read_bytes()).hexdigest(),help_('create','--help')


def emit(root,help_text,binary_hash,create_help):
    root_hash=hashlib.sha256(help_text.encode()).hexdigest()
    # create is a registered hidden alias of dlx; its individual help attests
    # the exact declarations even though the general command list omits it.
    extra=[]
    for row in create_help.splitlines():
        if re.match(r'^  --?|^  -[A-Za-z0-9?]',row):
            declaration=re.split(r' {2,}',row.strip(),maxsplit=1)[0]
            extra.append('['+declaration+']')
    if '$ yarn create <command> ...' not in create_help or not extra:raise ValueError('Yarn create help changed')
    help_text += '\n  yarn create '+ ' '.join(extra) + ' <command> ...\n'
    by_command={};rows={};skipped=[]
    for line in help_text.splitlines():
        if not line.startswith('  yarn '):continue
        usage=line.strip();m=re.match(r'(yarn(?: [a-z][a-z-]*)+)(?= |$)',usage)
        if m is None:raise ValueError(f'Unexpected command usage: {usage}')
        key=m.group(1)
        if key in SKIP:skipped.append(key);continue
        flags=by_command.setdefault(key,{'--help':('--help',False),'-h':('--help',False)})
        rows.setdefault(key,[]).append(usage)
        for group in re.findall(r'\[([^\]]+)\]',usage):
            if not group.startswith('-'):continue
            m=re.fullmatch(r'(?:(-[A-Za-z0-9?]),)?(--[a-zA-Z0-9][\w-]*)(?: (#[0-9]+))?',group)
            if not m:raise ValueError(f'Unrecognized option group: {group}')
            short,long,value=m.groups();spec=(long,bool(value));flags[long]=spec
            if short:flags[short]=spec
    commands={};aliases={};sources={};proof={}
    for key,flags in sorted(by_command.items()):
        commands[key]=' '.join((canonical[2:] if canonical.startswith('--') else canonical)+('=' if takes else '') for f,(canonical,takes) in sorted(flags.items()) if f==canonical)
        aliases[key]={f:canonical for f,(canonical,_) in flags.items() if f!=canonical}
        sources[key]=(f'https://registry.npmjs.org/@yarnpkg/cli-dist/-/cli-dist-{VERSION}.tgz','https://yarnpkg.com/cli/'+ '/'.join(key.split()[1:]))
        proof[key]={'option_spellings':len(flags),'usage_rows':rows[key]}
    data={'commands':commands,'aliases':aliases,'sources':sources}
    (root/'docflags_yarn_presets.py').write_text('"""Yarn 4.19.0 usage declarations from exact verified distribution."""\n\nYARN_PRESETS = '+pprint.pformat({f'yarn-{VERSION}':data},width=112,sort_dicts=True)+'\n')
    evidence={'version':VERSION,'archive_sha256':ARCHIVE_HASH,'binary_sha256':binary_hash,'root_help_sha256':root_hash,'create_help_sha256':hashlib.sha256(create_help.encode()).hexdigest(),'skipped_payload_wrappers':sorted(set(skipped)),'commands':proof,'capture':'Verified official Yarn --help, grouped overloaded command usage; no CLI operations. Both --cwd help forms verified.'}
    (root/'fixtures/presets/yarn-provenance.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
    print(len(commands),sum(x['option_spellings'] for x in proof.values()),'skipped',skipped)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--root',type=Path,default=Path('.'));a=p.parse_args();emit(a.root,*capture(a.archive.resolve()))


if __name__=='__main__':main()
