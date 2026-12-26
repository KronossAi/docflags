"""Local opt-in pilot for an exact, trusted wheel; no network or publication."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import venv

ROOT=Path(__file__).resolve().parents[1]
STABLE_SHA='8c3f34b5f2fd17e871412815903fd5b0a53d12a2ef44c35d0e2e4da20bc11d65'


def require(condition,message):
    if not condition:raise ValueError(message)


def digest_wheel(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=32*1024*1024,'invalid wheel input')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pilot(wheel,expected_sha,track):
    expected_version={'stable':'1.4.0','candidate':'1.5.0'}[track]
    wheel=Path(wheel).absolute();require(wheel.name==f'docflags-{expected_version}-py3-none-any.whl','wrong wheel version or name')
    require(re.fullmatch('[0-9a-f]{64}',expected_sha) is not None,'expected SHA-256 must be exact lowercase hex')
    require(digest_wheel(wheel)==expected_sha,'wheel SHA-256 mismatch; not installed')
    if track=='stable':require(expected_sha==STABLE_SHA,'stable pilot requires the official released wheel digest')
    start=time.perf_counter();results=[]
    # The caller supplies verified trusted artifacts. No source or documented
    # command from a consumer repository is executed. No index is consulted.
    env={k:v for k,v in os.environ.items() if not (k.startswith('PIP_') or k in ('PYTHONPATH','PYTHONHOME','VIRTUAL_ENV'))}
    env.update(PIP_CONFIG_FILE=os.devnull,PIP_DISABLE_PIP_VERSION_CHECK='1',PIP_NO_INDEX='1')
    with tempfile.TemporaryDirectory(prefix='docflags-pilot-') as tmp:
        work=Path(tmp);venv.EnvBuilder(with_pip=True,symlinks=False).create(work/'venv')
        py=work/'venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
        # Copy into the fresh directory and reverify the actual artifact installed.
        local_wheel=work/wheel.name;shutil.copyfile(wheel,local_wheel)
        require(digest_wheel(local_wheel)==expected_sha,'wheel changed before installation')
        installed=subprocess.run([str(py),'-I','-m','pip','--disable-pip-version-check','install','--no-index','--no-deps','--no-cache-dir',str(local_wheel)],cwd=work,env=env,capture_output=True,timeout=60)
        require(installed.returncode==0,'offline wheel installation failed')
        version=subprocess.run([str(py),'-I','-m','docflags','--version'],cwd=work,env=env,capture_output=True,text=True,timeout=10)
        require(version.returncode==0 and expected_version in version.stdout,'installed engine version mismatch')
        fixtures=ROOT/'fixtures'/'pilot'
        source_files=('stable-good.md','stable-bad.md','unknown.md') if track=='stable' else ('targets-good.md','targets-bad.md','targets-unresolved.md','targets-conflict.md')
        for name in source_files:shutil.copyfile(fixtures/name,work/name)
        base=['audit','--preset','helm-3.17.3','--shell-mode','structured','--require-match'] if track=='stable' else ['audit-targets','--require-targets']
        def audit(name,extra=(),fmt='json'):
            r=subprocess.run([str(py),'-I','-m','docflags',*base,'--root',str(work),'--format',fmt,*extra,name],cwd=work,env=env,capture_output=True,text=True,timeout=20)
            require(r.returncode in (0,1,2),f'{name}: unexpected process status');require(r.stdout.strip(),f'{name}: missing structured report')
            return r.returncode,json.loads(r.stdout)
        cases=(('stable-good.md',0,1,[]),('stable-bad.md',1,1,['--name']),('unknown.md',2,0,[])) if track=='stable' else (
            ('targets-good.md',0,3,[]),('targets-bad.md',1,2,['--reviewers','--long']),('targets-unresolved.md',2,0,[]),('targets-conflict.md',2,0,[]))
        for name,expected_exit,expected_checked,expected_flags in cases:
            code,report=audit(name);s=report['summary'];flags=[x['flag'] for x in report['findings']]
            require((code,s['checked'],flags)==(expected_exit,expected_checked,expected_flags),f'{name}: exact expected status/coverage/findings mismatch')
            require(bool(report['checks']['failures'])==(code==2),f'{name}: gate does not reconcile')
            results.append({'fixture':name,'exit':code,'checked':s['checked'],'findings':flags,'gate_failure':bool(report['checks']['failures'])})
            if expected_exit==1:
                # Simulate reviewed legacy findings only, never silently hide
                # unreviewed output in the real consumer's project.
                (work/'baseline.json').write_text(json.dumps(report),encoding='utf-8')
                bcode,breport=audit(name,['--baseline','baseline.json']);bs=breport['summary']
                require(bcode==0 and bs['checked']==expected_checked and bs['new_findings']==0 and bs['findings']==len(expected_flags),'baseline replay mismatch')
                scode,sarif=audit(name,['--baseline','baseline.json'],'sarif')
                require(scode==0 and not sarif['runs'][0]['results'],'baseline SARIF mismatch')
                results.append({'fixture':name+' with reviewed simulated baseline','exit':0,'checked':bs['checked'],'existing_findings':bs['findings'],'new_findings':0,'sarif_results':0})
        for name in source_files:require((work/name).read_bytes()==(fixtures/name).read_bytes(),'fixture was modified')
    return {'track':track,'installed_version':expected_version,'wheel_sha256':expected_sha,'cases':results,'elapsed_seconds':round(time.perf_counter()-start,3),'limitations':'Local isolated pilot controls only, no external project adoption, hosted CI or production publication.'}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--wheel',type=Path,required=True);p.add_argument('--sha256',required=True);p.add_argument('--track',choices=('stable','candidate'),required=True);a=p.parse_args(argv)
    try:print(json.dumps(pilot(a.wheel,a.sha256,a.track),indent=2));return 0
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:print(f'pilot: {exc}',file=sys.stderr);return 2

if __name__=='__main__':raise SystemExit(main())
