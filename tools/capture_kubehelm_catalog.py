"""Capture documented kubectl 1.35.0 and Helm 3.17.3 leaves from verified help."""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docflags import parse_help
from docflags_presets import PRESETS

KUBE_SHA='a2e984a18a0c063279d692533031c1eff93a262afcc0afdc517375432d060989'
HELM_ARCHIVE_SHA='ee88b3c851ae6466a3de507f7be73fe94d54cbf2987cbaa3d1a3832ea331f2cd'
HELM_SHA='c16af303055cfe1c1e64652b547cfdbed924e89fd2a20d8632d797978c14def3'
# Non-boolean pflag NoOptDefVal assignments in v0.35.0 are explicitly attested
# by pkg/cmd/util/helpers.go and pkg/cmd/delete/delete_flags.go.
KUBE_OPTIONAL={'--dry-run','--validate','--cascade'}
# Source-attested hidden/deprecated flags, accepted in fixed help-only probes.
RECORD_NEW=('apply edit-last-applied','autoscale','edit','expose','set image','set resources','set selector','set serviceaccount')
RECORD_OLD=('scale','run','patch','label','apply','annotate')
HIDDEN={'kubectl-1.35':{'kubectl '+path:{'--record':('--record',False)} for path in RECORD_NEW+RECORD_OLD},
        'helm-3.17.3':{'helm version':{'--client':('--client',False),'-c':('--client',False)},
                      'helm upgrade':{'--recreate-pods':('--recreate-pods',False)}}}
HIDDEN['kubectl-1.35']['kubectl autoscale']['--cpu-percent']=('--cpu-percent',True)

HELM_ROW=re.compile(r'(?:(-[A-Za-z0-9]), )?(--[A-Za-z0-9][A-Za-z0-9-]*)(?: (\S+))?')
KUBE_ROW=re.compile(r'(?:(-[A-Za-z0-9]), )?(--[A-Za-z0-9][A-Za-z0-9-]*)=(.*):')
GROUP=re.compile(r'(?:Available|Other|Basic|Deploy|Cluster Management|Troubleshooting and Debugging|Advanced|Settings) Commands(?: \([^)]*\))?:')


def digest(raw):return hashlib.sha256(raw).hexdigest()


def tree(help_only,root):
    listed,groups,proof=set(),set(),{}
    pending=[()]
    while pending:
        path=pending.pop();out=help_only(*path,'--help');name=' '.join((root,*path))
        proof[name]=out;active=False;children=[]
        for line in out.splitlines():
            if GROUP.fullmatch(line):active=True;continue
            if not line.strip() or not line.startswith('  '):active=False
            if active and (m:=re.fullmatch(r'  ([a-z][a-z0-9-]*)\s{2,}\S.*',line)) and m[1]!='help':
                children.append(path+(m[1],))
        if children:groups.add(name)
        for child in children:
            command=' '.join((root,*child))
            if command in listed:raise ValueError(f'Duplicate path {command}')
            listed.add(command);pending.append(child)
        if len(listed)>300:raise ValueError('Inventory bound exceeded')
    return listed,groups,proof


def rows_and_flags(help_text,family):
    section='';rows=[];flags={};optional={}
    for line in help_text.splitlines():
        if line.strip() and not line[0].isspace():section=line.strip().rstrip(':').upper()
        if section not in {'FLAGS','GLOBAL FLAGS','INHERITED FLAGS','OPTIONS','THE FOLLOWING OPTIONS CAN BE PASSED TO ANY COMMAND'} or not line.lstrip().startswith('-'):continue
        row=line.strip() if family=='kubectl' else re.split(r' {2,}',line.strip(),maxsplit=1)[0]
        match=(KUBE_ROW if family=='kubectl' else HELM_ROW).fullmatch(row)
        if not match:raise ValueError(f'Unrecognised declaration: {row!r}')
        short,long,tail=match.groups()
        takes=tail not in {'true','false'} if family=='kubectl' else bool(tail and '[=' not in tail and tail not in {'bool','count'})
        for spelling in (long,short):
            if not spelling:continue
            spec=(long,takes)
            if spelling in flags and flags[spelling]!=spec:raise ValueError(f'Conflicting spelling {spelling}')
            flags[spelling]=spec
            if family=='kubectl' and long in KUBE_OPTIONAL:optional[spelling]=(long,False)
        rows.append(row)
    if flags:
        if flags!=parse_help(help_text,family):raise ValueError('Independent row parsing differs from engine')
    elif rows:raise ValueError('No recognized flags')
    flags.update(optional)
    return flags,rows


def encode(flags):
    parts=[]
    for long,(_,takes) in sorted(flags.items()):
        if not long.startswith('--'):continue
        shorts=sorted(f for f,spec in flags.items() if not f.startswith('--') and spec[0]==long)
        if len(shorts)>1:raise ValueError(f'Aliases not representable: {long}')
        parts.append((shorts[0][1:]+':' if shorts else '')+long[2:]+('=' if takes else ''))
    return ' '.join(parts)


def merge_global(local,global_flags):
    # Cobra shadows inherited flags by the long spelling, including the
    # inherited shorthand. E.g. config set-cluster --server has no -s.
    locals_by_name={spec[0] for spec in local.values()}
    result={name:spec for name,spec in global_flags.items() if spec[0] not in locals_by_name}
    result.update(local)
    result.setdefault('--help',('--help',False));result.setdefault('-h',('--help',False))
    return result


