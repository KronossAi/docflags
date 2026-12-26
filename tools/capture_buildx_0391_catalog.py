"""Capture Buildx 0.39.1's normal explicit plugin command tree, help only.

The executable is checksum-pinned and the exact source tag is verified. No
Docker socket, builder, registry, build or documentation example is used.
Only explicit docker buildx routes are claimed; Docker CLI forwarding aliases
and experimental commands need separate evidence and are intentionally excluded.
"""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.capture_buildx_catalog import HIDDEN as OLDER_HIDDEN, encode, parse_rows

SHA='903090816da68f8bc1a2ff5346dd163a5adacfce4548d003c75df42cd47a9bf4'
COMMIT='334b63fe2bb0f0e89a8fd067704a0d113f57ec25'
BINARY_URL='https://github.com/docker/buildx/releases/download/v0.39.1/buildx-v0.39.1.linux-amd64'
SOURCE_URL='https://github.com/docker/buildx/blob/'+COMMIT+'/'
PARENT='history inspect'
# These older spellings remain explicitly registered in the new exact sources;
# source-matched hidden probes below verify each one again on the new binary.
HIDDEN={name:dict(flags) for name,flags in OLDER_HIDDEN.items()}
HIDDEN['policy eval']={'--filename':('--file',True,'sample.toml')}
EXPECTED_GROUPS={'','dap','history','history inspect','imagetools','policy'}
EXPECTED_LEAVES={'bake','build','create','dap build','dial-stdio','du','history export','history import','history inspect attachment','history logs','history ls','history open','history rm','history trace','imagetools create','imagetools inspect','inspect','ls','policy eval','policy test','prune','rm','stop','use','version'}

def sha(raw):return hashlib.sha256(raw).hexdigest()

