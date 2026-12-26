"""Measure audit-local identical-document caching with exact report parity."""
import argparse
from collections import Counter
import json
from pathlib import Path
import statistics
import sys
import tempfile
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from docflags import command_records, source_lint
from docflags_onboarding import merge_presets
from docflags_presets import load_preset
from docflags_report import audit_files, catalog_scope
from docflags_target_audit import audit_targets

BODY='''<!-- docflags:target gh=2.108.0 -->
```sh
gh pr list --state open
gh pr list --search "private value" --docflags-absent
gh pr list --limit 3
other-cli --whatever
$DYNAMIC_COMMAND --absent
```
'''


def run(files=60,repeats=20,samples=3):
    if not (2<=files<=100 and 1<=repeats<=30 and 1<=samples<=5):raise ValueError('benchmark bounds')
    specs=merge_presets(['gh-2.108.0'],load_preset);scope=catalog_scope(specs,'structured');results=[]
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        for unique in (False,True):
            paths=[]
            for i in range(files):
                path=root/f'doc-{i:03}.md';path.write_text(BODY*repeats+(f'\nDocument {i}\n' if unique else ''),encoding='utf-8');paths.append(path)
            for mode in ('ordinary','targets'):
                timings={False:[],True:[]};counts=None;report=None;recorded=None
                def audit(enabled,stats):
                    if mode=='targets':return audit_targets(root,cache=enabled,cache_stats=stats)
                    return audit_files(paths,root,specs,source_lint,command_records,Counter(),'structured',scope,cache=enabled,cache_stats=stats)
                for i in range(samples):
                    for enabled in (False,True) if i%2==0 else (True,False):
                        stats={};started=time.perf_counter();current=audit(enabled,stats);timings[enabled].append(time.perf_counter()-started)
                        if report is None:report=current;counts=current['summary']
                        elif current!=report:raise AssertionError('cached and uncached reports differ')
                        if enabled:recorded=stats
                off=statistics.median(timings[False]);on=statistics.median(timings[True])
                results.append({'mode':mode,'corpus':'unique' if unique else 'exact duplicates','documents':files,'read':counts['read'],'checked':counts['checked'],'findings':counts['findings'],'cache_statistics':recorded,'median_disabled_seconds':round(off,4),'median_enabled_seconds':round(on,4),'speed_ratio_disabled_over_enabled':round(off/on,3),'report_parity':True})
    return {'samples_per_mode':samples,'results':results,'limitations':'Synthetic files with literal benign commands, local runtime. Not a real-world performance estimate; file reads and path-specific checks still occur. No persistent or cross-invocation cache.'}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--files',type=int,default=60);p.add_argument('--repeats',type=int,default=20);p.add_argument('--samples',type=int,default=3);a=p.parse_args(argv);print(json.dumps(run(a.files,a.repeats,a.samples),indent=2))

if __name__=='__main__':main()
