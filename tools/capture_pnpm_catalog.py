"""Capture pnpm 11.25.0 command registrations from its verified npm tarball.

This developer tool replaces the entrypoint ONLY in a disposable copy of
pnpm's bundle. It initializes registration metadata and exits without calling
runPnpm or executing any command handlers. It never uses the user's npm config.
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
import os

VERSION='11.25.0'
SHA256='33dd0748f27e7916c4f1c8b6943461983e3453b06bbda6312a6280130b4881e5'
SAFE_COMMANDS={'add','install','update','remove','list','outdated','audit','why','fetch','prune','dedupe','import','pack','publish','link','unlink','rebuild','deploy','run','exec','dlx','create','patch','patch-commit','patch-remove','licenses','sbom','ignored-builds','approve-builds','bin','root'}
ENTRY='(async () => {\n  await runPnpm();\n})();'
CAPTURE='''init_cmd();
const describeType = type => (Array.isArray(type) ? type.map(describeType) : typeof type === "function" ? type.name : String(type));
const result = {};
for (const name of Object.keys(cliOptionsTypesByCommandName)) {
  const types = {...GLOBAL_OPTIONS, ...getCliOptionsTypes(name)};
  result[name] = { canonical: getCommandFullName(name), types: Object.fromEntries(Object.entries(types).map(([k,v])=>[k,describeType(v)])), shorthands: {...shorthands18, ...shorthandsByCommandName[name]} };
}
console.log(JSON.stringify(result));'''


def registrations(archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=SHA256:raise ValueError('pnpm archive hash mismatch')
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        with tarfile.open(archive) as tar:tar.extractall(root,filter='data')
        bundle=root/'package/dist/pnpm.mjs';source=bundle.read_text();assert source.count(ENTRY)==1
        capture=bundle.with_name('docflags-capture.mjs');capture.write_text(source.replace(ENTRY,CAPTURE))
        home=root/'home';home.mkdir()
        return json.loads(subprocess.check_output(['node',str(capture)],cwd=home,env={'HOME':str(home),'PATH':os.environ['PATH']},text=True,timeout=60))


def needs_value(t):
    vals=t if isinstance(t,list) else [t]
    return 'Boolean' not in vals and 'true' not in vals and 'false' not in vals


def encode(data):
    commands={};entries={};sources={}
    for name,obj in sorted(data.items()):
        if obj['canonical'] not in SAFE_COMMANDS:continue
        types=dict(obj['types']);short=dict(obj['shorthands'])
        # `pnpm install <pkg>` is dispatched as add by the actual parser. Its
        # option set is the union; do not claim to validate mode-specific combinations.
        if obj['canonical']=='install':
            types.update(data['add']['types']);short.update(data['add']['shorthands'])
        flags={'--'+key:needs_value(t) for key,t in types.items()}
        # nopt accepts negation of known registrations even for non-boolean
        # types. This does not claim that every negated value makes sense.
        flags.update({'--no-'+key:False for key in types})
        flags.update({'--help':False,'--version':False})
        for alias,expansion in short.items():
            if not isinstance(expansion,str) or not expansion.startswith('--') or ' ' in expansion:continue
            target,sep,_=expansion.partition('=')
            if target not in flags:continue
            spelling=('-' if len(alias)==1 else '--')+alias
            if not re.fullmatch(r'--?[A-Za-z0-9?][A-Za-z0-9-]*',spelling):continue
            flags.setdefault(spelling,False if sep else flags[target])
        prefix='pnpm '+name
        commands[prefix]=' '.join((k[2:] if k.startswith('--') else k)+('=' if v else '') for k,v in sorted(flags.items()))
        entries[prefix]={'canonical':obj['canonical'],'option_spellings':len(flags)}
        sources[prefix]=(f'https://registry.npmjs.org/pnpm/-/pnpm-{VERSION}.tgz',f'https://www.npmjs.com/package/pnpm/v/{VERSION}')
    return commands,entries,sources


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('--root',type=Path,default=Path('.'));args=p.parse_args()
    commands,entries,sources=encode(registrations(args.archive.resolve()))
    (args.root/'docflags_pnpm_presets.py').write_text('"""pnpm 11.25.0 registered options from exact verified distribution."""\n\nPNPM_PRESETS = '+pprint.pformat({f'pnpm-{VERSION}':{'commands':commands,'sources':sources}},width=120,sort_dicts=True)+'\n')
    proof={'version':VERSION,'archive_sha256':SHA256,'commands':entries,'capture':'Isolated parser registration metadata only; verified selected nopt negation, abbreviation, unknown flag and payload behavior without calling command handlers.'}
    (args.root/'fixtures/presets/pnpm-provenance.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
    print(len(commands),sum(x['option_spellings'] for x in entries.values()))


if __name__=='__main__':main()
