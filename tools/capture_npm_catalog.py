"""Capture npm 12.2.3's exact registered config and command flags.

The official archive is hash-verified and loaded in an isolated HOME. Only
static command/config definitions and parser-only validation probes are read;
no npm command handler is constructed or dispatched.
"""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import shutil
import subprocess
import tarfile
import tempfile

VERSION='12.2.3'
COMMIT='7aa36da5c867b71fc7ea905f0392fc872f769cc6'
ARCHIVE_HASH='fa0711dd513fa1386bbad3962a292cb813461cb57dedf07d6eb7efe76dffe897'
CAPTURE=r'''
const base=process.argv[2];
const path=require('node:path');
const {commands,aliases}=require(path.join(base,'lib/utils/cmd-list'));
const config=require(path.join(base,'node_modules/@npmcli/config/lib/definitions'));
const Config=require(path.join(base,'node_modules/@npmcli/config/lib'));
const version=require(path.join(base,'package.json')).version;
const def=d=>({boolean:(Array.isArray(d.type)?d.type:[d.type]).includes(Boolean),alias:d.alias||[],short:d.short||[]});
const globals=Object.fromEntries(Object.entries(config.definitions).map(([k,v])=>[k,def(v)]));
const leaves={}; const skipped=[];
function walk(key,C) {
 if(C.skipConfigValidation){skipped.push(key);return;}
 if(C.subcommands){for(const [n,sub] of Object.entries(C.subcommands))walk(key+' '+n,sub);return;}
 leaves[key]=Object.fromEntries((C.definitions||[]).map(d=>[d.key,def(d)]));
}
for(const name of commands)walk('npm '+name,require(path.join(base,'lib/commands',name)));
for(const [alias,name] of Object.entries(aliases)){
 const key='npm '+name;
 for(const prefix of Object.keys(leaves))if(prefix===key||prefix.startsWith(key+' ')){
  const target='npm '+alias+prefix.slice(key.length);
  if(!(target in leaves))leaves[target]=leaves[prefix];
 }
}
const probes=[];
for(const a of [['install','--frozen-lockfile'],['install','--legacy-peer-deps'],['install','--legacy-peer-dep'],['install','--no-registry'],['install','--dd'],['install','-dd']]){
 try {const c=new Config({...config,npmPath:base,argv:[process.execPath,'npm',...a],env:{},cwd:process.env.HOME,warn:false});c.loadCLI();probes.push({args:a,unknown:c.getUnknownConfigs('cli').map(x=>x.key)});}
 catch(e){probes.push({args:a,error:e.code});}
}
console.log(JSON.stringify({version,globals,shorthands:config.shorthands,leaves,skipped,probes}));
'''


