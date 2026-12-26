"""Pinned curl 8.14.1 source inventory and help-only native verification."""
import argparse,hashlib,json,pprint,re,subprocess,tempfile
from pathlib import Path
COMMIT='fdb8a789d2b446b77bd7cdd2eff95f6cbc814cf4'
SOURCE_URL=f'https://github.com/curl/curl/blob/{COMMIT}/src/tool_getparam.c'
SOURCE_SHA='5e1dddfae3b6a0553ff159549cc95cf41764c9af676515a2c8bb5b423455f892'
BINARY_SHA='52e9ceef96bd7c7dd4c2c9d8ac4c5f466c563dc0d16817720518b430da7a94b7'
HELP_SHA='29382f838111e796549a48256ba5797b313140cfc5c6031b24f1c8df54dcef80'
ROW=re.compile(r'''\s*\{"([a-z0-9.\-]+)"\s*,\s*(ARG_[A-Z]+(?:\|ARG_[A-Z]+)*),\s*'(.)',\s*(C_[A-Z0-9_]+)\},''')
GUARDS={'#ifndef CURL_DISABLE_IPFS','#ifdef DEBUGBUILD','#ifdef USE_WATT32'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)
def registrations(raw):
    require(sha(raw)==SOURCE_SHA,'unexpected source');body=raw.decode().split('static const struct LongShort aliases[]= {',1)[1].split('\n};',1)[0];result=[];guard=None;pending=''
    for line in body.splitlines():
        if not line.strip():continue
        if line.startswith('#if'):require(not guard and not pending and line in GUARDS,'unknown guard');guard=line;continue
        if line.startswith('#endif'):require(guard and not pending,'unbalanced guard');guard=None;continue
        pending+=line+'\n'
        if not line.rstrip().endswith('},'):continue
        m=ROW.fullmatch(pending.rstrip());require(m is not None,'unparsed row');name,modifiers,short,handler=m.groups();parts=modifiers.split('|');require(parts[0] in {'ARG_BOOL','ARG_STRG','ARG_FILE','ARG_NONE'} and set(parts[1:])<={'ARG_NO','ARG_TLS','ARG_DEPR','ARG_CLEAR'},'unknown type');result.append({'name':name,'type':parts[0],'modifiers':parts[1:],'short':short if short!=' ' else None,'handler':handler,'guard':guard});pending=''
    require(not guard and not pending and len(result)==278 and len({r['name'] for r in result})==278,'registration mismatch');return result
def build(rows):
    flags={};conditional={};aliases={};words=[]
    for row in rows:
        name,kind,short,guard=(row[k] for k in ('name','type','short','guard'));long='--'+name;takes=kind in ('ARG_STRG','ARG_FILE');take=takes and name!='help';flagset={long:take}
        if kind=='ARG_BOOL':flagset['--no-'+name]=False
        if takes:flagset['--expand-'+name]=name!='help'
        if short:flagset['-'+short]=take
        for flag,arity in flagset.items():
            require(flag not in flags,'duplicate spelling');flags[flag]=arity
            if flag.startswith('--expand-'):conditional[flag]='runtime curl variable expansion is not evaluated'
            if guard or 'ARG_TLS' in row['modifiers']:conditional[flag]='availability depends on build and TLS backend'
            if flag.startswith('--'):words.append((short+':' if flag==long and short and short!=':' else '')+flag[2:]+('=' if arity else ''))
        if short==':':aliases['-:']=long
    return {'curl-8.14.1':{'sources':{'curl':(SOURCE_URL,'https://curl.se/changes.html#8_14_1')},'commands':{'curl':' '.join(words)},'aliases':{'curl':aliases},'conditional_options':{'curl':conditional}}},flags
def capture(source,binary):
    require(sha(binary.read_bytes())==BINARY_SHA,'unexpected binary');rows=registrations(source.read_bytes());preset,flags=build(rows)
    with tempfile.TemporaryDirectory() as work:
        env={'HOME':work,'PATH':'/usr/bin:/bin','LC_ALL':'C'}
        def native(*args):return subprocess.run([str(binary.resolve()),'-q',*args],cwd=work,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=5)
        version=native('--version');require(version.returncode==0 and version.stdout.startswith(b'curl 8.14.1 '),'version mismatch');raw=native('--help','all');require(raw.returncode==0 and sha(raw.stdout)==HELP_SHA,'help mismatch');visible={}
        for line in raw.stdout.decode().splitlines():
            m=re.match(r'^\s+(?:(-\S), )?(--[a-z0-9.\-]+)(?: (<[^\n]*?>))?\s{2,}',line);require(m is not None,'unparsed help');name=m[2];arity=bool(m[3]) and name!='--help';require(flags.get(name) is arity and (not m[1] or flags.get(m[1]) is arity),'source/help mismatch');visible[name]=arity
        require(len(visible)==269,'help count');controls=[]
        for args,expected in [(['--location','--silent','--output','sample'],0),(['-Lo','sample'],0),(['--no-location'],0),(['--expand-url','https://example.invalid'],0),(['--location=literal'],2),(['--no-output'],2),(['--docflags-curl-absent'],2),(['--help','--docflags-curl-absent'],0),(['--http1.0'],0),(['--progress-bar'],0)]:
            r=native(*args,'--help');require(r.returncode==expected,'unexpected help-only result');controls.append({'argv':args+['--help'],'expected_exit':expected,'exit':r.returncode,'stderr_sha256':sha(r.stderr)})
    return preset,{'schema_version':1,'version':'8.14.1','source_commit':COMMIT,'source':SOURCE_URL,'source_sha256':SOURCE_SHA,'binary_sha256':BINARY_SHA,'native_version':version.stdout.decode().splitlines()[0],'help_sha256':HELP_SHA,'registrations':rows,'source_spellings':len(flags),'visible_help_spellings':visible,'native_controls':controls,'limitations':'Linux Debian native help; source spelling/arity; conditional build/TLS and expansion; no network transfers or Windows alias.'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--binary',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();preset,proof=capture(a.source,a.binary);a.output_dir.mkdir(parents=True,exist_ok=True);(a.output_dir/'docflags_curl_presets.py').write_text('"""Exact curl 8.14.1 parser option catalog; generated by tools/capture_curl_catalog.py."""\n\nCURL_PRESETS = '+pprint.pformat(preset,width=100,sort_dicts=False)+'\n');(a.output_dir/'curl-8141-provenance.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n');print(len(proof['registrations']),proof['source_spellings'],len(proof['native_controls']))
if __name__=='__main__':main()
