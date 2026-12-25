"""Capture additional Git 2.56.1 parse-options scopes, without running examples."""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
COMMIT = '03b41523c576f26ad34085378717a0c1b287470f'
SHA = '97544cf49c1d8cd7e4963e396bea2b7a54c408992c7afbea6ecee013fe51a755'
URL = f'https://github.com/git/git/blob/{COMMIT}/'
TOP = '''apply bugreport cat-file check-attr check-ignore check-mailmap checkout-index commit-tree
count-objects diagnose fmt-merge-msg for-each-ref fsck gc hash-object help interpret-trailers
ls-files ls-remote ls-tree mailinfo merge-base merge-file merge-tree mktag mktree name-rev
pack-refs patch-id prune prune-packed repack replace show-index show-ref symbolic-ref update-ref
verify-commit verify-pack verify-tag write-tree'''.split()
GROUPS = {
    'config':'list get set unset rename-section remove-section edit',
    'remote':'rm set-head set-branches get-url prune update',
    'worktree':'prune lock unlock move repair',
    'sparse-checkout':'list add reapply clean check-rules',
    'notes':'list add copy append edit show merge remove prune get-ref',
    'reflog':'list exists write delete drop expire',
    'maintenance':'run start stop register unregister is-needed',
    'bundle':'create verify list-heads unbundle',
    'refs':'migrate verify list exists optimize create delete update rename',
    'commit-graph':'verify write',
    'multi-pack-index':'repack write compact verify expire',
    'stash':'clear drop branch store export import save',
}
GROUP_SOURCES = {'maintenance':'builtin/gc.c'}
# These uncommon help metavars are not bracketed, but the corresponding
# pinned parse-options registrations explicitly require a separate value.
REQUIRED_SPECIAL = {('cat-file','--path'):'blob|tree',
                    ('write-tree','--prefix'):'<prefix>/',
                    ('commit-graph write','--max-new-filters'):'...'}
LONG = re.compile(r'(?:(-[A-Za-z0-9?]), )?--(\[no-\])?([A-Za-z0-9-]+)(.*)\Z')
SHORT = re.compile(r'(-[A-Za-z0-9?])(.*)\Z')
REQUIRED = re.compile(r' (<[^>]+>|\([^)]*\|[^)]*\))(?= |$)')
OPTIONAL = re.compile(r'\[=[^\]]+\]')
# These registrations stop option parsing at the first positional argument
# (bundle create subsequently forwards revision options, not bundle options).
PAYLOAD = {'git '+x for x in ('ls-remote','merge-tree','bundle create','bundle verify','bundle list-heads','bundle unbundle')}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def parse(command, raw):
    flags = {}; rows = []
    for line in raw.splitlines():
        if not re.match(r'^    -',line):
            continue
        row=line.strip(); m=LONG.fullmatch(row); required=False
        if m:
            short,neg,long,tail=m.groups(); canon='--'+long
            if marker:=OPTIONAL.match(tail):
                rest=tail[marker.end():]
            elif (special:=REQUIRED_SPECIAL.get((command,canon))) is not None:
                if not tail.startswith(' '+special):
                    raise ValueError(f'Unexpected required value for {command} {canon}')
                required=True; rest=tail[1+len(special):]
            elif marker:=REQUIRED.match(tail):
                required=True; rest=tail[marker.end():]
            else:
                rest=tail
            names=[(canon,(canon,required))]
            if short: names.append((short,(canon,required)))
            if neg: names.append(('--no-'+long,('--no-'+long,False)))
        else:
            m=SHORT.fullmatch(row)
            if not m:raise ValueError(f'Unexpected option row {command}: {row}')
            short,tail=m.groups()
            if marker:=REQUIRED.match(tail):
                required=True;rest=tail[marker.end():]
            elif marker:=re.match(r'\[<[^>]+>\]',tail):
                rest=tail[marker.end():]
            else:rest=tail
            names=[(short,(short,required))]
        # Git pads the help description to a 22-column field, except long
        # declarations, where only a single space separates the description.
        if rest and not rest.startswith(' '):
            raise ValueError(f'Unexpected metavar suffix: {command}: {row}')
        if rest.startswith(' ') and not rest.startswith('  ') and len(row)-len(rest)<20:
            raise ValueError(f'Unrecognized one-space metavar: {command}: {row}')
        for spelling,spec in names:
            if spelling in flags and flags[spelling]!=spec:
                raise ValueError(f'Conflicting spelling {command} {spelling}')
            flags[spelling]=spec
        rows.append({'declaration':row[:len(row)-len(rest)] if rest else row,'spellings':{k:v for k,v in names}})
    # Upstream parse-options.c handles these internal help options. Local -h
    # may mean something else (such as ls-remote --heads).
    flags.update({'--help':('--help',False),'--help-all':('--help-all',False)})
    flags.setdefault('-h',('--help',False))
    return flags, rows


def encode(flags):
    root=[];aliases={}
    for spelling,(canonical,takes) in sorted(flags.items()):
        if spelling!=canonical:
            aliases[spelling]=canonical
        else:
            root.append((spelling[2:] if spelling.startswith('--') else spelling)+('=' if takes else ''))
    return ' '.join(root),aliases


