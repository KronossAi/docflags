"""Rebuild the Git 2.56.1 catalog from trusted binary help and tagged docs.

Use a trusted Git 2.56.1 binary and a checkout of the exact upstream source
commit. Runs only git init in a temporary empty repository and --help-all for
an explicit command allowlist; never executes documentation examples.
"""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import subprocess
import tempfile
import os
import shutil

COMMIT='03b41523c576f26ad34085378717a0c1b287470f'
COMMANDS=('add','am','archive','branch','checkout','cherry-pick','clean','clone','commit','describe',
          'fetch','grep','init','merge','mv','pull','push','rebase','reset','restore','revert','rm','status',
          'switch','tag','worktree list','worktree add','worktree remove','remote add','remote remove',
          'remote set-url','remote rename','remote show','stash push','stash pop','stash apply',
          'sparse-checkout set','sparse-checkout init','sparse-checkout disable')
ROOT_OPTIONS={'-C':True,'-c':True,'--git-dir':True,'--work-tree':True,'--namespace':True,'--config-env':True,
              '-p':False,'--paginate':False,'-P':False,'--no-pager':False,'--no-replace-objects':False,
              '--no-lazy-fetch':False,'--no-optional-locks':False,'--no-advice':False,'--bare':False}
LONG=re.compile(r'(?:(-[A-Za-z0-9?]), )?--(\[no-\])?([A-Za-z0-9-]+)(?:(\[=[^\]]+\])|( (?:<[^>]+>|\([^)]*\|[^)]*\))))?(?= |$)')
SHORT=re.compile(r'(-[A-Za-z0-9?])(?:( <[^>]+>)|(\[<[^>]+>\]))?')


def parse(raw):
    encoded=[];aliases={};flags={};n=0
    for row in raw.decode().splitlines():
        if not re.match(r'^    -',row):continue
        declaration=re.split(r' {2,}',row.strip(),maxsplit=1)[0];n+=1
        if declaration=='-NUM':continue # numeric count forms are intentionally skipped
        m=LONG.match(row.strip())
        if m:
            short,neg,long,opt,req=m.groups();canon='--'+long;takes=bool(req)
            encoded.append(long+('=' if takes else ''));flags[canon]=(canon,takes)
            if short:aliases[short]=canon;flags[short]=(canon,takes)
            if neg:encoded.append('no-'+long);flags['--no-'+long]=('--no-'+long,False)
            continue
        m=SHORT.fullmatch(declaration)
        if not m:raise ValueError(f'Unrecognized declaration {declaration!r}')
        short,req,opt=m.groups();encoded.append(short+('=' if req else ''));flags[short]=(short,bool(req))
    encoded.extend(['help','help-all']);flags['--help']=('--help',False);flags['--help-all']=('--help-all',False)
    if '-h' not in flags:aliases['-h']='--help';flags['-h']=('--help',False)
    return ' '.join(sorted(set(encoded))),aliases,len(flags),n


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('upstream',type=Path);p.add_argument('--root',type=Path,default=Path('.'));p.add_argument('--git',default='git');args=p.parse_args()
    binary=Path(shutil.which(args.git) or args.git).resolve();upstream=args.upstream.resolve()
    if subprocess.check_output([str(binary),'--version'],text=True).strip()!='git version 2.56.1':raise ValueError('Git version mismatch')
    if subprocess.check_output([str(binary),'-C',str(upstream),'rev-parse','HEAD'],text=True).strip()!=COMMIT:raise ValueError('Upstream commit mismatch')
    commands={};sources={};aliases={};proof={}
    with tempfile.TemporaryDirectory() as work:
        env={'HOME':work,'PATH':os.environ['PATH'],'LC_ALL':'C','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0'}
        subprocess.run([str(binary),'init','-q'],cwd=work,env=env,check=True)
        for command in COMMANDS:
            name='git '+command
            result=subprocess.run([str(binary),*command.split(),'--help-all'],capture_output=True,cwd=work,env=env,timeout=10)
            raw=result.stdout+result.stderr
            if not raw.startswith(b'usage:'):raise ValueError(f'Unexpected help for {name}')
            commands[name],aliases[name],size,n=parse(raw)
            doc=f'Documentation/git-{command.split()[0]}.adoc'
            sources[name]=(f'https://github.com/git/git/blob/{COMMIT}/{doc}',f'https://github.com/git/git/blob/{COMMIT}/parse-options.c')
            proof[name]={'help_sha256':hashlib.sha256(raw).hexdigest(),'help_option_rows':n,'option_spellings':size,'doc_sha256':hashlib.sha256((upstream/doc).read_bytes()).hexdigest()}
    metadata={'commands':commands,'aliases':aliases,'sources':sources}
    (args.root/'docflags_git_presets.py').write_text('"""Git 2.56.1 option inventory from upstream --help-all and exact tagged docs."""\n\nGIT_PRESETS = '+pprint.pformat({'git-2.56.1':metadata},width=112,sort_dicts=True)+'\n\n# Git root options are prefix-local, not leaf flags.\nGIT_ROOT_OPTIONS = '+pprint.pformat({k:(k,v) for k,v in ROOT_OPTIONS.items()},width=112,sort_dicts=True)+'\n')
    (args.root/'fixtures/presets/git-provenance.json').write_text(json.dumps({'version':'2.56.1','tag':'v2.56.1','source_commit':COMMIT,'capture':'LC_ALL=C git <explicit command> --help-all in an empty temporary repository; no documentation commands executed','binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'commands':proof},indent=2,sort_keys=True)+'\n')
    print(len(commands),sum(x['option_spellings'] for x in proof.values()))


if __name__=='__main__':main()
