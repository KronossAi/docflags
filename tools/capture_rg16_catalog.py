"""Capture ripgrep 16.0.0 from its exact release and literal registrations.

Only verified help/version requests are run in an isolated scratch home.
No patterns, search execution, document commands or preprocessor are invoked.
"""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import subprocess
import tempfile

VERSION='16.0.0'
COMMIT='669cb4c755db20b26c3af3d923c042ae224c7496'
ARCHIVE='https://github.com/BurntSushi/ripgrep/releases/download/16.0.0/ripgrep-16.0.0-x86_64-unknown-linux-musl.tar.gz'
ARCHIVE_SHA='54268ab4643c00a290a29b0086066d64b3f56236dd805ec64629a86f9bd29fd0'
BINARY_SHA='a60f4ad2206cb0234c077d9789231fd8a0f9895ff2e2dbbb3d2c944dc14b2613'
SOURCE_SHA='7a6644748b2a0d3f8272ed4fc7c32fa81fac316d3dc4a700a959fd91d5523167'
HELP_SHA='b7ff2e2d4d1a8ff165d837da62c4e2a9f60517d165f8c0ad58bef8e3c52d82db'
SOURCE_URL=f'https://github.com/BurntSushi/ripgrep/blob/{COMMIT}/crates/core/flags/defs.rs'
SENTINEL='--docflags-rg16-absent'


def sha(raw):return hashlib.sha256(raw).hexdigest()

def require(ok,message):
    if not ok:raise ValueError(message)


def literal_inventory(source):
    require(sha(source)==SOURCE_SHA,'wrong exact ripgrep flag registration source')
    s=source.decode();registry=re.search(r'pub\(super\) const FLAGS: &\[&dyn Flag\] = &\[(.*?)^\];',s,re.M|re.S)
    require(registry is not None,'missing flag registry')
    registry_lines=[x.strip() for x in registry[1].splitlines() if x.strip() and not x.lstrip().startswith('//')]
    require(all(re.fullmatch(r'&\w+,',x) for x in registry_lines),'nonliteral registration')
    names=[x[1:-1] for x in registry_lines];blocks=re.findall(r'^impl Flag for (\w+) \{\n(.*?)^\}',s,re.M|re.S);mapping=dict(blocks)
    require(len(names)==len(set(names))==len(blocks)==len(mapping)==108 and set(names)==set(mapping),'unexpected registered flag set')
    rows=[];flags={}
    for name in names:
        b=mapping[name]
        switch=re.search(r'fn is_switch\(&self\) -> bool \{\s*(true|false)\s*}',b)
        long=re.search(r'fn name_long\(&self\) -> &\x27static str \{\s*"([a-z0-9-]+)"\s*}',b)
        short=re.search(r"fn name_short\(&self\) -> Option<u8> \{\s*Some\(b'([^']+)'\)\s*}",b)
        neg=re.search(r'fn name_negated\(&self\) -> Option<&\x27static str> \{\s*Some\("([a-z0-9-]+)"\)\s*}',b)
        alias=re.search(r'fn aliases\(&self\) -> &\x27static \[&\x27static str\] \{\s*&\[(.*?)\]\s*}',b,re.S)
        require(switch and long and all(('fn '+nm) not in b or match for nm,match in [('name_short',short),('name_negated',neg),('aliases',alias)]),'unresolved registration '+name)
        aliases=re.findall(r'"([a-z0-9-]+)"',alias[1]) if alias else []
        if alias:require(re.fullmatch(r'\s*"[a-z0-9-]+"(?:\s*,\s*"[a-z0-9-]+")*\s*,?\s*',alias[1]) is not None,'nonliteral alias list')
        row={'type':name,'long':long[1],'takes_value':switch[1]!='true','short':short[1] if short else None,'negated':neg[1] if neg else None,'aliases':aliases}
        require(row['short'] is None or len(row['short'])==1,'unsupported short flag')
        rows.append(row)
        canonical='--'+row['long'];spellings=[canonical]+(['-'+row['short']] if short else [])+['--'+a for a in aliases]
        for word in spellings:
            require(word not in flags,'duplicate spelling '+word);flags[word]=(canonical,row['takes_value'])
        if neg:
            word='--'+row['negated'];require(word not in flags,'duplicate negated spelling');flags[word]=(word,False)
    require(len(flags)==194,'unexpected source spelling count')
    return rows,flags


