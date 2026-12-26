"""Reproduce safe, authored detector controls. No documented example is run."""
import argparse,hashlib,json,re,subprocess,tempfile
from pathlib import Path
ROOT_SHA='4524591d2bf29ebc58fec173bfbd82b9293d3a7ca10c9ad43a125626b676554d'
KIND_SHA='aee6151561422756b764a4ae28e7f44cda5af5a9eead3cc9985112b1de8d8e0d'
ROOTS={'build','completion','create','delete','export','get','help','load','version','__complete','__completeNoDesc'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--kind',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if sha(a.kind.read_bytes())!=KIND_SHA or sha(a.source.read_bytes())!=ROOT_SHA:raise ValueError('artifact mismatch')
 if set(re.findall(r'cmd\.AddCommand\(([a-z]+)\.NewCommand\(',a.source.read_text()))|{'help','__complete','__completeNoDesc'}!=ROOTS:raise ValueError('root mismatch')
 controls=[];redirects=[]
 with tempfile.TemporaryDirectory() as home:
  env={'HOME':home,'PATH':'/usr/bin:/bin','LC_ALL':'C','DOCKER_HOST':'unix:///nonexistent-docflags.sock','KUBECONFIG':home+'/absent'}
  for args,expected in [([name],0) for name in sorted(ROOTS)]+[(['docflags-invented-command'],1),(['--verbosity','1','docflags-invented-command'],1),(['create','docflags-invented-command'],0)]:
   r=subprocess.run([str(a.kind.resolve()),*args,'--help'],cwd=home,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=8)
   if r.returncode!=expected or (expected==1 and b'unknown command' not in r.stderr):raise ValueError('unexpected native result')
   controls.append({'argv':args+['--help'],'native_exit':r.returncode,'expected_exit':expected,'stderr_sha256':sha(r.stderr)})
  import sys;sys.path.insert(0,str(Path(__file__).resolve().parents[1]));from docflags_shell import command_segments
  root=Path(home);(root/'probe.py').write_text('import sys,json;print(json.dumps(sys.argv[1:]))\n')
  for suffix in ('--flag > out.json','--value "two words" >> out.json','--value "a > b" > out.json # harmless note','--value=literal --unknown > ./out.json','--empty "" > out.json'):
   out=root/'out.json';out.write_text('');command='python3 probe.py '+suffix;subprocess.run(['/usr/bin/bash','--noprofile','--norc','-c',command],cwd=home,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=5,check=True);actual=json.loads(out.read_text());assert command_segments(command)==[['python3','probe.py',*actual]];redirects.append({'suffix':suffix,'native_argv':actual,'matched':True})
 a.output.write_text(json.dumps({'kind_version':'0.33.0','root_source_sha256':ROOT_SHA,'binary_sha256':KIND_SHA,'root_commands':sorted(ROOTS),'native_controls':controls,'stdout_controls':redirects,'bash_sha256':sha(Path('/usr/bin/bash').read_bytes()),'limitations':'Kind help-only root controls; nested unknown group is not asserted invalid. Authored Bash argv probe in scratch directory. No repository example execution.'},indent=2,sort_keys=True)+'\n');print(len(controls),'kind controls,',len(redirects),'Bash controls')
if __name__=='__main__':main()