def capture(binary,source):
    if sha(binary.read_bytes())!=SHA:raise ValueError('wrong official Buildx 0.39.1 binary')
    if subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()!=COMMIT:raise ValueError('wrong Buildx source tag')
    if subprocess.check_output(['git','-C',str(source),'status','--porcelain','--untracked-files=no'],text=True).strip():raise ValueError('modified Buildx source')
    # The source-attested exceptional shapes are checked against exact files.
    special={'build':'commands/build.go','bake':'commands/bake.go','create':'commands/create.go','prune':'commands/prune.go','ls':'commands/ls.go','version':'commands/version.go','policy eval':'commands/policy/eval.go'}
    source_text={name:(source/file).read_text() for name,file in special.items()}
    for name,flags in HIDDEN.items():
        for spelling,(canonical,takes,value) in flags.items():
            if spelling.startswith('--') and spelling!='--builder' and '"'+spelling[2:]+'"' not in source_text[name]:raise ValueError('hidden declaration absent: '+name+' '+spelling)
            if spelling=='--builder' and 'HideInheritedFlags(cmd, "builder")' not in source_text[name]:raise ValueError('hidden inherited builder not attested')
    for name in ('build','bake'):
        if 'flags.Lookup("check").NoOptDefVal = "true"' not in source_text[name]:raise ValueError('optional check arity source absent')
    with tempfile.TemporaryDirectory() as home:
        env={'HOME':home,'DOCKER_CONFIG':home,'PATH':'/usr/bin:/bin','LC_ALL':'C','DOCKER_HOST':'unix:///nonexistent-docflags.sock','BUILDX_EXPERIMENTAL':'0'}
        def help_only(*args):return subprocess.check_output([str(binary),*args,'--help'],env=env,cwd=home,timeout=10).decode().replace(str(binary),'buildx').replace(home,'<HOME>')
        def probe(args):return subprocess.run([str(binary),*args,'--help'],env=env,cwd=home,timeout=10,capture_output=True)
        version=subprocess.check_output([str(binary),'version'],env=env,cwd=home,timeout=10).decode().strip()
        if 'v0.39.1 '+COMMIT not in version:raise ValueError('unexpected binary version')
        pending=[()];groups={};leaves={};experimental=[]
        while pending:
            path=pending.pop();name=' '.join(path);raw=help_only(*path);active=False;children=[]
            for line in raw.splitlines():
                if line=='Available Commands:':active=True;continue
                if not line.startswith('  '):active=False
                if active and (m:=re.match(r'^  ([a-z][a-z-]*)\s+\S',line)) and m[1]!='help':
                    if '(EXPERIMENTAL)' in line:experimental.append(' '.join(path+(m[1],)));continue
                    children.append(path+(m[1],))
            if children:groups[name]=raw;pending.extend(children)
            else:leaves[name]=raw
            if len(groups)+len(leaves)>100:raise ValueError('command tree limit')
        if set(leaves)!=EXPECTED_LEAVES or set(groups)!=EXPECTED_GROUPS:raise ValueError('unexpected command tree')
        if 'RunE: func' not in (source/'commands/history/inspect.go').read_text():raise ValueError('callable parent is not attested')
        global_flags,root_rows=parse_rows(groups['']);global_flags={k:v for k,v in global_flags.items() if k not in {'--help','-h'}}
        commands={};aliases={};sources={};routes={};proof={};abstained=[]
        for name,raw in sorted({**leaves,PARENT:groups[PARENT]}.items()):
            reject=probe([*name.split(),'--docflags-0391-absent'])
            if reject.returncode==0 or b'unknown flag: --docflags-0391-absent' not in reject.stdout+reject.stderr:
                abstained.append(name);continue
            flags,rows=parse_rows(raw)
            for spelling,(canonical,takes,value) in HIDDEN.get(name,{}).items():
                words=[spelling,value] if not spelling.startswith('--') and takes else [spelling+'='+value]
                native=probe([*name.split(),*words])
                if native.returncode or b'Usage:' not in native.stdout:raise ValueError('hidden option not accepted: '+name+' '+spelling)
                flags[spelling]=(canonical,takes)
            if name in ('build','bake'):
                if flags.get('--check')!=('--check',False):raise ValueError('unexpected optional --check arity')
                native=probe([name,'--check','--docflags-0391-absent'])
                if not native.returncode or b'unknown flag: --docflags-0391-absent' not in native.stdout+native.stderr:raise ValueError('optional --check swallowed option')
            paths=['docker buildx '+name]
            if name in ('build','bake'):
                alias={'build':'b','bake':'f'}[name]
                if f'  {name}, {alias}' not in raw or help_only(alias)!=raw:raise ValueError('alias differs')
                paths.append('docker buildx '+alias)
            options,long_aliases=encode(flags);allowed=sorted(k for k,v in global_flags.items() if flags.get(k)==v)
            # Hidden builder flag is registered as local shadow on these
            # leaves; root placement is still independently checked below.
            for path in paths:
                commands[path]=options;aliases[path]=long_aliases;sources[path]=(BINARY_URL,SOURCE_URL+'commands/root.go')+((SOURCE_URL+special[name],) if name in special else ())
                routes[path]={i:allowed for i in range(2,len(path.split()))}
            proof[name]={'help_sha256':sha(raw.encode()),'declarations':rows,'hidden':HIDDEN.get(name,{}),'option_spellings':len(flags),'paths':paths,'native_unknown_rejected':True}
        # Verify the two reported held-out spelling differences without running a build.
        for name,words in (('build',['--resource','memory=2g']),('bake',['--jobs','2'])):
            if name not in proof:raise ValueError('required target absent from verified catalog')
            for args in ([name,*words],['--builder','sample',name,*words]):
                r=probe(args)
                if r.returncode or b'Usage:' not in r.stdout:raise ValueError('new option or persistent routing probe failed')
        nested=probe(['--builder','sample','history','--debug','inspect','attachment'])
        if nested.returncode or b'Usage:' not in nested.stdout:raise ValueError('nested inherited flag probe failed')
    sources_evidence={str(path.relative_to(source)):sha(path.read_bytes()) for path in sorted((source/'commands').rglob('*.go')) if not path.name.endswith('_test.go')}
    sources_evidence['util/cobrautil/cobrautil.go']=sha((source/'util/cobrautil/cobrautil.go').read_bytes())
    evidence={'version':'0.39.1','binary_sha256':SHA,'source_commit':COMMIT,'binary_version':version,'binary_url':BINARY_URL,'source_root':SOURCE_URL,
              'canonical_leaves':sorted(leaves),'callable_parents':[PARENT],'experimental_excluded':experimental,'abstained_scopes':abstained,
              'forwarded_aliases_excluded':True,'root_declarations':root_rows,'group_help_sha256':{k:sha(v.encode()) for k,v in groups.items()},'commands':proof,'source_registration_sha256':sources_evidence}
    return {'buildx-0.39.1':{'commands':commands,'aliases':aliases,'sources':sources}},routes,evidence

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('binary',type=Path);p.add_argument('source',type=Path);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    catalog,routes,evidence=capture(a.binary.resolve(),a.source.resolve());a.output_dir.mkdir(parents=True,exist_ok=False)
    code='"""Verified explicit Buildx 0.39.1 plugin inventory (no Docker forwarding claim)."""\n\nBUILDX_0391_PRESETS = '+pprint.pformat(catalog,width=110,sort_dicts=True)+'\n\nBUILDX_0391_ROUTES = '+pprint.pformat(routes,width=110,sort_dicts=True)+'\n'
    (a.output_dir/'docflags_buildx_0391_presets.py').write_text(code);(a.output_dir/'buildx-0.39.1-provenance.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
    print(len(catalog['buildx-0.39.1']['commands']),len(evidence['canonical_leaves']),evidence['abstained_scopes'])
if __name__=='__main__':main()
