"""Deterministic generated exact-target state, location and abstention checks."""
import argparse
import json
from pathlib import Path
import random
import re
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from docflags_target_audit import audit_target_document

# Fixed expectations, not derived from the catalog under test. Native
# Buildx and pnpm version-difference attestations precede these regressions.
FAMILIES=(
    ('gh','2.46.0','2.108.0','gh pr list --search DOCFLAGS_VALUE_SENTINEL',None),
    ('buildx','0.20.1','0.39.1','docker buildx bake','--jobs 2'),
    ('pnpm','11.25.0','12.30.1','pnpm update','--long'),
)
UNKNOWN='--docflags-target-fuzz-zzzz'
PRIVATE='DOCFLAGS_VALUE_SENTINEL'


def run(seed,cases,noise):
    rng=random.Random(seed);failures=[];stats={'mixed_documents':0,'expected_checked':0,'expected_findings':0,'expected_abstentions':0,'noise':0};start=time.perf_counter();digests={}
    for i in range(cases):
        family,old,new,command,difference=rng.choice(FAMILIES)
        language=rng.choice(('bash','sh','shell'))
        body=[];expected=[];checked=0;unchecked=0;ignored=0
        def line(s):
            body.append(s);return len(body)
        def block(cmd,decl,preset,flag=None,override=None,hidden=False,continued=False):
            nonlocal checked,unchecked
            open_at=line('```'+language+(f' docflags-target={family}@{override}' if override else ''))
            if continued and flag:
                command_line=line(cmd+' \\');flag_line=line('  '+flag)
            else:
                command_line=line(cmd+(' '+flag if flag else ''));flag_line=command_line
            line('```')
            if hidden:return
            if preset is None:unchecked+=1;return
            checked+=1
            if flag:
                expected.append((preset,flag.split()[0],command_line,flag_line,open_at if override else decl,'code-fence-target' if override else 'document-directive'))
        # Randomize the document's declared version, then restore it after
        # a fence-local override. Known differing flag is tested separately.
        first,second=(old,new) if rng.random()<.5 else (new,old)
        d=line(f'<!-- docflags:target {family}={first} -->')
        block(command,d,f'{family}-{first}')
        block(command,d,f'{family}-{second}',UNKNOWN,override=second,continued=rng.random()<.5)
        block(command,d,f'{family}-{first}',UNKNOWN,continued=rng.random()<.5)
        if difference:
            # Both versions are checked; only the older version rejects the
            # exact known spelling. The argument value is never a finding.
            for version in (new,old):
                open_at=line(f'```{language} docflags-target={family}@{version}')
                cmd_at=line(command+' '+difference);line('```');checked+=1
                if version==old:expected.append((f'{family}-{old}',difference.split()[0],cmd_at,cmd_at,open_at,'code-fence-target'))
        line('<!--');line(f'<!-- docflags:target {family}=99.99.99 -->');line('-->')
        # A fenced output directive must not override the active declaration.
        line('```text');line(f'<!-- docflags:target {family}=99.99.99 -->');line('```')
        block(command,d,f'{family}-{first}',UNKNOWN)
        bad_decl=line(f'<!-- docflags:target {family}=99.99.99 -->')
        block(command,bad_decl,None,UNKNOWN)
        bad_decl=line(f'<!-- docflags:target {family}={old} {family}={new} -->')
        block(command,bad_decl,None,UNKNOWN)
        bad_decl=line(f'<!-- docflags:target {family}=v{PRIVATE} -->')
        block(command,bad_decl,None,UNKNOWN)
        final=line(f'<!-- docflags:target {family}={new} -->')
        block(command,final,f'{family}-{new}',UNKNOWN)
        line(f'```{language}');line('$DYNAMIC_COMMAND '+UNKNOWN);line('```')
        ignored+=1
        doc='\n'.join(body)+'\n'
        try:
            r=audit_target_document(doc)
            s=r['summary'];found=[(x['preset'],x['flag'],x['line'],x.get('flag_line',x['line']),x['target_declaration_line'],x['target_source_kind']) for x in r['findings']]
            assert not r['partial'], 'unexpected partial report'
            assert found==expected, 'wrong finding/route/physical line: '+repr(found)
            assert s['checked']==checked and s['recognized_unchecked']==unchecked and s['ignored']==ignored, 'counts disagree: '+repr(s)
            assert s['read']==checked+unchecked+ignored and sum(r['check_outcomes'].values())==checked, 'counts do not reconcile'
            assert r['checks']['failures'], 'missing target gate'
            assert PRIVATE not in json.dumps(r), 'value disclosure'
            for row in r['catalogs']:
                assert re.fullmatch('sha256:[0-9a-f]{64}',row['digest']), 'bad digest'
                assert digests.setdefault(row['preset'],row['digest'])==row['digest'], 'unstable preset digest'
            for f in r['findings']:
                assert f['catalog_digest']==digests[f['preset']], 'wrong finding digest'
                fl=body[f.get('flag_line',f['line'])-1];col=f.get('column')
                assert col and fl[col-1:].startswith(f['flag']), 'wrong physical column'
        except Exception as exc:
            failures.append({'case':i,'document':doc,'error':str(exc)})
        stats['mixed_documents']+=1;stats['expected_checked']+=checked;stats['expected_findings']+=len(expected);stats['expected_abstentions']+=unchecked+ignored
        if len(failures)>=10:break
    chars="'-\"`$\\\n#|&;<>()[]{}@=0123 abc\t~?é🐍"
    for i in range(noise):
        fragment=''.join(rng.choice(chars) for _ in range(rng.randint(0,320)))
        doc='```'+rng.choice(('bash','powershell','text'))+'\n'+fragment+'\n```\n'
        try:
            r=audit_target_document(doc);s=r['summary']
            assert s['checked']==0 and not r['findings'], 'checked noise without exact target'
            assert not r['partial'] and s['read']==s['uncatalogued']+s['ignored'], 'unexpected partial or unbalanced noise'
        except Exception as exc:failures.append({'noise':i,'document':doc,'error':str(exc)})
        stats['noise']+=1
        if len(failures)>=10:break
    return {'seed':seed,'statistics':stats,'failures':failures,'elapsed_seconds':round(time.perf_counter()-start,3),'limitations':'Generated state/position/abstention regressions, not an independent accuracy sample or runtime validation.'}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--seed',type=int,default=20261226);p.add_argument('--cases',type=int,default=100);p.add_argument('--noise',type=int,default=200);a=p.parse_args(argv);r=run(a.seed,a.cases,a.noise);print(json.dumps(r,indent=2));return int(bool(r['failures']))

if __name__=='__main__':raise SystemExit(main())