def help_inventory(raw):
    require(sha(raw)==HELP_SHA,'wrong exact help capture')
    visible={}
    for line in raw.decode().splitlines():
        if not re.match(r'^ {4}(?:--[a-z0-9]|-[A-Za-z0-9.])',line):continue
        for part in line.strip().split(', '):
            m=re.fullmatch(r'(--[a-z0-9-]+)(?:=([^\s,]+))?',part) or re.fullmatch(r'(-[A-Za-z0-9.])(?: ([^\s,]+))?',part)
            if m:
                require(m[1] not in visible,'duplicate visible help spelling');visible[m[1]]=m[2] is not None
    require(len(visible)==150,'unexpected visible help spelling count')
    return visible


def capture(archive,binary,source):
    require(sha(archive.read_bytes())==ARCHIVE_SHA and sha(binary.read_bytes())==BINARY_SHA,'incorrect official artifact or binary bytes')
    rows,flags=literal_inventory(source.read_bytes());controls=[]
    with tempfile.TemporaryDirectory(prefix='docflags-rg16-') as name:
        root=Path(name);env={'HOME':name,'PATH':'/usr/bin:/bin','LC_ALL':'C'}
        def native(*args):return subprocess.run([str(binary.resolve()),*args],cwd=root,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=5)
        ver=native('--version');require(ver.returncode==0 and ver.stdout.decode().splitlines()[0]=='ripgrep 16.0.0 (rev 669cb4c755)','unexpected binary version')
        raw=native('--help');require(raw.returncode==0,'native help failed');visible=help_inventory(raw.stdout)
        require(all(name in flags and flags[name][1]==takes for name,takes in visible.items()),'native help/source mismatch')
        # Scratch values only; every probe asks for help, never a search.
        (root/'paths.txt').write_text('sample.txt\n');(root/'paths0.txt').write_bytes(b'sample.txt\0');(root/'sample.txt').write_text('harmless text\n')
        args=[([flag],0) for flag,spec in sorted(flags.items()) if not spec[1]]
        args.extend([(['--glob-not','*.tmp'],0),(['-G','*.tmp'],0),(['--in','paths.txt'],0),(['--in0','paths0.txt'],0),(['--max-bytes','1000'],0),(['--max-bytes','10K'],2),([SENTINEL],2)])
        for words,expected in args:
            r=native(*words,'--help');require(r.returncode==expected,'unexpected help-only result: '+repr(words))
            if words[0]==SENTINEL:require(b'unrecognized flag' in r.stderr,'sentinel was not rejected as unknown')
            if words==['--max-bytes','10K']:require(b'not a valid number' in r.stderr,'expected native numeric rejection')
            controls.append({'argv':words+['--help'],'expected_exit':expected,'exit':r.returncode,'stderr_sha256':sha(r.stderr)})
    words=[];aliases={}
    for long,(canonical,takes) in sorted(flags.items()):
        if not long.startswith('--'):continue
        if long!=canonical:aliases[long]=canonical;continue
        shorts=[k[1:] for k,v in flags.items() if not k.startswith('--') and v[0]==long]
        require(len(shorts)<=1,'unrepresentable aliases')
        words.append((shorts[0]+':' if shorts else '')+long[2:]+('=' if takes else ''))
    preset={'ripgrep-16.0.0':{'sources':{'rg':(ARCHIVE,SOURCE_URL)},'commands':{'rg':' '.join(words)},'aliases':{'rg':aliases}}}
    proof={'schema_version':1,'version':VERSION,'source_commit':COMMIT,'source':SOURCE_URL,'source_sha256':SOURCE_SHA,'archive':ARCHIVE,'archive_sha256':ARCHIVE_SHA,'binary_sha256':BINARY_SHA,'help_sha256':HELP_SHA,'literal_registrations':rows,'source_spellings':len(flags),'visible_help_spellings':visible,'native_controls':controls,'limitations':'Exact static spellings and arity. Help-only benign probes, no search; --max-bytes 10K rejected by native numeric parser, numeric validation is not inferred by spelling coverage.'}
    return preset,proof


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path,required=True);p.add_argument('--binary',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(argv)
    preset,proof=capture(a.archive,a.binary,a.source);a.output_dir.mkdir(parents=True,exist_ok=True)
    (a.output_dir/'docflags_rg16_presets.py').write_text('"""Exact ripgrep 16.0.0 source and help catalog; generated by tools/capture_rg16_catalog.py."""\n\nRG16_PRESETS = '+pprint.pformat(preset,width=100,sort_dicts=False)+'\n')
    (a.output_dir/'rg16-provenance.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
    print('108 registrations, 194 spellings, 150 visible help spellings,',len(proof['native_controls']),'native controls')
    return 0

if __name__=='__main__':raise SystemExit(main())
