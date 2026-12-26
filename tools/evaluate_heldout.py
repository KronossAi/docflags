"""Offline held-out real-document coverage and independent native-label evaluation.

Coverage is not correctness. Real docs have no inferred runtime target or validity.
Only preselected benign native controls with independently observed labels enter
precision/recall. Unresolved native probes and unexecuted dynamic cases stay
ambiguous. No public-doc examples are executed by this evaluator.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import importlib.util
import json
from pathlib import Path
import shlex
import subprocess
import sys
import time

if __package__:
    from .evaluate_public_docs import STABLE, EXPANDED, manifest_paths, findings_public
else:
    from evaluate_public_docs import STABLE, EXPANDED, manifest_paths, findings_public

SENTINEL="--docflags-heldout-absent"


def render(family, argv, fmt):
    tokens=[family,*argv]
    command=shlex.join(tokens)
    if fmt=='markdown':return f'```sh\n{command}\n```\n','markdown'
    if fmt=='rst':return f'.. code-block:: bash\n\n   {command}\n','rst'
    if fmt=='asciidoc':return f'[source,bash]\n----\n{command}\n----\n','asciidoc'
    if fmt=='fish':return f'```fish\n{command}\n```\n','markdown'
    if fmt=='cmd':return f'```cmd\n{subprocess.list2cmdline(tokens)}\n```\n','markdown'
    if fmt=='dockerfile':return 'FROM fixture\nRUN '+json.dumps(tokens)+'\n','dockerfile'
    if fmt=='github-workflow':return 'name: heldout\non: push\njobs:\n  probe:\n    runs-on: ubuntu-latest\n    steps:\n      - run: |\n          '+command+'\n','github-workflow'
    raise ValueError('unknown fixture format')


def metric(n,d):return round(100*n/d,2) if d else None


def real_coverage(manifest,root,names):
    from docflags import source_lint,command_records
    from docflags_report import audit_files,catalog_scope
    from docflags_presets import load_preset
    from docflags_onboarding import merge_presets
    paths=manifest_paths(manifest,root);specs=merge_presets(names,load_preset)
    t=time.perf_counter();scope=catalog_scope(specs,'structured')
    report=audit_files(paths,root,specs,source_lint,command_records,Counter(),'structured',scope)
    elapsed=(time.perf_counter()-t)*1000
    repos=defaultdict(Counter)
    for row in report['files']:
        name='/'.join(row['file'].split('/')[:2]);repos[name].update({k:row[k] for k in ('read','checked','uncatalogued','ignored','findings')})
    return {'presets':names,'elapsed_ms':round(elapsed,2),'summary':report['summary'],
            'repositories':dict((key,dict(val)) for key,val in sorted(repos.items())),
            'files':[{k:row[k] for k in ('file','read','checked','uncatalogued','ignored','findings')} for row in report['files']],
            'findings_unadjudicated':findings_public(report),
            **({'coverage_diagnostics':report['coverage_diagnostics']} if 'coverage_diagnostics' in report else {})}


def label_cases(plan,labels):
    planned=[]
    for group in plan['groups']:
        for n,args in enumerate(group['cases']):planned.append((f'{group["family"]}-{n+1:02d}',group['family'],group['preset'],args))
    if len(labels['cases'])!=len(planned):raise ValueError('label inventory differs from predeclared plan')
    cases=[]
    for index,(case,row) in enumerate(zip(planned,labels['cases'])):
        id_,family,preset,args=case;p=2 if family=='gh' else 0 if family=='rg' else 1
        expected_mutant=args[:p]+[SENTINEL]+args[p:];fmt=plan['formats'][index%len(plan['formats'])]
        if (row['id'],row['family'],row['preset'],row['argv'],row['mutant_argv'],row['format'])!=(id_,family,preset,args,expected_mutant,fmt):raise ValueError('native label identity differs from plan')
        if type(row['base_accepted']) is not bool or type(row['mutant_rejected']) is not bool:raise ValueError('invalid label evidence')
        # Do not score a mutation as invalid if the same unmutated input was
        # not independently accepted by the native probe.
        for variant,words,label in [('base',args,'valid' if row['base_accepted'] else 'ambiguous'),('mutant',expected_mutant,'invalid' if row['base_accepted'] and row['mutant_rejected'] else 'ambiguous')]:
            doc,kind=render(family,words,fmt);cases.append({'id':id_+'-'+variant,'preset':preset,'family':family,'format':fmt,'document_format':kind,'document':doc,'label':label})
    for row in plan['ambiguous_controls']:
        cases.append({**row,'family':'ambiguous-control','format':'markdown','document_format':'markdown','label':'ambiguous'})
    return cases


def evaluate_native(plan,labels):
    from docflags import source_lint, __version__
    from docflags_presets import PRESETS,load_preset
    started=time.perf_counter();cases=label_cases(plan,labels);results=[];cache={};stats=Counter();by_label=defaultdict(Counter)
    for case in cases:
        label=case['label'];preset=case['preset'];stats['total']+=1;by_label[label]['total']+=1
        checked=0;flags=[];availability='checked-or-abstained'
        if preset not in PRESETS:
            availability='preset-unavailable'
        elif case['document_format'] in ('dockerfile','github-workflow') and __version__=='1.4.0':
            availability='format-unavailable'
        elif case['document_format']=='github-workflow' and importlib.util.find_spec('yaml') is None:
            availability='optional-parser-unavailable'
        else:
            if preset not in cache:cache[preset]=load_preset(preset)
            # This evaluator tests spelling coverage, not runtime validity.
            findings,checked=source_lint(case['document'],cache[preset],shell_mode='structured',document_format=case['document_format'])
            flags=[str(row['flag']) for row in findings]
        by_label[label]['matched']+=bool(checked);by_label[label]['diagnostic_records']+=bool(flags)
        stats['matched']+=bool(checked)
        if label=='valid':stats['false_positive_findings']+=len(flags);stats['valid_clean_checked']+=bool(checked and not flags)
        elif label=='invalid':
            tp=SENTINEL in flags;stats['true_positive_controls']+=tp;stats['false_positive_findings']+=len(flags)-int(tp);stats['missed_invalid_controls']+=not tp
        else:stats['ambiguous_diagnostic_records']+=bool(flags)
        results.append({k:case[k] for k in ('id','preset','family','format','label')}|{'checked':checked,'flags':flags,'availability':availability})
    tp=stats['true_positive_controls'];fp=stats['false_positive_findings'];invalid=by_label['invalid']['total'];confirmed=invalid+by_label['valid']['total'];matched=by_label['invalid']['matched']+by_label['valid']['matched']
    return {'description':'Native spelling controls only: explicit independent acceptance and exact sentinel rejection. Ambiguous controls excluded from precision/recall; unavailable catalogs/formats count as unvalidated/missed. Precision counts unexpected flags as false positives. No runtime validity or population claim.',
            'elapsed_ms':round((time.perf_counter()-started)*1000,2),'by_label':{k:dict(v) for k,v in sorted(by_label.items())},'metrics':{**dict(stats),'precision_percent':metric(tp,tp+fp),'recall_percent':metric(tp,invalid),'confirmed_coverage_percent':metric(matched,confirmed),'all_control_coverage_percent':metric(stats['matched'],stats['total'])},'cases':results}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--corpus',type=Path,required=True);p.add_argument('--native-plan',type=Path,required=True);p.add_argument('--native-labels',type=Path,required=True);p.add_argument('--engine-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--development-buildx-preset',help='Explicit post-holdout catalog sensitivity; not independent evidence');p.add_argument('--development-preset',action='append',default=[],help='Explicit post-holdout family addition or version replacement; never independent evidence');a=p.parse_args()
    if a.output.exists():raise ValueError('output already exists')
    manifest=json.loads(a.manifest.read_text());plan_bytes=a.native_plan.read_bytes();labels=json.loads(a.native_labels.read_text());plan=json.loads(plan_bytes)
    if labels['plan_sha256']!=hashlib.sha256(plan_bytes).hexdigest():raise ValueError('native labels do not target the exact plan')
    sys.path.insert(0,str(a.engine_root.resolve(strict=True)))
    from docflags import __version__
    from docflags_presets import PRESETS
    result={'schema_version':1,'engine_version':__version__,'manifest_sha256':hashlib.sha256(a.manifest.read_bytes()).hexdigest(),'native_plan_sha256':labels['plan_sha256'],'native_labels_sha256':hashlib.sha256(a.native_labels.read_bytes()).hexdigest(),'real_documents':len(manifest['sources']),'real_repositories':len({row['repo'] for row in manifest['sources']}),'excluded_sources':len(manifest['excluded']),'real_coverage_common':real_coverage(manifest,a.corpus.resolve(strict=True),STABLE)}
    if __version__!='1.4.0':
        expanded=[{'pip-26.3':'pip-26.3.1','pnpm-11.25.0':'pnpm-12.30.1'}.get(name,name) for name in EXPANDED]+['buildx-0.20.1']
        if a.development_buildx_preset:
            if not a.development_buildx_preset.startswith('buildx-') or a.development_buildx_preset not in PRESETS:raise ValueError('invalid Buildx sensitivity preset')
            expanded=[a.development_buildx_preset if x=='buildx-0.20.1' else x for x in expanded]
            result['development_replay']='Catalog changed after held-out results; not a new independent score.'
        seen=set()
        if a.development_buildx_preset:seen.add('buildx')
        for selected in a.development_preset:
            if selected not in PRESETS:raise ValueError('unknown sensitivity preset')
            family=selected.rsplit('-',1)[0]
            if family in seen:raise ValueError('duplicate sensitivity family')
            seen.add(family);matching=[x for x in expanded if x.rsplit('-',1)[0]==family]
            if len(matching)>1:raise ValueError('ambiguous sensitivity family')
            expanded=[selected if x in matching else x for x in expanded] if matching else expanded+[selected]
            result['development_replay']='Catalog changed after held-out results; not a new independent score.'
        if not set(expanded)<=set(PRESETS):raise ValueError('candidate catalog inventory changed; choose explicit versions')
        result['real_coverage_expanded']=real_coverage(manifest,a.corpus.resolve(strict=True),expanded)
    elif a.development_buildx_preset or a.development_preset:raise ValueError('development replay requires candidate engine')
    result['native_controls']=evaluate_native(plan,labels)
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
