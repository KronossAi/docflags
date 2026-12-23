"""Evaluate manually labeled regression cases, no example execution."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

# Running from tools/ must import the reviewed checkout rather than a public install.
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docflags import source_lint
from docflags_presets import load_preset


def evaluate(corpus):
    if corpus.get('schema_version')!=1:raise ValueError('unsupported benchmark schema')
    totals=Counter();groups=defaultdict(Counter);mismatches=[];seen=set();catalogs={}
    for case in corpus['cases']:
        id=case['id']
        if id in seen:raise ValueError(f'duplicate case {id}')
        seen.add(id);preset=case['preset']
        if preset not in catalogs:catalogs[preset]=load_preset(preset)
        findings,count=source_lint(case['document'],catalogs[preset],shell_mode=case['mode'],strict_options=case['strict'],document_format=case['format'],prompted_fences=case['prompts'],quoted_variables=case['variables'])
        # Physical flag coordinates when available; command start in conservative mode.
        expected=Counter((x['line'],x['flag'],x['kind']) for x in case['expected_findings'])
        actual=Counter((x.get('flag_line',x['line']),x['flag'],x.get('kind','unknown-option')) for x in findings)
        row=Counter(cases=1,expected_matches=case['expected_matched'],actual_matches=count,true_positive=sum((expected&actual).values()),false_positive=sum((actual-expected).values()),false_negative=sum((expected-actual).values()),coverage_mismatch=int(count!=case['expected_matched']),exact_case=int(expected==actual and count==case['expected_matched']))
        totals.update(row);groups[case['category']].update(row)
        if not row['exact_case']:
            mismatches.append({'id':id,'expected_matched':case['expected_matched'],'actual_matched':count,'missing':list((expected-actual).elements()),'unexpected':list((actual-expected).elements())})
    def measures(row):
        tp,fp,fn=row['true_positive'],row['false_positive'],row['false_negative']
        return dict(row,precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None)
    return {'schema_version':1,'limitations':'Fixed manually labeled synthetic/reconstructed regression cases, not statistical precision or recall estimates for repositories in the wild.','summary':measures(totals),'categories':{k:measures(v) for k,v in sorted(groups.items())},'mismatches':mismatches}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cases',type=Path,default=ROOT/'fixtures/benchmark/cases.json');p.add_argument('--fail-on-regression',action='store_true');args=p.parse_args(argv)
    report=evaluate(json.loads(args.cases.read_text(encoding='utf-8')));print(json.dumps(report,indent=2));return int(args.fail_on_regression and bool(report['mismatches']))

if __name__=='__main__':raise SystemExit(main())
