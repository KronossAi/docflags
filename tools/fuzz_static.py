"""Deterministic generated static-document regressions and adversarial input checks."""
import argparse
import json
from pathlib import Path
import random
import shlex
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docflags import source_lint,compile_scan
from docflags_presets import load_preset

# Options and payloads are explicit, independently selected known spellings;
# mutation is inserted on the CLI side, before any positional/payload boundary.
TEMPLATES=[
 ('gh-2.108.0',['gh','pr','list'],[['--state','open'],['--limit','5'],['--search','hello world']],[]),
 ('kubectl-1.35',['kubectl','get','pods'],[['--namespace','default'],['--output','json']],[]),
 ('helm-3.17.3',['helm','list'],[['--namespace','example'],['--output','json']],[]),
 ('docker-27.5.1',['docker','run'],[['--rm'],['--env','NAME=hello world']],['image','app','--payload-flag']),
 ('compose-2.39.4',['docker','compose','-f','compose file.yml','run'],[['--rm'],['--env','NAME=hello world']],['service','app','--payload-flag']),
 ('pip-26.3',['py','-m','pip','--quiet','install'],[['--no-deps'],['--target','example folder']],['package']),
 ('uv-0.13.15',['uv','pip','install'],[['--no-deps']],['package']),
 ('ripgrep-15.2.0',['rg'],[['--hidden'],['--max-depth','2']],['needle','example folder']),
 ('terraform-1.11.4',['terraform','-chdir=infra','plan'],[['-input=false'],['-var-file=settings.tfvars']],[]),
]
UNKNOWN='--docflags-fuzz-zzzz'


def quote(token,powershell):
    if powershell:
        return token if all(c.isalnum() or c in '-_./:=\\' for c in token) else "'"+token.replace("'","''")+"'"
    return shlex.quote(token)


def document(lines,kind,fmt,container):
    if fmt=='rst':return '.. code-block:: '+kind+'\n\n'+'\n'.join('   '+x for x in lines)+'\n'
    if fmt=='asciidoc':return '[source,'+kind+']\n----\n'+'\n'.join(lines)+'\n----\n'
    if container=='quote':return '> ```'+kind+'\n'+'\n'.join('> '+x for x in lines)+'\n> ```\n'
    if container=='list':return '- Example\n  ```'+kind+'\n'+'\n'.join('  '+x for x in lines)+'\n  ```\n'
    return '```'+kind+'\n'+'\n'.join(lines)+'\n```\n'


def run(seed,cases,noise):
    rng=random.Random(seed);plans={};failures=[];stats={'valid':0,'mutated':0,'ignored_data':0,'noise':0};start=time.perf_counter()
    for i in range(cases):
        preset,prefix,groups,payload=rng.choice(TEMPLATES)
        if preset not in plans:
            catalog=load_preset(preset);plans[preset]=(catalog,compile_scan(catalog,'structured'))
        catalog,plan=plans[preset];groups=[list(g) for g in groups];rng.shuffle(groups);opts=[x for group in groups[:rng.randint(0,len(groups))] for x in group]
        ps=rng.random()<.4;kind='powershell' if ps else rng.choice(['bash','sh','shell']);fmt=rng.choice(['markdown','rst','asciidoc']);container=rng.choice(['none','list','quote'])
        tokens=prefix+opts;wrapped=(['env','CHECK=1']+tokens if not ps and rng.random()<.2 else tokens)
        valid=' '.join(quote(t,ps) for t in wrapped+payload)
        valid_doc=document([valid],kind,fmt,container)
        findings,count=source_lint(valid_doc,catalog,shell_mode='structured',document_format=fmt,scan_plan=plan)
        stats['valid']+=1
        if findings or count!=1:failures.append({'case':i,'preset':preset,'kind':'valid','document':valid_doc,'findings':findings,'matched':count})
        first=' '.join(quote(t,ps) for t in wrapped);second=' '.join([UNKNOWN,*[quote(t,ps) for t in payload]])
        lines=[first+' '+second] if rng.random()<.5 else [first+' '+('`' if ps else chr(92)),'  '+second]
        bad_doc=document(lines,kind,fmt,container)
        findings,count=source_lint(bad_doc,catalog,shell_mode='structured',document_format=fmt,scan_plan=plan);stats['mutated']+=1
        if count!=1 or [x['flag'] for x in findings]!=[UNKNOWN] or any(not 1<=x.get('flag_line',x['line'])<=len(bad_doc.splitlines()) for x in findings):failures.append({'case':i,'preset':preset,'kind':'mutation','document':bad_doc,'findings':findings,'matched':count})
        if i%10==0:
            # Hide the same invalid command inside Markdown comments, then
            # ensure the following genuinely visible example is still checked.
            hidden='<!--\n'+document([first+' '+second],kind,'markdown','none')+'-->\n'+document([valid],kind,'markdown','none')
            findings,count=source_lint(hidden,catalog,shell_mode='structured',scan_plan=plan);stats['ignored_data']+=1
            if findings or count!=1:failures.append({'case':i,'preset':preset,'kind':'hidden','document':hidden,'findings':findings,'matched':count})
        if len(failures)>=30:break
    corpus_chars="'-\"`$\\\n#|&;<>()[]{}@=0123 abc\t~?é🐍"
    for i in range(noise):
        preset=rng.choice(TEMPLATES)[0];catalog,plan=plans.get(preset,(None,None))
        if catalog is None:catalog=load_preset(preset);plan=compile_scan(catalog,'structured');plans[preset]=(catalog,plan)
        fragment=''.join(rng.choice(corpus_chars) for _ in range(rng.randint(0,160)))
        doc=document([fragment],rng.choice(['bash','powershell']),'markdown',rng.choice(['none','list','quote']))
        try:
            findings,n=source_lint(doc,catalog,shell_mode='structured',scan_plan=plan)
            if n<0 or any(not 1<=f.get('flag_line',f['line'])<=len(doc.splitlines()) for f in findings):raise AssertionError('invalid result coordinates')
        except Exception as e:failures.append({'case':i,'kind':'noise','preset':preset,'document':doc,'error':str(e)})
        stats['noise']+=1
        if len(failures)>=30:break
    return {'seed':seed,'stats':stats,'failures':failures,'elapsed_seconds':round(time.perf_counter()-start,3),'limitations':'Generated literal examples and random syntax probes, not a statistical accuracy measure or runtime validation.'}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--seed',type=int,default=20261223);p.add_argument('--cases',type=int,default=2500);p.add_argument('--noise',type=int,default=5000);args=p.parse_args(argv);r=run(args.seed,args.cases,args.noise);print(json.dumps(r,indent=2));return int(bool(r['failures']))

if __name__=='__main__':raise SystemExit(main())
