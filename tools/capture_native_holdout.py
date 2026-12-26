"""Reproduce the preselected benign native spelling labels, not public-doc examples.

Use trusted exact Linux binaries and a checksum-verified pip wheel. The plan is
pinned by hash so edited data cannot introduce new executable arguments. Help
probes and read-only scratch Git/ripgrep commands run in an isolated home.
"""
import argparse, json, hashlib, subprocess, tempfile, os, re, sys, shutil
from pathlib import Path
def main():
    repo=Path(__file__).resolve().parents[1]
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gh',type=Path,required=True);parser.add_argument('--go',type=Path,required=True)
    parser.add_argument('--pip-wheel',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args();out=a.output
    if out.exists():raise ValueError('output already exists')
    plan_path=repo/'fixtures/benchmark/native-heldout-plan.json';plan_bytes=plan_path.read_bytes()
    if hashlib.sha256(plan_bytes).hexdigest()!='514cff7e9fbb63c43362e1ddaf00c1b4c3ba8b8b702e1f478d8aeb060229acd3':raise ValueError('unexpected native fixture plan')
    plan=json.loads(plan_bytes)
    paths={'gh':a.gh.resolve(strict=True),'go':a.go.resolve(strict=True),'pip':a.pip_wheel.resolve(strict=True),'git':Path(shutil.which('git')).resolve(strict=True),'rg':Path(shutil.which('rg')).resolve(strict=True)}
    verified={'gh':'2b97bfda7384af0f6015b4dbe90e5179e85d875e0f074d83b29a38c62ac11bba','go':'309fc42328fbde1e2e57f9f464c0114f7c2a87cd9096c054ea7fb258894168c9','pip':'5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb'}
    for family,digest in verified.items():
        with paths[family].open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(f.read()).hexdigest()
        if actual!=digest:raise ValueError('verified release binary/wheel differs: '+family)
    sentinel='docflags-heldout-absent';meta={};results=[]
    with tempfile.TemporaryDirectory(prefix='df-native-heldout-') as h:
     root=Path(h);(root/'data.txt').write_text('sample\nSample\n');(root/'home').mkdir();(root/'cache').mkdir();
     env={k:os.environ[k] for k in ('PATH','LANG','LC_ALL','SYSTEMROOT') if k in os.environ};env.update(GIT_AUTHOR_DATE='2026-12-26T00:00:00Z',GIT_COMMITTER_DATE='2026-12-26T00:00:00Z',HOME=str(root/'home'),XDG_CONFIG_HOME=str(root/'home'),GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_TERMINAL_PROMPT='0',GIT_PAGER='cat',GH_CONFIG_DIR=str(root/'home'),GH_PROMPT_DISABLED='1',GH_NO_UPDATE_NOTIFIER='1',GOPROXY='off',GOSUMDB='off',GOENV='off',GOTOOLCHAIN='local',GOCACHE=str(root/'cache'),PIP_CONFIG_FILE=os.devnull,PIP_DISABLE_PIP_VERSION_CHECK='1',PIP_NO_INDEX='1',NO_COLOR='1')
     def run(args):return subprocess.run(args,cwd=root,env=env,capture_output=True,timeout=10)
     def git(*args):r=run([str(paths['git']),*args]);assert r.returncode==0,(args,r.stderr)
     git('init','-q','-b','main');git('-c','user.name=DocFlags fixture','-c','user.email=fixture@example.invalid','add','data.txt');git('-c','user.name=DocFlags fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture')
     def prefix(family):
      if family=='pip':return [sys.executable,'-I','-c','import sys;sys.path.insert(0,sys.argv.pop(1));from pip._internal.cli.main import main;sys.exit(main())',str(paths[family])]
      return [str(paths[family])]
     for group in plan['groups']:
      family=group['family'];version_args=['version'] if family=='go' else ['--version'];v=run(prefix(family)+version_args);version=v.stdout.decode('utf-8','replace').splitlines()[0];version=re.sub(r'from .+? \(python','(python',version) if family=='pip' else version;expected={'gh':'2.108.0','git':'2.56.1','rg':'15.2.0','go':'go1.27.5','pip':'26.3.1'}[family];
      if expected not in version:raise ValueError('native version mismatch: '+family)
      digest=hashlib.sha256(paths[family].read_bytes()).hexdigest();meta[family]={'observed_version':version,'artifact_sha256':digest,'provenance':'verified public release artifact' if family in ('gh','go','pip') else 'local installed executable; digest and version recorded, not independently release-checksummed'}
      for n,args in enumerate(group['cases']):
       long='--'+sentinel;prefix_len=2 if family=='gh' else 0 if family=='rg' else 1;mutant=args[:prefix_len]+[long]+args[prefix_len:]
       # Only explicit controlled help/readonly commands; never public example text.
       extra=['--help'] if family in ('gh','pip') else ['-h'] if family=='go' and args[0] not in ('env','version') else []
       base=run(prefix(family)+args+extra);bad=run(prefix(family)+mutant+extra)
       output=base.stdout+base.stderr;badoutput=bad.stdout+bad.stderr
       accepted=base.returncode==0;rejected=bad.returncode!=0 and sentinel.encode() in badoutput.lower()
       item={'id':f'{family}-{n+1:02d}','preset':group['preset'],'family':family,'argv':args,'mutant_argv':mutant,'native_probe_suffix':extra,'base_exit':base.returncode,'mutant_exit':bad.returncode,'base_output_sha256':hashlib.sha256(output).hexdigest(),'mutant_output_sha256':hashlib.sha256(badoutput).hexdigest(),'base_accepted':accepted,'mutant_rejected':rejected,'format':plan['formats'][len(results)%len(plan['formats'])]}
       # Preserve only bounded diagnostic evidence, not arbitrary terminal output.
       if rejected:item['mutant_diagnostic']=next((line.decode('utf-8','replace')[:240] for line in badoutput.splitlines() if sentinel.encode() in line.lower()),'')
       results.append(item);print(item['id'],base.returncode,bad.returncode,accepted,rejected,item['format'],flush=True)
       if not accepted:print('BASE UNPROVEN:',output.decode('utf-8','replace')[:180],flush=True)
       if not rejected:print('MUTANT UNPROVEN:',badoutput.decode('utf-8','replace')[:180],flush=True)
       out.write_text(json.dumps({'schema_version':1,'plan_sha256':hashlib.sha256(plan_bytes).hexdigest(),'native':meta,'cases':results},indent=2,sort_keys=True)+'\n')
    print('TOTAL',len(results),'accepted',sum(x['base_accepted'] for x in results),'rejected',sum(x['mutant_rejected'] for x in results),flush=True)

if __name__=="__main__":main()
