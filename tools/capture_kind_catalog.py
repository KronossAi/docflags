"""Capture kind v0.33.0 leaf flag spellings from pinned source and help only.

No container engine, Kubernetes cluster, image, kubeconfig or documented
command is accessed. Root and unsupported parent scopes are not inferred.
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
from tools.capture_buildx_catalog import parse_rows,encode

VERSION='0.33.0'
COMMIT='407a9675e6d9af1200b5f57f9ca52ec6cdacce74'
SHA='aee6151561422756b764a4ae28e7f44cda5af5a9eead3cc9985112b1de8d8e0d'
METADATA_SHA='3e39d2909cacc101538e00141aa24c701ab721adffdd747b30a71dd820c48ab3'
BINARY_URL='https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0/kind-linux-amd64'
SOURCE_URL=f'https://github.com/kubernetes-sigs/kind/blob/{COMMIT}/pkg/cmd/kind/'
DOC_COMMIT='a4c7cd678448e6e8e098151b1213638b8402ae7a'
DOC_CONFIG_SHA='35c245c45114f86191606dd1d6097ed3571c71214236635afbee369550890af6'
DOC_SHORTCODE_SHA='e922a8d62bf6abdd6e4d5fab965b64c34e7069fcd156131e3f1e8ac33c06e70b'
COBRA_COMMIT='a0a6ae020bb3899ff0276067863e50523f897370'
COBRA_SHA='59a0d770bb4e2e52e24e8107551f2e2e4c39c7a9ee89e448dccd674bca8db684'
COBRA_URL=f'https://github.com/spf13/cobra/blob/{COBRA_COMMIT}/command.go'
GO_MOD_URL=f'https://github.com/kubernetes-sigs/kind/blob/{COMMIT}/go.mod'
LEAF_FILES={
 'build node-image':'build/nodeimage/nodeimage.go',
 'completion bash':'completion/bash/bash.go','completion fish':'completion/fish/fish.go',
 'completion powershell':'completion/powershell/powershell.go','completion zsh':'completion/zsh/zsh.go',
 'create cluster':'create/cluster/createcluster.go','delete cluster':'delete/cluster/deletecluster.go','delete clusters':'delete/clusters/deleteclusters.go',
 'export kubeconfig':'export/kubeconfig/kubeconfig.go','export logs':'export/logs/logs.go',
 'get clusters':'get/clusters/clusters.go','get nodes':'get/nodes/nodes.go','get kubeconfig':'get/kubeconfig/kubeconfig.go',
 'load docker-image':'load/docker-image/docker-image.go','load image-archive':'load/image-archive/image-archive.go','version':'version/version.go','help':'root.go',
}
GROUPS={'','build','completion','create','delete','export','get','load'}
SENTINEL='--docflags-kind-absent'


def digest(raw):return hashlib.sha256(raw).hexdigest()

def require(condition,message):
    if not condition:raise ValueError(message)


def source_flags(text,scope='Flags'):
    # Exact pinned Go files use only these literal pflag registrations. Fail on
    # any unknown method/shape rather than generalizing a source parser.
    pattern=rf'cmd\.{scope}\(\)\.(\w+)\(\s*&flags\.\w+,\s*"([a-z0-9-]+)",\s*(?:"([A-Za-z0-9])",\s*)?'
    calls=re.findall(rf'cmd\.{scope}\(\)\.(\w+)\(',text)
    rows=re.findall(pattern,text)
    require(len(rows)==len(calls),'unresolved source flag declaration')
    flags={}
    for method,long,short in rows:
        require(method in {'Int32VarP','BoolVarP','StringVar','StringVarP','BoolVar','DurationVar','StringSliceVar'},'unknown registration method '+method)
        require(bool(short)==method.endswith('P'),'short alias declaration mismatch')
        canonical='--'+long;shape=(canonical,not method.startswith('Bool'))
        for name in [canonical]+(['-'+short] if short else []):
            require(name not in flags,'duplicate source flag');flags[name]=shape
    return flags


def capture(binary,source,metadata,doc_config,doc_shortcode,cobra_source):
    require(digest(binary.read_bytes())==SHA,'wrong official kind binary')
    raw=metadata.read_bytes();require(digest(raw)==METADATA_SHA,'wrong release metadata capture');release=json.loads(raw)
    asset=[a for a in release['assets'] if a['name']=='kind-linux-amd64']
    require(release['tag_name']=='v'+VERSION and not release['draft'] and not release['prerelease'] and len(asset)==1 and asset[0]['digest']=='sha256:'+SHA and asset[0]['browser_download_url']==BINARY_URL,'release identity mismatch')
    require(subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()==COMMIT,'wrong source tag')
    require(not subprocess.check_output(['git','-C',str(source),'status','--porcelain','--untracked-files=no'],text=True).strip(),'modified kind source')
    require(digest(doc_config.read_bytes())==DOC_CONFIG_SHA and digest(doc_shortcode.read_bytes())==DOC_SHORTCODE_SHA,'wrong pinned documentation context')
    require(re.search(r'^stable = "v0\.33\.0"$',doc_config.read_text(),re.M) and doc_shortcode.read_text().strip()=='{{- site.Params.stable -}}','documentation stable version is not attested')
    root_file=source/'pkg/cmd/kind/root.go';root_text=root_file.read_text()
    require(digest(cobra_source.read_bytes())==COBRA_SHA and 'github.com/spf13/cobra v1.8.0' in (source/'go.mod').read_text(),'unverified generated help dependency')
    require('func (c *Command) InitDefaultHelpCmd()' in cobra_source.read_text() and 'Use:   "help [command]"' in cobra_source.read_text() and 'SetHelpCommand' not in root_text,'generated help source not attested')
    global_flags=source_flags(root_text,'PersistentFlags')
    require(global_flags=={'--quiet':('--quiet',False),'-q':('--quiet',False),'--verbosity':('--verbosity',True),'-v':('--verbosity',True)},'unexpected global flags')
    commands={};aliases={};sources={};routes={};proof={};groups={};unsupported=[]
    with tempfile.TemporaryDirectory(prefix='docflags-kind-') as home:
        env={'HOME':home,'PATH':'/usr/bin:/bin','LC_ALL':'C','DOCKER_HOST':'unix:///nonexistent-docflags.sock','KUBECONFIG':home+'/absent-kubeconfig'}
        def native(args):return subprocess.run([str(binary.resolve()),*args],cwd=home,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=8)
        def help_only(*words):
            result=native([*words,'--help']);require(result.returncode==0,'native help failed');return result.stdout.decode()
        version=native(['version']);require(version.returncode==0 and version.stdout.decode().startswith('kind v0.33.0 '),'unexpected native version')
        pending=[()];leaves={}
        while pending:
            path=pending.pop();key=' '.join(path);raw=help_only(*path);active=False;children=[]
            for line in raw.splitlines():
                if line=='Available Commands:':active=True;continue
                if active and not line.startswith('  '):active=False
                if active and (m:=re.match(r'^  ([a-z][a-z-]*)\s+\S',line)):
                    children.append(path+(m[1],))
            if children:groups[key]=raw;pending.extend(children)
            else:leaves[key]=raw
            require(len(groups)+len(leaves)<=64,'command tree limit')
        require(set(leaves)==set(LEAF_FILES) and set(groups)==GROUPS,'unexpected native command inventory')
        for key,raw in sorted(leaves.items()):
            words=key.split();path=source/'pkg/cmd/kind'/LEAF_FILES[key];text=path.read_text();local=source_flags(text)
            require('DisableFlagParsing' not in text and 'MarkHidden' not in text and 'SetInterspersed' not in text,'unattested parser shape')
            flags,rows=parse_rows(raw);expected={**global_flags,**local,'--help':('--help',False),'-h':('--help',False)}
            require(flags==expected,'native help/source mismatch on '+key)
            reject=native([*words,SENTINEL,'--help']);require(reject.returncode!=0 and f'unknown flag: {SENTINEL}'.encode() in reject.stderr,'unknown option rejection mismatch')
            native_routes={};route_controls=[]
            for pos in range(len(words)):
                for option,arg in [('--quiet',[]),('-q',[]),('--verbosity',['2']),('-v',['2'])]:
                    routed=words[:pos]+[option,*arg]+words[pos:]
                    result=native([*routed,'--help']);require(result.returncode==0 and result.stdout.decode()==raw,'route differs from exact leaf help')
                    route_controls.append({'argv':routed+['--help'],'exit':result.returncode})
                native_routes[pos+1]=sorted(global_flags)
            # Native unknown flag after a positional token must remain a flag
            # for the two load commands; no image operation is actually run.
            if key.startswith('load '):
                result=native([*words,'docflags-sentinel-image',SENTINEL,'--help']);require(result.returncode!=0 and f'unknown flag: {SENTINEL}'.encode() in result.stderr,'positional boundary unverified')
            if key=='help':
                result=native(['help','create','cluster','--config','sample','--help']);require(result.returncode!=0 and b'unknown flag: --config' in result.stderr,'help target flags unexpectedly forwarded')
            full='kind '+key;commands[full],aliases[full]=encode(flags);routes[full]=native_routes;sources[full]=(BINARY_URL,SOURCE_URL+'root.go',COBRA_URL,GO_MOD_URL) if key=='help' else (BINARY_URL,SOURCE_URL+'root.go',SOURCE_URL+LEAF_FILES[key])
            proof[full]={'help_sha256':digest(raw.encode()),'source_sha256':digest(path.read_bytes()),'option_spellings':len(flags),'source_flag_spellings':sorted(local),'declarations':rows,'route_controls':route_controls,'unknown_rejected':True}
        root_flags,_=parse_rows(groups['']);require(root_flags=={**global_flags,'--help':('--help',False),'-h':('--help',False),'--version':('--version',False)},'unexpected root scope')
    preset={'kind-'+VERSION:{'sources':sources,'commands':commands,'aliases':aliases}}
    evidence={'version':VERSION,'source_commit':COMMIT,'binary_sha256':SHA,'release_metadata_sha256':METADATA_SHA,'binary_url':BINARY_URL,'source_url':SOURCE_URL,'documentation_context':{'commit':DOC_COMMIT,'config_sha256':DOC_CONFIG_SHA,'shortcode_sha256':DOC_SHORTCODE_SHA,'stable_version':'v'+VERSION},'leaf_count':len(proof),'option_spellings':sum(x['option_spellings'] for x in proof.values()),'root_source_sha256':digest(root_file.read_bytes()),'generated_help_source':{'commit':COBRA_COMMIT,'sha256':COBRA_SHA,'go_mod_sha256':digest((source/'go.mod').read_bytes()),'target_flags_not_forwarded':True},'excluded_scopes':['kind',*['kind '+g for g in sorted(GROUPS- {''})],*unsupported],'leaves':proof,'limitations':'Only exact advertised command leaves and inherited flag spellings/arity. Group/root/hidden dispatch not inferred. No documents executed, no cluster or container access.'}
    return preset,routes,evidence


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--binary',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--metadata',type=Path,required=True);p.add_argument('--doc-config',type=Path,required=True);p.add_argument('--doc-shortcode',type=Path,required=True);p.add_argument('--cobra-source',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    preset,routes,evidence=capture(a.binary.resolve(),a.source,a.metadata,a.doc_config,a.doc_shortcode,a.cobra_source);a.output_dir.mkdir(parents=True,exist_ok=True)
    (a.output_dir/'docflags_kind_presets.py').write_text('"""Exact kind 0.33.0 leaf inventory; generated by tools/capture_kind_catalog.py."""\n\nKIND_PRESETS = '+pprint.pformat(preset,width=100,sort_dicts=False)+'\n\nKIND_ROUTES = '+pprint.pformat(routes,width=100,sort_dicts=False)+'\n')
    (a.output_dir/'kind-033-provenance.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n');print(evidence['leaf_count'],'leaves',evidence['option_spellings'],'spellings')
if __name__=='__main__':main()
