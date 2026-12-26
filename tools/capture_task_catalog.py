"""Capture exact Task 3.55.0 flag spellings, including one conditional flag.

Only help/version requests in an empty private directory; no Taskfile or
actual task is executed. Experiment availability is explicitly unverified in docs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import pprint
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docflags import parse_help
from tools.capture_buildx_catalog import encode

VERSION='3.55.0';COMMIT='19bf8757e1f557c36fe074eb947b44d443af3016'
ARCHIVE_SHA='82ed42072d958476ee5da1619366bcc6bff06cc567eb1403e83be3b03a21dd03'
BINARY_SHA='bc5b1cace9ba23da6ace6c9213524387129dc77c3e8885863d7d39688464d2a2'
METADATA_SHA='7e3c3454aa18679e1102673677497514e023f2d072608150e64de516cab0fa04'
FLAGS_SHA='a019196e419e1c592e9c6bf140e9c985f0470e10ffc2b775ebc2b34d35e0323b'
MAIN_SHA='3002c058cb51224d4d6949caa0725283c586ce60f29f2617dadde78d7b419aab'
EXP_SHA='b02803cef27d44a703a686e14e48d995b935f77b4f1823d6c96f43eb29b090a8'
HELP_SHA='2b120f98c3417720a751ccd3212e0ab16f7b2750b01df195aa433cd79c262172'
ARCHIVE_URL='https://github.com/go-task/task/releases/download/v3.55.0/task_linux_amd64.tar.gz'
SOURCE_URL=f'https://github.com/go-task/task/blob/{COMMIT}/'
CONDITIONAL={'--force-all':'TASK_X_GENTLE_FORCE=1 or equivalent taskrc experiment'}
ROW=re.compile(r'(?:(-[A-Za-z0-9]), )?(--[a-z0-9-]+)(?:(\[=true\|false\])| ([a-z]+))?')
REGISTRATION=re.compile(r'^\s*pflag\.(\w+)\(&[A-Za-z0-9_.]+, "([a-z0-9-]+)",\s*(?:"([A-Za-z0-9])",\s*)?',re.M)


def digest(raw):return hashlib.sha256(raw).hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)


def capture(binary,archive,source,metadata):
    require(digest(binary.read_bytes())==BINARY_SHA and digest(archive.read_bytes())==ARCHIVE_SHA,'wrong official artifact')
    raw=metadata.read_bytes();require(digest(raw)==METADATA_SHA,'wrong release metadata');r=json.loads(raw);assets=[a for a in r['assets'] if a['name']=='task_linux_amd64.tar.gz']
    require(r['tag_name']=='v'+VERSION and not r['draft'] and not r['prerelease'] and len(assets)==1 and assets[0]['digest']=='sha256:'+ARCHIVE_SHA and assets[0]['browser_download_url']==ARCHIVE_URL,'release identity mismatch')
    require(subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()==COMMIT and not subprocess.check_output(['git','-C',str(source),'status','--porcelain','--untracked-files=no'],text=True).strip(),'wrong or modified source')
    files={'internal/flags/flags.go':FLAGS_SHA,'cmd/task/task.go':MAIN_SHA,'experiments/experiments.go':EXP_SHA}
    for name,expected in files.items():require(digest((source/name).read_bytes())==expected,'unexpected source file')
    flags_source=(source/'internal/flags/flags.go').read_text();main=(source/'cmd/task/task.go').read_text();experiments=(source/'experiments/experiments.go').read_text()
    require(main.index('if flags.Help')<main.index('if flags.Init')<main.index('if flags.ClearCache'),'help no longer precedes side effects')
    require('if experiments.GentleForce.Enabled()' in flags_source and 'GentleForce = New("GENTLE_FORCE", config, 1)' in experiments and 'const envPrefix = "TASK_X_"' in experiments,'conditional flag context not attested')
    rows=REGISTRATION.findall(flags_source);calls=re.findall(r'^\s*pflag\.(\w+VarP?)\(',flags_source,re.M);require(len(rows)==len(calls)==48,'unresolved source registration')
    allowed={'BoolVar','BoolVarP','DurationVar','DurationVarP','IntVarP','StringSliceVar','StringVar','StringVarP'};flags={}
    for method,long,short in rows:
        require(method in allowed and bool(short)==method.endswith('P'),'unknown registration arity')
        canonical='--'+long;shape=(canonical,not method.startswith('Bool'))
        for name in [canonical]+(['-'+short] if short else []):
            if name in flags:require(name in {'--force','-f'} and flags[name]==shape,'duplicate source spelling')
            flags[name]=shape
    require(len(flags)==68,'unexpected source inventory')
    def declarations(text):
        flags={};rows=[];active=False
        for line in text.splitlines():
            if line=='Options:':active=True;continue
            if not active or not line.lstrip().startswith('-'):continue
            row=re.split(r' {2,}',line.strip(),maxsplit=1)[0];m=ROW.fullmatch(row);require(m is not None,'unrecognized native declaration')
            short,long,boolean,value=m.groups();require(bool(boolean)!=bool(value),'ambiguous option arity')
            for name in [long]+([short] if short else []):require(name not in flags,'duplicate native spelling');flags[name]=(long,bool(value))
            rows.append(row)
        require(flags==parse_help(text.replace('\nOptions:\n','\nFlags:\n'),'cobra'),'native declarations disagree with engine')
        return flags,rows
    with tempfile.TemporaryDirectory(prefix='docflags-task-') as name:
        home=Path(name);env={'HOME':name,'XDG_CONFIG_HOME':name,'XDG_CACHE_HOME':name,'PATH':'/usr/bin:/bin','LC_ALL':'C'}
        def native(args,extra=None):return subprocess.run([str(binary.resolve()),*args],cwd=home,env={**env,**(extra or {})},stdin=subprocess.DEVNULL,capture_output=True,timeout=8)
        v=native(['--version']);require(v.returncode==0 and v.stdout.strip()==b'3.55.0','unexpected version')
        h=native(['--help']);require(h.returncode==0 and not h.stdout and digest(h.stderr)==HELP_SHA,'unexpected default help')
        default,default_rows=declarations(h.stderr.decode());require(default=={k:v for k,v in flags.items() if k not in CONDITIONAL},'default source/native mismatch')
        experiment={'TASK_X_GENTLE_FORCE':'1'};h2=native(['--help'],experiment);require(h2.returncode==0,'experiment help failed');conditional,conditional_rows=declarations(h2.stderr.decode());require(conditional==flags,'conditional source/native mismatch')
        checks=[]
        for args,extra,expected,marker in [(['--force-all','--help'],{},2,b'unknown flag: --force-all'),(['--force-all','--help'],experiment,0,b'--force-all'),(['build','--docflags-task-absent','--help'],{},2,b'unknown flag: --docflags-task-absent'),(['build','--dry','--help'],{},0,b'Options:'),(['--help','--','--docflags-task-absent'],{},0,b'Options:'),(['--concurrency','2','--help'],{},0,b'Options:')]:
            result=native(args,extra);require(result.returncode==expected and marker in result.stderr,'unexpected help-only result');checks.append({'argv':args,'experiment':bool(extra),'exit':expected,'stderr_sha256':digest(result.stderr)})
    options,aliases=encode(flags);preset={'task-'+VERSION:{'sources':{'task':(ARCHIVE_URL,*[SOURCE_URL+name for name in files])},'commands':{'task':options},'aliases':{'task':aliases},'conditional_options':{'task':CONDITIONAL}}}
    evidence={'version':VERSION,'source_commit':COMMIT,'archive_sha256':ARCHIVE_SHA,'binary_sha256':BINARY_SHA,'release_metadata_sha256':METADATA_SHA,'archive_url':ARCHIVE_URL,'source_hashes':files,'default_help_sha256':HELP_SHA,'experiment_help_sha256':digest(h2.stderr),'default_spellings':len(default),'conditional_spellings':len(flags),'conditional_options':CONDITIONAL,'default_rows':default_rows,'experiment_rows':conditional_rows,'native_controls':checks,'limitations':'Only CLI option spelling and arity; project-defined task names and experimental enablement are not inferred. No Taskfile or task executed.'}
    return preset,evidence


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--binary',type=Path,required=True);p.add_argument('--archive',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--metadata',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();preset,evidence=capture(a.binary.resolve(),a.archive,a.source,a.metadata);a.output_dir.mkdir(parents=True,exist_ok=True)
    (a.output_dir/'docflags_task_presets.py').write_text('"""Task 3.55.0 native/source catalog; generated by tools/capture_task_catalog.py."""\n\nTASK_PRESETS = '+pprint.pformat(preset,width=100,sort_dicts=False)+'\n')
    (a.output_dir/'task-355-provenance.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n');print(evidence['default_spellings'], 'default spellings;',evidence['conditional_spellings'],'including conditional spelling')
if __name__=='__main__':main()