def capture(binary,preset,root,expected_sha,old,expected_leaves,help_family):
    if digest(binary.read_bytes())!=expected_sha:raise ValueError(f'Incorrect {root} release binary')
    with tempfile.TemporaryDirectory() as home:
        env={'HOME':home,'PATH':'/usr/bin:/bin','LC_ALL':'C','HELM_NO_PLUGINS':'1','KUBECONFIG':'/dev/null'}
        def help_only(*words):return subprocess.check_output([str(binary),*words],env=env,cwd=home,timeout=10).decode('utf-8')
        version=help_only('version','--client') if root=='kubectl' else help_only('version','--short')
        if (root=='kubectl' and 'Client Version: v1.35.0' not in version) or (root=='helm' and not version.startswith('v3.17.3+')):raise ValueError('Version mismatch')
        names,groups,helptext=tree(help_only,root);leaves=names-groups
        if len(leaves)!=expected_leaves or not old<=names:raise ValueError('Unexpected command inventory')
        globalhelp=help_only('options') if root=='kubectl' else helptext[root]
        for command,flags in HIDDEN[preset].items():
            for flag,(_,takes) in flags.items():
                value='70' if takes else 'false'
                # Help short-circuit: no examples or actual operations execute.
                probe=subprocess.run([str(binary),*command.split()[1:],flag+'='+value,'--help'],env=env,cwd=home,capture_output=True,timeout=10)
                if probe.returncode!=0 or not probe.stdout:raise ValueError(f'Hidden flag probe failed: {command} {flag}')
    global_flags,global_rows=rows_and_flags(globalhelp,help_family)
    commands={};proof={};routes={}
    for name in sorted(leaves-old):
        raw=helptext[name];usage=re.search(r'^Usage:\n  (.+)$',raw,re.M)
        if not usage or not (usage[1]==name or usage[1].startswith(name+' ')):raise ValueError(f'Unexpected usage for {name}')
        local,rows=rows_and_flags(raw,help_family)
        flags=merge_global(local,global_flags) if root=='kubectl' else local
        if not {'--help','-h'}<=flags.keys():raise ValueError(f'Unexpected help missing for {name}')
        hidden=HIDDEN[preset].get(name,{})
        flags.update(hidden)
        commands[name]=encode(flags)
        # Do not move help/version or shadowed inherited flags through a prefix.
        scope=sorted(f for f,spec in global_flags.items() if f not in {'--help','-h','--version'} and flags.get(f)==spec and (root!='kubectl' or spec[0] not in {v[0] for v in local.values()}))
        routes[name]=' '.join(scope)
        proof[name]={'help_sha256':digest(raw.replace(home,'<HOME>').encode()),'declarations':[r.replace(home,'<HOME>') for r in rows],'option_spellings':len(flags),'prefix_global_spellings':scope,'hidden':hidden}
    evidence={'version':preset,'binary_sha256':expected_sha,'canonical_leaves':sorted(leaves),'group_prefixes':sorted(groups-{root}),'preserved_existing':sorted(old),'global_help_sha256':digest(globalhelp.replace(home,'<HOME>').encode()),'global_declarations':[r.replace(home,'<HOME>') for r in global_rows],'new_commands':proof,'hidden_existing':{name:specs for name,specs in HIDDEN[preset].items() if name in old}}
    return commands,routes,evidence


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('kubectl',type=Path);p.add_argument('helm',type=Path);p.add_argument('--root',type=Path,default=ROOT);args=p.parse_args()
    # Existing base entries are stable, not derived from the expanded module.
    from docflags_presets import _EXTENDED_PRESETS
    old_k=set(_EXTENDED_PRESETS['kubectl-1.35']['commands'])|{'kubectl run'}
    old_h=set(_EXTENDED_PRESETS['helm-3.17.3']['commands'])|{'helm list'}
    assert len(old_k)==30 and len(old_h)==21
    k,kr,kp=capture(args.kubectl.resolve(),'kubectl-1.35','kubectl',KUBE_SHA,old_k,95,'kubectl')
    h,hr,hp=capture(args.helm.resolve(),'helm-3.17.3','helm',HELM_SHA,old_h,48,'cobra')
    hp['archive_sha256']=HELM_ARCHIVE_SHA
    kp['optional_value_sources']=['https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/util/helpers.go','https://github.com/kubernetes/kubectl/blob/v0.35.0/pkg/cmd/delete/delete_flags.go']
    data={'kubectl-1.35':k,'helm-3.17.3':h};routes={'kubectl-1.35':kr,'helm-3.17.3':hr}
    module='"""Expanded kubectl and Helm leaf inventories from exact release help."""\n\n'
    module+='KUBEHELM_HIDDEN_EXISTING = '+pprint.pformat({n:{cmd:encode(f) for cmd,f in e['hidden_existing'].items()} for n,e in [('kubectl-1.35',kp),('helm-3.17.3',hp)]},width=115,sort_dicts=True)+'\n\n'
    module+='KUBEHELM_COMMANDS = '+pprint.pformat(data,width=115,sort_dicts=True)+'\n\nKUBEHELM_ROUTES = '+pprint.pformat(routes,width=115,sort_dicts=True)+'\n'
    (args.root/'docflags_kubehelm_presets.py').write_text(module)
    (args.root/'fixtures/presets/kubehelm-expanded-provenance.json').write_text(json.dumps({'kubectl-1.35':kp,'helm-3.17.3':hp},sort_keys=True,indent=2)+'\n')
    for name,evidence in [('kubectl-1.35',kp),('helm-3.17.3',hp)]: print(name,len(evidence['new_commands']),sum(row['option_spellings'] for row in evidence['new_commands'].values()))


if __name__=='__main__':main()