def capture(archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=ARCHIVE_HASH:raise ValueError('npm archive hash mismatch')
    with tempfile.TemporaryDirectory() as name:
        work=Path(name)
        with tarfile.open(archive) as tar:tar.extractall(work,filter='data')
        root=work/'package';home=work/'home';home.mkdir();script=work/'capture.cjs';script.write_text(CAPTURE)
        node=shutil.which('node')
        if node is None:raise ValueError('Node is needed for capture')
        result=json.loads(subprocess.check_output([node,str(script),str(root)],cwd=home,env={'HOME':str(home),'PATH':'/usr/bin:/bin'},text=True,timeout=60))
        if result['version']!=VERSION:raise ValueError('npm version mismatch')
        expected=[{'args':['install','--frozen-lockfile'],'unknown':['frozen-lockfile']},{'args':['install','--legacy-peer-deps'],'unknown':[]},{'args':['install','--legacy-peer-dep'],'error':'EUNKNOWNCONFIG'},{'args':['install','--no-registry'],'unknown':[]},{'args':['install','--dd'],'unknown':[]},{'args':['install','-dd'],'error':'EUNKNOWNCONFIG'}]
        if result['probes']!=expected:raise ValueError('npm parser probe behavior changed')
        return result


def option_map(defs):
    flags={}
    for key,definition in defs.items():
        canon='--'+key;spec=(canon,not definition['boolean']);flags[canon]=spec
        flags['--no-'+key]=('--no-'+key,False)
        for alias in definition['alias']:
            flags['--'+alias]=spec;flags['--no-'+alias]=('--no-'+alias,False)
        shorts=definition['short'];shorts=shorts if isinstance(shorts,list) else [shorts]
        for short in shorts:
            if len(short)==1:
                flags['-'+short]=spec
                flags['--'+short]=spec
    return flags


def encode(flags):
    return ' '.join((canonical[2:] if canonical.startswith('--') else canonical)+('=' if takes else '') for name,(canonical,takes) in sorted(flags.items()) if name==canonical)


def emit(root,data):
    globals_=option_map(data['globals'])
    # These three names are explicitly accepted as internal config by Config.checkUnknown.
    for name in ('npm-version','global-prefix','local-prefix'):globals_.setdefault('--'+name,('--'+name,False))
    rejected=[]
    for name,expansion in data['shorthands'].items():
        if len(name)>1:rejected.append('-'+name)
        if not expansion or not expansion[0].startswith('--'):continue
        target=expansion[0];spec=globals_.get(target)
        if spec is None:continue
        spellings=['--'+name]+(['-'+name] if len(name)==1 else [])
        for spelling in spellings:
            if len(expansion)>1:globals_[spelling]=(spelling,False)
            else:globals_[spelling]=spec
    # Nopt has explicit --help and short aliases in the global definitions.
    global_aliases={k:v[0] for k,v in globals_.items() if k!=v[0]}
    extras={};extra_aliases={};counts={};conflicts=[]
    for key,defs in sorted(data['leaves'].items()):
        assert re.fullmatch(r'npm [a-z][a-z-]*(?: [a-z][a-z-]*)*',key),key
        leaf=option_map(defs)
        # The global parse runs first; preserve its arity for shared spellings.
        for name in list(leaf.keys() & globals_.keys()):
            if leaf[name]!=globals_[name]:conflicts.append((key,name))
            leaf.pop(name)
        extras[key]=encode(leaf)
        extra_aliases[key]={k:v[0] for k,v in leaf.items() if k!=v[0]}
        counts[key]=len(globals_|leaf)
    lines=['"""npm 12.2.3 exact config and command definitions; no handlers invoked."""','',
           'NPM_ROOT_OPTIONS = '+pprint.pformat(globals_,width=112,sort_dicts=True),
           'NPM_GLOBALS = '+repr(encode(globals_)),
           'NPM_GLOBAL_ALIASES = '+pprint.pformat(global_aliases,width=112,sort_dicts=True),
           'NPM_REJECTED_SINGLE_HYPHEN = '+repr(tuple(sorted(rejected))),
           'NPM_COMMANDS = '+pprint.pformat(extras,width=112,sort_dicts=True),
           'NPM_LOCAL_ALIASES = '+pprint.pformat({k:v for k,v in extra_aliases.items() if v},width=112,sort_dicts=True),
           '', 'NPM_PRESETS = {',f'    "npm-{VERSION}": {{',
           '        "commands": {k: NPM_GLOBALS + " " + v for k,v in NPM_COMMANDS.items()},',
           '        "aliases": {k: NPM_GLOBAL_ALIASES | NPM_LOCAL_ALIASES.get(k,{}) for k in NPM_COMMANDS},',
           '        "sources": {', '            k: (',f'                "https://registry.npmjs.org/npm/-/npm-{VERSION}.tgz",',f'                "https://github.com/npm/cli/blob/{COMMIT}/lib/base-cmd.js",',f'                "https://github.com/npm/cli/blob/{COMMIT}/workspaces/config/lib/index.js",','            ) for k in NPM_COMMANDS','        },','    },','}','']
    (root/'docflags_npm_presets.py').write_text('\n'.join(lines),encoding='utf-8')
    evidence={'version':VERSION,'source_commit':COMMIT,'archive_sha256':ARCHIVE_HASH,'skipped_no_validation':data['skipped'],'global_local_overlaps':conflicts,'parser_only_probes':data['probes'],'commands':counts,'capture':'Verified official npm archive static config and command definitions; parser-only Config.loadCLI probes; no command handlers invoked.'}
    (root/'fixtures/presets/npm-provenance.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n')
    print(len(counts),sum(counts.values()),'skipped',data['skipped'],'overlaps',len(conflicts))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--root',type=Path,default=Path('.'));a=p.parse_args();emit(a.root,capture(a.archive.resolve()))


if __name__=='__main__':main()
