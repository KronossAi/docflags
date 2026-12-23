#!/usr/bin/env python3
"""Run four complementary checks on deliberately simple, synthetic Markdown.
No example commands are executed. bash -n only parses extracted fences.
"""
import json, os, re, subprocess, sys
from pathlib import Path

root = Path(__file__).parent.resolve()
files = ['stale.md','corrected.md','broken-style.md','broken-link.md','broken-shell.md']
docflags = os.environ.get('DOCFLAGS', 'docflags')
checks = {
    'markdownlint': [str(root/'node_modules/.bin/markdownlint'), '--config', 'markdownlint.json'],
    'markdown-link-check': [str(root/'node_modules/.bin/markdown-link-check')],
    'docflags': [docflags, '--preset', 'kubectl-1.35','--preset','gh-2.108.0',
                 '--preset','helm-3.17.3','--shell-mode','structured','--format','json','--require-match'],
}
results = dict()
for filename in files:
    path = root/'fixtures'/filename
    output = dict()
    for name,args in checks.items():
        proc = subprocess.run(args + [str(path.relative_to(root))], cwd=root, capture_output=True, text=True, timeout=60)
        output[name] = {'status': proc.returncode, 'stdout':proc.stdout, 'stderr':proc.stderr}
    blocks = re.findall(r'^```bash\n(.*?)^```\s*$',path.read_text(),re.M|re.S)
    results_for_shell = []
    shell_env = {k:v for k,v in os.environ.items() if k not in ('BASH_ENV', 'ENV', 'SHELLOPTS', 'BASHOPTS')}
    for block in blocks:
        proc = subprocess.run(['bash','--noprofile','--norc','-n'], input=block, text=True, capture_output=True, timeout=10, env=shell_env, cwd=root)
        results_for_shell.append({'status':proc.returncode,'stdout':proc.stdout,'stderr':proc.stderr})
    output['bash -n'] = results_for_shell
    assert blocks, filename
    results[filename] = output
print(json.dumps(results,indent=2))

expected = {
    'stale.md': (0, 0, 1, [0,0,0], 3, 3),
    'corrected.md': (0,0,0,[0,0,0],3,0),
    'broken-style.md': (1,0,0,[0],1,0),
    'broken-link.md': (0,1,0,[0],1,0),
    'broken-shell.md': (0,0,2,[2],None,None),
}
for name, (md_status, link_status, df_status, bash_status, matched, findings) in expected.items():
    r = results[name]
    assert (r['markdownlint']['status'], r['markdown-link-check']['status'],r['docflags']['status'],[i['status'] for i in r['bash -n']]) == (md_status,link_status,df_status,bash_status), name
    if matched is not None:
        data=json.loads(r['docflags']['stdout'])
        assert data['matched_examples']==matched and len(data['findings'])==findings,name
    else:
        assert 'no supported example matched the catalog' in r['docflags']['stderr'],name
assert {f['flag'] for f in json.loads(results['stale.md']['docflags']['stdout'])['findings']} == {'--generator','--reviewer','--name'}
print('All 5 expected outcomes verified.',file=sys.stderr)