def capture(binary,source):
    if digest(binary.read_bytes())!=SHA or subprocess.check_output([str(binary),'--version'],text=True).strip()!='git version 2.56.1':
        raise ValueError('Unexpected Git binary')
    if subprocess.check_output([str(binary),'-C',str(source),'rev-parse','HEAD'],text=True).strip()!=COMMIT:
        raise ValueError('Wrong Git source')
    subprocess.check_call([str(binary),'-C',str(source),'diff','--quiet','HEAD','--','git.c','parse-options.c','builtin','Documentation','apply.c'])
    upstream_builtin=(source/'git.c').read_text(); commands={};aliases={};sources={};evidence={};routes={};drops={}
    registrations={};names=TOP+[k+' '+v for k,cmds in GROUPS.items() for v in cmds.split()]
    for name in names:
        parts=name.split();base=parts[0];file=GROUP_SOURCES.get(base,'builtin/'+base+'.c')
        if not re.search(r'\{\s*"'+re.escape(base)+r'",\s*cmd_',upstream_builtin):raise ValueError(f'Not a registered builtin: {base}')
        file_text=(source/file).read_text()
        if len(parts)>1 and not re.search(r'OPT_SUBCOMMAND(?:_F)?\("'+re.escape(parts[1])+r'"',file_text):
            raise ValueError(f'Not a registered subcommand: {name}')
        registrations[file]=digest(file_text.encode())
    with tempfile.TemporaryDirectory() as work:
        env={'HOME':work,'PATH':'/usr/local/bin:/usr/bin:/bin','LC_ALL':'C','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0'}
        subprocess.run([str(binary),'init','-q'],cwd=work,env=env,check=True)
        inventory=subprocess.check_output([str(binary),'help','-a','--no-aliases','--no-external-commands'],cwd=work,env=env,timeout=10).decode()
        official=set(re.findall(r'^   ([a-z0-9][a-z0-9-]*)\s{2,}\S',inventory,re.M))
        if not set(x.split()[0] for x in names)<=official:
            raise ValueError('Selected command missing from built-in help inventory')
        parent_proof={}
        for parent in ('notes','remote','commit-graph','multi-pack-index'):
            r=subprocess.run([str(binary),parent,'--help-all'],cwd=work,env=env,capture_output=True,timeout=10)
            raw=(r.stdout+r.stderr).decode(); flags,rows=parse(parent,raw)
            parent_proof[parent]={'help_sha256':digest(raw.encode()),'declarations':rows,'flags':{k:v for k,v in flags.items() if k not in {'--help','--help-all','-h'}}}
        for name in names:
            parts=name.split();base=parts[0];file=GROUP_SOURCES.get(base,'builtin/'+base+'.c');doc='Documentation/git-'+base+'.adoc'
            args=['-c','core.sparseCheckout=true','-c','core.sparseCheckoutCone=true'] if base=='sparse-checkout' else []
            result=subprocess.run([str(binary),*args,*parts,'--help-all'],capture_output=True,cwd=work,env=env,timeout=10)
            raw=(result.stdout+result.stderr).decode()
            if not raw.startswith('usage: git '+base+' ') and not raw.startswith('usage: git '+base+'\n'):
                raise ValueError(f'Unexpected help for {name}: {raw[:160]}')
            flags,rows=parse(name,raw)
            prefix='git '+name; commands[prefix],aliases[prefix]=encode(flags)
            sources[prefix]=(URL+doc,URL+file,URL+'parse-options.c')
            evidence[prefix]={'help_sha256':digest(raw.encode()),'declarations':rows,'option_spellings':len(flags),'doc_sha256':digest((source/doc).read_bytes()),'source':file}
            if base in {'commit-graph','multi-pack-index'}:
                allowed=parent_proof[base]['flags']
                if any(flags.get(k)!=v for k,v in allowed.items()):raise ValueError(f'Missing/mismatched parent option: {name}')
                routes[prefix]={2:sorted(allowed)}
            if base in {'notes','remote'}:drops[prefix]={2:parent_proof[base]['flags']}
        # Attest the real common root/options scopes with fixed help-only probes.
        for probe in (['notes','--ref','refs/notes/test','add'],['remote','-v','get-url'],['commit-graph','--object-dir','.git/objects','write'],['multi-pack-index','--no-progress','verify']):
            r=subprocess.run([str(binary),*probe,'--help-all'],cwd=work,env=env,capture_output=True,timeout=10)
            if not (r.stdout+r.stderr).startswith(b'usage:'):raise ValueError(f'Parent help probe failed: {probe}')
    result={'commands':commands,'aliases':aliases,'sources':sources}
    proof={'source_commit':COMMIT,'binary_sha256':SHA,'help_inventory_sha256':digest(inventory.encode()),'advertised_top_level':sorted(official),'commands':evidence,'registration_sha256':registrations,'payload_boundaries':sorted(PAYLOAD),'parent_routes':routes,'drop_routes':drops,'parent_help':parent_proof}
    return result,routes,drops,proof


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--git',type=Path,default=Path('/usr/local/bin/git'));p.add_argument('--root',type=Path,default=ROOT);args=p.parse_args()
    result,routes,drops,proof=capture(args.git.resolve(),args.source.resolve())
    module='"""Additional Git 2.56.1 parse-options command scopes."""\n\n'
    for name,data in [('GIT_EXPANDED',result),('GIT_EXPANDED_ROUTES',routes),('GIT_EXPANDED_DROPS',drops),('GIT_EXPANDED_PAYLOAD',sorted(PAYLOAD))]:
        module+=name+' = '+pprint.pformat(data,width=110,sort_dicts=True)+'\n\n'
    (args.root/'docflags_git_expanded_presets.py').write_text(module.rstrip()+'\n')
    (args.root/'fixtures/presets/git-expanded-provenance.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
    print(len(result['commands']),sum(x['option_spellings'] for x in proof['commands'].values()))


if __name__=='__main__':main()
