import {fetchPublicReadme,readmePathFormat} from './github-readme.mjs';
import {createPlaygroundReport,serializePlaygroundReport,downloadPlaygroundReport,MAX_EXPORT_FINDINGS} from './playground-report.mjs';
const PYODIDE_BASE='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/';
export const MAX_INPUT=50000;
export const hex = bytes => Array.from(new Uint8Array(bytes), x=>x.toString(16).padStart(2,'0')).join('');
export function validateConfig(config) {
  if(!config || config.schema!==1 || typeof config.version!=='string' || !/^\d+\.\d+\.\d+(?:\.dev\d+)?$/.test(config.version) || !/^[a-f0-9]{64}$/.test(config.sha256 || '') || typeof config.wheel!=='string') throw Error('Invalid playground engine metadata.');
  if(!/^\.\/assets\/docflags-[a-zA-Z0-9_.-]+\.whl$/.test(config.wheel) && !/^https:\/\/files\.pythonhosted\.org\/packages\/[a-zA-Z0-9/_.-]+\.whl$/.test(config.wheel)) throw Error('Unsafe wheel URL.');
  return config;
}
export async function initializeEngine(py,config,bytes){
  validateConfig(config);
  if(!bytes || bytes.byteLength>5*1024*1024)throw Error('Package exceeds size limit');
  const actual=hex(await crypto.subtle.digest('SHA-256',bytes));
  if(actual!==config.sha256)throw Error('Engine checksum mismatch.');
  // Verify wheel structure before extraction, in addition to the release hash.
  py.globals.set('_df_wheel_bytes',new Uint8Array(bytes));py.globals.set('_df_expected_version',config.version);
  try {py.runPython(`
import io, zipfile, re
from email.parser import BytesParser
with zipfile.ZipFile(io.BytesIO(bytes(_df_wheel_bytes.to_py()))) as _df_zip:
    _df_names=_df_zip.namelist()
    _df_dist='docflags-'+_df_expected_version+'.dist-info/'
    _df_allowed={n for n in _df_names if re.fullmatch(r'docflags(?:_[a-z0-9_]+)?\\.py',n)} | {_df_dist+n for n in ('METADATA','WHEEL','entry_points.txt','top_level.txt','RECORD','licenses/LICENSE')}
    if len(_df_names)>128 or len(set(_df_names))!=len(_df_names) or set(_df_names)!=_df_allowed or not {'docflags.py','docflags_presets.py','docflags_review.py'}<=set(_df_names) or sum(x.file_size for x in _df_zip.infolist())>8*1024*1024 or any(x.file_size>2*1024*1024 for x in _df_zip.infolist()) or _df_zip.getinfo(_df_dist+'METADATA').file_size>256*1024:
        raise ValueError('Unsafe or incomplete wheel member set')
    _df_meta=BytesParser().parsebytes(_df_zip.read(_df_dist+'METADATA'))
    if _df_meta['Name']!='docflags' or _df_meta['Version']!=_df_expected_version: raise ValueError('Wheel metadata mismatch')`);
  } finally {for(const key of ['_df_wheel_bytes','_df_expected_version','_df_zip','_df_names','_df_dist','_df_allowed','_df_meta'])try{py.globals.delete(key);}catch{}}
  const purelib=py.runPython('import sysconfig\nsysconfig.get_paths()["purelib"]');
  py.unpackArchive(bytes,'zip',{extractDir:purelib});
  const metadata=JSON.parse(py.runPython('import json, docflags\nfrom docflags_presets import PRESETS, load_preset\nfrom docflags_review import review_scope\njson.dumps({"version":docflags.__version__,"presets":[{"name":name,"commands":sorted(data["commands"]),"review_commands":review_scope(load_preset(name))} for name,data in sorted(PRESETS.items())]})'));
  if(metadata.version!==config.version)throw Error('Engine version mismatch.');
  metadata.wheelSha256=config.sha256;
  // Feature detection retains compatibility with the published 1.4 engine.
  metadata.presetSuggestions=Boolean(py.runPython(`import importlib.util
def _df_has_suggestions():
    if importlib.util.find_spec("docflags_suggest") is None:
        return False
    import docflags_suggest
    return callable(getattr(docflags_suggest,"suggest_from_metadata",None))
_df_has_suggestions()`));
  py.globals.delete('_df_has_suggestions');
  metadata.multiPresets=Boolean(py.runPython(`import importlib.util
def _df_has_merge():
    if importlib.util.find_spec("docflags_onboarding") is None:
        return False
    import docflags_onboarding
    return callable(getattr(docflags_onboarding,"merge_presets",None))
_df_has_merge()`));
  py.globals.delete('_df_has_merge');
  return metadata;
}
export function runCheck(py, params){
  if(typeof params.document!=='string'||params.document.length>MAX_INPUT)throw Error('Please use at most 50,000 characters.');
  if(!['lint','usage','migration','review'].includes(params.mode)||!['markdown','rst','asciidoc'].includes(params.format))throw Error('Invalid check mode.');
  if(params.presets!==undefined){
   if(!Array.isArray(params.presets)||params.presets.length<1||params.presets.length>32||
      params.presets.some(name=>typeof name!=='string'||!/^[-a-z0-9.]{1,80}$/.test(name))||
      params.presets[0]!==params.source||new Set(params.presets).size!==params.presets.length||
      new Set(params.presets.map(presetFamily)).size!==params.presets.length||
      (params.presets.length>1&&!['lint','usage'].includes(params.mode)))throw Error('Choose one version per CLI family for option or usage checks.');
  }
  py.globals.set('_df_text',params.document);py.globals.set('_df_settings',JSON.stringify({...params,document:undefined}));
  try {
    return JSON.parse(py.runPython(`
import json
from docflags import source_lint
import docflags_report
from docflags_presets import load_preset
from docflags_migration import migration_lint
from docflags_review import review_document, unified_patch

def _df_check(text,cfg):
    names=cfg.get('presets') or [cfg['source']]
    if len(names)>1:
        from docflags_onboarding import merge_presets
        source=merge_presets(names,load_preset)
    else:
        source=load_preset(cfg['source'])
    args={'shell_mode':'usage' if cfg['mode']=='usage' else 'structured','document_format':cfg['format'],'prompted_fences':bool(cfg.get('prompts')),'quoted_variables':bool(cfg.get('variables')) if cfg['mode']!='usage' else False}
    if cfg['mode']=='migration':
        target=load_preset(cfg['target'])
        common=set(source)&set(target)
        if not common: raise ValueError('Selected catalogs have no shared command prefixes')
        out=migration_lint(text,source,target,**args)
        out['matched']=out['summary']['shared_matched']
        out['scope']=len(common)
    elif cfg['mode']=='review':
        args.pop('shell_mode')
        out,candidate=review_document(text,source,**args)
        out['matched']=out['reviewed_examples']
        out['scope']=len(out['review_rule_prefixes'])
        patch=''.join(unified_patch(text,candidate,'documentation')) if candidate!=text else ''
        out['patch_truncated']=len(patch)>20000
        out['patch']=patch[:20000]
    else:
        # A reviewed older browser wheel remains compatible until separately upgraded.
        if hasattr(docflags_report,'inspect_document'):
            inspected=docflags_report.inspect_document(text,source,strict_options=bool(cfg.get('strict')),**args)
            out={'matched':inspected['summary']['checked'],'scope':len(source),'findings':inspected['findings'],
                 'coverage':{**inspected['summary'],'definition':docflags_report.DEFINITION},
                 'coverage_diagnostics':inspected['coverage_diagnostics']}
        else:
            rows,count=source_lint(text,source,strict_options=bool(cfg.get('strict')),**args)
            out={'matched':count,'scope':len(source),'findings':rows}
    out['finding_count']=len(out['findings'])
    out['export_findings']=out['findings'][:${MAX_EXPORT_FINDINGS}]
    out['findings']=out['findings'][:100]
    return out
json.dumps(_df_check(_df_text,json.loads(_df_settings)))`));
  } finally {for(const key of ['_df_text','_df_settings','_df_cfg','_df_out','_df_rows','_df_check'])try{py.globals.delete(key);}catch{}}
}
export const SUGGESTION_FILES=['package.json','.tool-versions','.terraform-version','.go-version','go.mod','requirements.txt','requirements-dev.txt','requirements-ci.txt','.docflags.json','mise.toml','.mise.toml','pyproject.toml','Cargo.toml','package-lock.json','npm-shrinkwrap.json','uv.lock','pnpm-lock.yaml','yarn.lock'];
export const MAX_METADATA_BYTES=256*1024;
export function runPresetSuggestions(py,metadata){
 if(!metadata||typeof metadata!=='object'||Array.isArray(metadata))throw Error('Supply literal metadata.');
 const entries=Object.entries(metadata);
 if(!entries.length||entries.length>SUGGESTION_FILES.length||entries.some(([file,value])=>!SUGGESTION_FILES.includes(file)||typeof value!=='string'))throw Error('Use only the supported metadata filenames and text.');
 let bytes=0;
 for(const [,value] of entries){
  if(value.length>MAX_METADATA_BYTES)throw Error('Metadata exceeds the 256 KiB combined limit.');
  bytes+=new TextEncoder().encode(value).length;
  if(bytes>MAX_METADATA_BYTES)throw Error('Metadata exceeds the 256 KiB combined limit.');
 }
 py.globals.set('_df_suggestion_input',JSON.stringify(metadata));
 try{
  return JSON.parse(py.runPython(`from docflags_suggest import suggest_from_metadata
import json
json.dumps(suggest_from_metadata(json.loads(_df_suggestion_input)))`));
 }finally{py.globals.delete('_df_suggestion_input');}
}
export function formatPresetSuggestions(report,presets){
 if(report?.schema!=='docflags-preset-suggestions/v1'||!Array.isArray(report.tools)||!Array.isArray(report.sources)||!Array.isArray(report.suggested_presets))throw Error('Unexpected suggestion report.');
 const names=new Set(presets.map(p=>p.name));
 const labels={'exact-declaration':'Exact declared version','catalog-unavailable':'No exact bundled catalog','conflicting-versions':'Conflicting declarations','constraint-only':'Only a compatibility constraint','unresolved-version':'Version could not be resolved','project-release-candidate':'Contextual own package release','lockfile-resolved-candidate':'Contextual locked dependency','conflicting-lock-candidates':'Conflicting locked versions','lockfile-manager-resolved-candidate':'Contextual locked package manager'};
 const lines=[];
 for(const row of report.tools){
  lines.push(row.family+': '+(row.declared_versions.join(', ')||'no exact pin')+' — '+(labels[row.status]||'Unresolved'));
  if(row.locked_manager_versions?.length)lines.push('  Locked package manager: '+row.locked_manager_versions.join(', '));
  if(row.locked_versions?.length)lines.push('  Locked dependency context: '+row.locked_versions.join(', ')+(row.lockfile_version_mismatch?' (differs from other evidence)':''));
  if(row.project_release_versions?.length)lines.push('  Package release context: '+row.project_release_versions.join(', '));
  if(row.suggested_preset)lines.push('  Suggested: '+row.suggested_preset+(row.configured_version_mismatch?' (differs from configured preset)':''));
  for(const entry of row.evidence)lines.push('  '+entry.file+(entry.line?':'+entry.line:'')+' · '+entry.field+' · '+(entry.version??'no exact version'));
 }
 for(const source of report.sources)if(source.status!=='read')lines.push(source.file+': skipped (invalid or too many declarations)');
 const selectable=report.tools.filter(row=>row.status==='exact-declaration'&&names.has(row.suggested_preset)&&report.suggested_presets.includes(row.suggested_preset)).map(row=>row.suggested_preset);
 return {text:lines.join('\n')||'No recognized version declarations.',choices:[...new Set(selectable)].sort()};
}

const presetFamily=name=>name.slice(0,name.lastIndexOf('-'));
const multiMode=mode=>['lint','usage'].includes(mode);
// Match the shared Python merge rule, including duplicate versions and exact prefix overlap.
export function presetConflict(names,presets){
 const families=new Set(),commands=new Set();
 for(const name of names){
  const entry=presets.find(p=>p.name===name);
  if(!entry)return 'Unknown catalog: '+name;
  const family=presetFamily(name);
  if(families.has(family))return 'Choose only one version of '+family+'.';
  families.add(family);
  for(const command of entry.commands){
   if(commands.has(command))return 'Catalogs overlap at '+command+'. Choose non-overlapping catalogs.';
   commands.add(command);
  }
 }
 return '';
}

const SAMPLES={
 'gh-2.46.0':['gh ruleset view --no-parents','gh ruleset view --parents=false'],
 'gh-2.108.0':['gh pr list --reviewer @me','gh pr list --search "review-requested:@me"'],
 'kubectl-1.35':['kubectl run sample --images=nginx','kubectl run sample --image=nginx'],
 'kubectl-1.29.0':['kubectl get pods --all-namespace','kubectl get pods --all-namespaces'],
 'kubectl-1.17.17':['kubectl run sample --images=nginx','kubectl run sample --image=nginx'],
 'helm-3.17.3':['helm install --name sample ./chart','helm install sample ./chart'],
 'helm-3.17.2':['helm install name ./chart --name name','helm install name ./chart'],
 'docker-27.5.1':['docker ps --filters status=running','docker ps --filter status=running'],
 'uv-0.13.15':['uv pip install --no-dependency requests','uv pip install --no-deps requests'],
 'uv-0.14.0':['uv pip install --no-dependency requests','uv pip install --no-deps requests'],
 'ripgrep-15.2.0':['rg --print0 needle .','rg --null needle .'],
 'ripgrep-16.0.0':['rg --print0 needle .','rg --null needle .'],
 'kind-0.33.0':['kind create cluster --cluster demo','kind create cluster --name demo'],
 'task-3.55.0':['task --dry-run build','task --dry build'],
 'curl-8.14.1':['curl --locatioon https://example.invalid','curl --location https://example.invalid'],
 'curl-windows-8.21.0':['curl.exe --invented --help','curl.exe --help'],
 'powershell-windows-7.6.11':[`Move-Item -DocFlagsAbsentWindows .\\sample c:\\tmp\\sample`,`Move-Item -Path .\\sample -Destination c:\\tmp\\sample -WhatIf`],
 'choco-windows-2.8.0':['choco install --invented','choco install --help'],
 'coreutils-9.7':['cat --numbeer sample.txt','cat --number sample.txt'],
 'python-3.13.5':['python3 -m venv --without-pipp env','python3 -m venv --without-pip env'],
 'procps-4.0.4':['sysctl --namess kernel.hostname','sysctl --names kernel.hostname'],
 'bash-5.2.37':['cd --physicall sample','cd -P sample'],
 'dpkg-1.22.22':['dpkg --instal package.deb','dpkg --install package.deb'],
 'kustomize-5.4.2':['kustomize build --outputt output.yaml .','kustomize build --output output.yaml .'],
 'pip-25.3':['python -m pip install --only-deps package','python -m pip install --no-deps package'],
 'pip-26.3':['python -m pip install --no-dependence package','python -m pip install --no-deps package'],
 'pip-26.3.1':['python -m pip install --no-dependence package','python -m pip install --no-deps package'],
 'terraform-1.11.4':['terraform -chdir=infra plan -var-fiel settings.tfvars','terraform -chdir=infra plan -var-file=settings.tfvars'],
 'compose-2.39.4':['docker compose up --file compose.yml','docker compose -f compose.yml up -d'],
 'buildx-0.20.1':['docker buildx build --platforms linux/amd64 .','docker buildx build --platform linux/amd64 .'],
 'buildx-0.39.1':['docker buildx build --platforms linux/amd64 .','docker buildx build --platform linux/amd64 .'],
 'git-2.56.1':["git clone --depth-typo 1 sample", "git clone --depth 1 sample"],
 'awscli-1.46.3':["aws s3 cp data s3://sample --dry-run", "aws s3 cp data s3://sample --dryrun"],
 'awscli-2.44.8':["aws s3 cp data s3://sample --dry-run", "aws s3 cp data s3://sample --dryrun"],
 'ansible-core-2.21.7':["ansible-playbook --checks play.yml", "ansible-playbook --check play.yml"],
 'pnpm-11.25.0':["pnpm add --save-devel demo", "pnpm add --save-dev demo"],
 'pnpm-12.30.1':["pnpm add demo --save-type", "pnpm add demo --save-types"],
 'go-1.27.5':["go build -rac", "go build -race ./..."],
 'cargo-1.101.0':["cargo build --releasex", "cargo build --release"],
 'yarn-4.19.0':["yarn install --frozen-lockfile", "yarn install --immutable"],
 'npm-12.2.3':["npm install --legacy-peer-dep", "npm install --legacy-peer-deps"],
 'gcloud-596.0.2':["gcloud compute instances list --lim 3", "gcloud compute instances list --limit 3"],
 'azure-cli-2.94.1':["az group list --outputt json", "az group list --output json"]
};
const USAGE_SAMPLES={
 'gh-2.46.0':['gh ruleset view [--no-parents]','gh ruleset view [--parents=false]'],
 'gh-2.108.0':['gh pr list [--reviewer user]','gh pr list [--search query]'],
 'kubectl-1.35':['kubectl run [--images image] [name]','kubectl run [--image image] [name]'],
 'kubectl-1.29.0':['kubectl get [resource] [--all-namespace]','kubectl get [resource] [--all-namespaces]'],
 'kubectl-1.17.17':['kubectl run [--images image] [name]','kubectl run [--image image] [name]'],
 'helm-3.17.3':['helm install [--name release] [name] [chart]','helm install [--namespace namespace] [name] [chart]'],
 'helm-3.17.2':['helm install [--name release] [name] [chart]','helm install [--namespace namespace] [name] [chart]'],
 'docker-27.5.1':['docker ps [--filters status]','docker ps [--filter status]'],
 'uv-0.13.15':['uv pip install [--no-dependency] [package]','uv pip install [--no-deps] [package]'],
 'uv-0.14.0':['uv pip install [--no-dependency] [package]','uv pip install [--no-deps] [package]'],
 'ripgrep-15.2.0':['rg [--print0] [pattern]','rg [--null] [pattern]'],
 'ripgrep-16.0.0':['rg [--print0] [pattern]','rg [--null] [pattern]'],
 'kind-0.33.0':['kind create cluster [--cluster NAME]','kind create cluster [--name NAME]'],
 'task-3.55.0':['task [--dry-run] [TASK]','task [--dry] [TASK]'],
 'curl-8.14.1':['curl [--locatioon] [URL]','curl [--location] [URL]'],
 'coreutils-9.7':['cat [--numbeer] [FILE]','cat [--number] [FILE]'],
 'python-3.13.5':['python3 -m venv [--without-pipp] [ENV_DIR]','python3 -m venv [--without-pip] [ENV_DIR]'],
 'procps-4.0.4':['sysctl [--namess] [VARIABLE]','sysctl [--names] [VARIABLE]'],
 'bash-5.2.37':['cd [--physicall] [DIR]','cd [-P] [DIR]'],
 'dpkg-1.22.22':['dpkg [--instal] [FILE]','dpkg [--install] [FILE]'],
 'kustomize-5.4.2':['kustomize build [--outputt FILE] [DIR]','kustomize build [--output FILE] [DIR]'],
 'pip-25.3':['pip install [--only-deps] [package]','pip install [--no-deps] [package]'],
 'pip-26.3':['pip install [--no-dependence] [package]','pip install [--no-deps] [package]'],
 'pip-26.3.1':['pip install [--no-dependence] [package]','pip install [--no-deps] [package]'],
 'terraform-1.11.4':['terraform plan [--var-fiel settings]','terraform plan [--var-file settings]'],
 'compose-2.39.4':['docker compose up [--file compose]','docker compose up [--detach]'],
 'buildx-0.20.1':['docker buildx build [--platforms PLATFORM]','docker buildx build [--platform PLATFORM]'],
 'buildx-0.39.1':['docker buildx build [--platforms PLATFORM]','docker buildx build [--platform PLATFORM]'],
 'git-2.56.1':["git clone [--depth-typo N] [URL]", "git clone [--depth N] [URL]"],
 'awscli-1.46.3':["aws s3 cp [--dry-run]", "aws s3 cp [--dryrun]"],
 'awscli-2.44.8':["aws s3 cp [--dry-run]", "aws s3 cp [--dryrun]"],
 'ansible-core-2.21.7':["ansible-playbook [--checks] [PLAYBOOK]", "ansible-playbook [--check] [PLAYBOOK]"],
 'pnpm-11.25.0':["pnpm add [--save-devel] [PKG]", "pnpm add [--save-dev] [PKG]"],
 'pnpm-12.30.1':["pnpm add [--save-type] [PKG]", "pnpm add [--save-types] [PKG]"],
 'go-1.27.5':["go build [--rac]", "go build [--race]"],
 'cargo-1.101.0':["cargo build [--releasex]", "cargo build [--release]"],
 'yarn-4.19.0':["yarn install [--frozen-lockfile]", "yarn install [--immutable]"],
 'npm-12.2.3':["npm install [--legacy-peer-dep]", "npm install [--legacy-peer-deps]"],
 'gcloud-596.0.2':["gcloud compute instances list [--lim N]", "gcloud compute instances list [--limit N]"],
 'azure-cli-2.94.1':["az group list [--outputt FORMAT]", "az group list [--output FORMAT]"]
};
const WINDOWS_INVOCATION_PRESETS=new Set(["curl-windows-8.21.0","powershell-windows-7.6.11","choco-windows-2.8.0"]);
const UNRELEASED_PRESETS=new Set([...WINDOWS_INVOCATION_PRESETS,"curl-8.14.1","coreutils-9.7","python-3.13.5","procps-4.0.4","bash-5.2.37","dpkg-1.22.22","kustomize-5.4.2"]);
const NEW_150_PRESETS=new Set(["uv-0.14.0", "task-3.55.0", "kind-0.33.0", "ripgrep-16.0.0", "pip-26.3.1", "buildx-0.20.1", "buildx-0.39.1", "git-2.56.1", "awscli-1.46.3", "awscli-2.44.8", "ansible-core-2.21.7", "pnpm-11.25.0", "pnpm-12.30.1", "go-1.27.5", "cargo-1.101.0", "yarn-4.19.0", "npm-12.2.3", "gcloud-596.0.2", "azure-cli-2.94.1"]);
const REVIEWED_RELEASES={
 '1.3.0':'6299fca98100a2f9b9b0e91e74e3b1c59b3552df',
 '1.4.0':'3a9836c8a25ff95b904fbbdac2238264f77293eb',
 '1.5.0':'6a340f8cd486b1f810f6c02c68a92c811189150f'
};
function wrap(command,format,language='bash'){if(format==='rst')return '.. code-block:: '+language+'\n\n'+command.split('\n').map(l=>'   '+l).join('\n')+'\n';if(format==='asciidoc')return '[source,'+language+']\n----\n'+command+'\n----\n';return '```'+language+'\n'+command+'\n```\n';}
function renderFinding(f){return `Line ${f.flag_line||f.line}${f.column?':'+f.column:''} · ${f.command} · ${f.flag||f.option}${f.kind?': '+f.kind.replaceAll('-',' '):''}${f.suggestion?' (possible fix: '+f.suggestion+')':''}${f.guidance?' · '+f.guidance+' Reference: '+f.reference:''}${f.preview_replacement?' · Preview replacement: '+f.preview_replacement:''}`;}

export function renderCatalogFindings(result,presets){
 const rows=result.coverage_diagnostics?.catalogs;
 if(!Array.isArray(rows)||rows.length<=1)return result.findings.map(renderFinding).join('\n');
 const owners=new Map(),groups=new Map(rows.map(row=>[row.preset,[]]));
 for(const row of rows){
  const catalog=presets.find(p=>p.name===row.preset);
  for(const command of catalog?.commands||[])owners.set(command,row.preset);
 }
 const unattributed=[];
 for(const finding of result.findings){
  const group=groups.get(owners.get(finding.command));
  (group??unattributed).push(renderFinding(finding));
 }
 const output=rows.filter(row=>row.findings).map(row=>{
  const lines=groups.get(row.preset);
  return (row.preset??'Custom catalog')+' — '+row.findings+' finding(s)'+
   (lines.length<row.findings?' ('+lines.length+' shown)':'')+'\n'+lines.join('\n');
 });
 if(unattributed.length)output.push('Other findings\n'+unattributed.join('\n'));
 return output.join('\n\n');
}

const REASON_LABELS={
 'scanned-to-parser-end':'Reached the option parser end (not runtime validation)',
 'uncatalogued-executable':'Executable not covered by the selected catalog',
 'unmatched-command-prefix':'Known executable, but no matching command prefix',
 'opaque-executable':'Executable depends on an opaque variable',
 'unresolved-expansion':'Unresolved shell expansion',
 'unsupported-glob-or-tilde-marker':'Unsupported glob or tilde syntax',
 'unsupported-shell-operator':'Unsupported shell operator',
 'unsupported-shell-control-flow':'Unsupported shell control flow',
 'unsupported-wrapper-or-control-flow':'Unsupported wrapper or control flow',
 'noncommand-assignment':'Assignment without a command',
 'not-supported-usage-template':'Not a supported bracketed usage template',
 'unknown-option':'Stopped at an unknown option',
 'unresolved-short-option':'Stopped at an unresolved short option',
 'abbreviated-option':'Stopped at an abbreviated option',
 'opaque-argument':'Stopped at an opaque argument',
 'missing-terminal-value':'Option missing its terminal value',
 'positional-payload-boundary':'Reached a positional payload boundary',
 'explicit-end-of-options':'Reached the explicit end-of-options marker',
 'unresolved-usage-option':'One or more declared options could not be resolved',
 'unsupported-fence-lines':'Lines in unsupported Markdown fences',
 'console-output-lines':'Console output lines',
 'multiline-data-lines':'Multiline data and delimiters',
 'suppressed-shell-lines':'Shell lines suppressed after unsafe syntax or a limit',
 'abandoned-continuations':'Abandoned continuations',
 'logical-limit-events':'Logical input limit events',
 'usage-excluded-records':'Records outside usage mode'
};
export function formatCoverageDiagnostics(result){
 const c=result.coverage,d=result.coverage_diagnostics;
 if(!c||!d)return null;
 const percentage=c.coverage_percent===null?'undefined':Number(c.coverage_percent).toLocaleString('en-US',{maximumFractionDigits:2})+'%';
 const summary=c.checked+' of '+c.read+' emitted shell records matched ('+percentage+'). '+c.uncatalogued+' uncatalogued · '+c.ignored+' ignored.';
 const sections=[
  ['Why records were not checked',d.record_reasons],
  ['Matched record outcomes',d.check_outcomes],
  ['Separate extraction events (not additional commands)',d.scope_events]
 ];
 let detail=sections.map(([heading,values])=>heading+'\n'+(Object.entries(values||{}).map(([key,count])=>{
  const label=Object.hasOwn(REASON_LABELS,key)?REASON_LABELS[key]:key.replaceAll('-',' ');
  const lines=d.sample_lines?.[key];
  return '• '+label+': '+count+(lines?.length?' (sample '+(lines.length===1?'line ':'lines ')+lines.join(', ')+')':'');
 }).join('\n')||'None recorded')).join('\n\n');
 if(Array.isArray(d.catalogs)&&d.catalogs.length){
  detail+='\n\nResults by selected catalog\n'+d.catalogs.map(row=>{
   const title=row.preset??'Custom catalog';
   const outcomes=Object.entries(row.check_outcomes||{}).map(([key,count])=>
    '  '+(REASON_LABELS[key]||key.replaceAll('-',' '))+': '+count).join('\n');
   return '• '+title+': '+row.checked+' matched · '+row.findings+' finding(s) in '+row.records_with_findings+' record(s) · '+row.matched_prefixes+'/'+row.command_prefixes+' distinct prefixes observed'+
    (row.checked?(outcomes?'\n'+outcomes:''):' — no matched examples; not validated');
  }).join('\n');
  detail+='\nUnmatched and ignored records are not assigned to a catalog. Reaching the parser end is not runtime validation.';
 }
 const stops=c.checked-(d.check_outcomes?.['scanned-to-parser-end']||0);
 return {summary,detail,notice:(c.uncatalogued+c.ignored||stops||Object.keys(d.scope_events||{}).length)?' Coverage limits are shown below.': ''};
}

async function loadBrowserEngine(){
 const config=validateConfig(await(await fetch('./playground-config.json',{cache:'no-store'})).json());
 const response=await fetch(config.wheel);if(!response.ok)throw Error('Package unavailable');const bytes=await response.arrayBuffer();
 if(bytes.byteLength>5*1024*1024)throw Error('Package exceeds size limit');
 const {loadPyodide}=await import(PYODIDE_BASE+'pyodide.mjs');const engine=await loadPyodide({indexURL:PYODIDE_BASE});
 return {engine,metadata:await initializeEngine(engine,config,bytes)};
}
// Only generate commands for the published, reviewed release. A development
// playground can still run local checks, but must not advertise unreleased CLI behavior.
export function starterSnippets(preset,version,shellMode='structured',documentPath=null){
 const names=Array.isArray(preset)?preset:[preset];
 if(!Object.hasOwn(REVIEWED_RELEASES,version)||!names.length||names.length>32||
    names.some(name=>typeof name!=='string'||!Object.hasOwn(SAMPLES,name)||UNRELEASED_PRESETS.has(name)||(version!=='1.5.0'&&NEW_150_PRESETS.has(name)))||
    new Set(names.map(presetFamily)).size!==names.length||
    (names.length>1&&version==='1.3.0')||!['structured','usage'].includes(shellMode)||(shellMode==='usage'&&version==='1.3.0'))return null;
 const path=documentPath??'README.md';
 if(!readmePathFormat(path))return null;
 const cli=['python -m pip install --only-binary=:all: docflags=='+version,'python -m docflags '+names.map(name=>'--preset '+name).join(' ')+' --shell-mode '+shellMode+' --require-match -- '+path].join('\n');
 const triggers=documentPath===null?['on: [pull_request, push]']:['on:','  pull_request:','    paths:',"      - '"+path+"'","      - '.github/workflows/docflags.yml'",'  push:','    paths:',"      - '"+path+"'","      - '.github/workflows/docflags.yml'",'  workflow_dispatch:'];

 const workflow=[
  'name: Check CLI examples',
  ...triggers,
  'permissions:',
  '  contents: read',
  'jobs:',
  '  docflags:',
  '    runs-on: ubuntu-latest',
  '    steps:',
  '      - uses: actions/checkout@08eba0b27e820071cde6df949e0beb9ba4906955 # v4.3.0',
  '        with:',
  '          persist-credentials: false',
  '      - uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0',
  "        with:",
  "          python-version: '3.12'",
  '      - uses: KronossAi/docflags@'+REVIEWED_RELEASES[version]+' # v'+version,
  '        with:',
  ...(names.length===1?['          preset: '+names[0]]:['          preset: |',...names.map(name=>'            '+name)]),
  '          files: '+path,
  '          shell-mode: '+shellMode,
  "          require-match: 'true'"
 ].join('\n');
 return {cli,workflow};
}
export async function wirePlayground(document,{loadEngine=loadBrowserEngine,check=runCheck,clipboard=globalThis.navigator?.clipboard,search=globalThis.location?.search||'',loadReadme=fetchPublicReadme,suggest=runPresetSuggestions,download=file=>downloadPlaygroundReport(document,file)}={}){
 const el=id=>document.getElementById(id);const controls=['mode','format','source','target','strict','prompts','variables','bad','good','document','run','repo-url','repo-load'].map(el);
 const result=el('result');let engine,metadata,patch='',starter=null,repoSource=null,repoRequest=null,lastMatch=null,exportReport=null,editorOrigin='pasted-document';
 const extras=new Set();
 const selectedNames=()=>[el('source').value,...(metadata?.multiPresets&&multiMode(el('mode').value)?extras:[])];
 const selectionError=()=>presetConflict(selectedNames(),metadata.presets);
 const clearPatch=()=>{patch='';el('copy-patch').hidden=true;el('copy-patch').disabled=true;};
 const clearDiagnostics=()=>{el('diagnostics-panel').hidden=true;el('diagnostics-summary').textContent='';el('diagnostics-detail').textContent='';};
 const clearExport=()=>{exportReport=null;el('export-json').disabled=true;el('export-markdown').disabled=true;el('export-status').textContent='Run a check to export its current results.';};
 const refreshExport=(params,r)=>{
  try{
   const origin=repoSource?{kind:'github-readme',url:repoSource.url,path:repoSource.path,sha:repoSource.sha,edited:params.document!==repoSource.editorText}:{kind:editorOrigin};
   exportReport=createPlaygroundReport(metadata,params,r,origin);
   el('export-json').disabled=false;el('export-markdown').disabled=false;
   const s=exportReport.summary;
   el('export-status').textContent=s.exported_findings+' of '+s.finding_count+' findings included'+(s.findings_truncated?' (export limit reached; use local CLI).':'.');
  }catch{clearExport();el('export-status').textContent='Report export is unavailable for this result.';}
 };
 const saveExport=format=>{
  if(!exportReport)return;
  try{const file=serializePlaygroundReport(exportReport,format);download(file);el('export-status').textContent='Download requested: '+file.filename+'.'+(exportReport.summary.findings_truncated?' Findings are truncated.':'');}
  catch{el('export-status').textContent='Could not start the local download.';}
 };
 const stale=()=>{lastMatch=null;clearPatch();clearDiagnostics();clearExport();for(const id of ['matched','findings','scope'])el(id).textContent='—';result.textContent='Ready. Run the check for the current input.';el('quick-status').textContent='Not checked yet. Select Check documentation for this input.';if(repoSource&&metadata)refreshStarter();};
 const copy=async(button,value,label)=>{try{await clipboard.writeText(value);button.textContent='Copied';}catch{button.textContent='Select the text to copy';}if(!value)button.textContent=label;};
 const refreshStarter=()=>{
  const mode=el('mode').value,usage=mode==='usage';
  const formatMatches=repoSource?el('format').value===repoSource.format:el('format').value==='markdown';
  const simple=['lint','usage'].includes(mode)&&formatMatches&&!['strict','prompts',...(usage?[]:['variables'])].some(id=>el(id).checked)&&(!repoSource||lastMatch>0);
  starter=simple&&!selectionError()?starterSnippets(selectedNames(),metadata.version,usage?'usage':'structured',repoSource?.path??null):null;
  el('starter-panel').hidden=!starter;
  el('starter-cli').textContent=starter?.cli||'';
  el('starter-workflow').textContent=starter?.workflow||'';
  el('copy-cli').disabled=!starter;el('copy-workflow').disabled=!starter;
  el('copy-cli').textContent='Copy CLI commands';el('copy-workflow').textContent='Copy workflow';
  el('starter-notice').textContent=starter?repoSource?'Starter targets '+repoSource.path+' using the selected versioned catalog(s); no document commands are included.': 'Starter uses the selected catalog(s) and the reviewed release. Change README.md if needed. No commands from your document are included.':repoSource?'Run a matching option or usage check with the imported file format and advanced options off to generate a targeted starter. Zero matches is not validation.':'Choose Markdown and an option or usage check with advanced options off to generate a starter for the reviewed release. For other modes, see the setup walkthrough.';
 };
 const refreshMulti=()=>{
  if(!metadata.multiPresets)return;
  const available=multiMode(el('mode').value),select=el('extra-preset'),button=el('extra-toggle'),clear=el('extra-clear');
  el('multi-panel').hidden=false;
  const previous=select.value;
  select.replaceChildren();
  const placeholder=document.createElement('option');placeholder.value='';placeholder.textContent='Choose another catalog';select.append(placeholder);
  for(const p of metadata.presets){
   if(p.name===el('source').value&&!extras.has(p.name))continue;
   const o=document.createElement('option');o.value=p.name;
   o.textContent=(extras.has(p.name)?'Remove: ':'Add: ')+p.name;
   o.disabled=!extras.has(p.name)&&!!presetConflict([...selectedNames(),p.name],metadata.presets);
   select.append(o);
  }
  select.value=Array.from(select.options).some(o=>o.value===previous&&!o.disabled)?previous:'';
  select.disabled=!available;button.disabled=!available||!select.value;
  button.textContent=extras.has(select.value)?'Remove catalog':'Add catalog';
  clear.disabled=!extras.size;
  const conflict=selectionError();
  el('multi-status').textContent=!available?'Additional catalogs paused in this single-version mode.':conflict||selectedNames().length+' selected: '+selectedNames().join(', ');
  for(const id of ['run','repo-load','bad','good'])el(id).disabled=!!conflict||(id==='repo-load'&&!!repoRequest);
 };
 const active=()=>{
  const mode=el('mode').value,migration=mode==='migration',review=mode==='review',usage=mode==='usage';el('target-panel').hidden=!migration;el('strict').disabled=!['lint','usage'].includes(mode);el('variables').disabled=usage;el('match-label').textContent=review?'Reviewed examples':'Matched examples';el('scope-label').textContent=review?'Reviewable prefixes':'Command prefixes';el('bad').textContent=review?'Try the deprecated example':'Try the broken example';
  const s=metadata.presets.find(p=>p.name===el('source').value);const set=new Set(s?.commands||[]);
  for(const option of el('target').options){const target=metadata.presets.find(p=>p.name===option.value);option.disabled=!!migration&&!target?.commands.some(command=>set.has(command));}
  if(migration&&(el('target').selectedOptions[0]?.disabled||el('target').value===el('source').value)){const options=Array.from(el('target').options).filter(o=>!o.disabled);const available=options.find(o=>o.value!==el('source').value)||options[0];if(available)el('target').value=available.value;}
  refreshMulti();
  const names=selectedNames(),scope=metadata.presets.filter(p=>names.includes(p.name));
  el('repo-version').textContent='Selected catalog(s): '+names.join(', ')+' — confirm the documented CLI versions; DocFlags does not infer them.';
  el('coverage').textContent=s?(review?s.name+': '+s.review_commands.length+' command prefixes with attested deprecation rules'+(s.review_commands.length?'. '+s.review_commands.join(', ')+'.':'. No deprecation review coverage.'):scope.length>1?scope.length+' catalogs: '+scope.reduce((n,p)=>n+p.commands.length,0)+' command prefixes across the selected catalogs.':s.name+': '+s.commands.length+' exact command prefixes. Example: '+s.commands.slice(0,4).join(', ')+'.'):'';
  refreshStarter();
 };
 const run=()=>{stale();try{
  const conflict=selectionError();if(conflict){result.textContent=conflict;el('quick-status').textContent='Resolve the catalog conflict before checking.';return null;}
  const p={mode:el('mode').value,format:el('format').value,source:el('source').value,target:el('target').value,document:el('document').value,strict:el('strict').checked,prompts:el('prompts').checked,variables:el('variables').checked};
  if(metadata.multiPresets&&multiMode(p.mode))p.presets=selectedNames();
  const r=check(engine,p);lastMatch=r.matched;el('matched').textContent=r.matched;el('findings').textContent=r.finding_count;el('scope').textContent=r.scope;
  result.textContent=!r.matched?(p.mode==='review'?'No examples with attested deprecation rules were reviewed ('+r.matched_examples+' catalog matches). This is not a clean review.':'No examples matched the selected scope. This does not establish validity.'):r.finding_count?r.finding_count+' finding(s)'+(r.findings.length<r.finding_count?' (first 100 shown)':'')+'\n\n'+renderCatalogFindings(r,metadata.presets):'No findings in the matched scope.';
  el('quick-status').textContent=!r.matched?'No matched examples: this is not a clean check.':r.finding_count?r.matched+' matched · '+r.finding_count+' finding(s). See the results for details.':r.matched+' matched · 0 findings in the selected scope.';
  const diagnostics=formatCoverageDiagnostics(r);
  if(diagnostics){
   el('diagnostics-panel').hidden=false;
   el('diagnostics-summary').textContent=diagnostics.summary;
   el('diagnostics-detail').textContent=diagnostics.detail;
   el('quick-status').textContent+=diagnostics.notice;
  }
  if(p.mode==='review'&&r.patch){result.textContent+='\n\nStatic patch preview ('+r.preview_edits+' edits; no files changed)'+(r.patch_truncated?' — truncated, use the local CLI':'')+':\n'+r.patch;if(!r.patch_truncated){patch=r.patch;el('copy-patch').hidden=false;el('copy-patch').disabled=false;el('copy-patch').textContent='Copy patch preview';}}
  refreshStarter();refreshExport(p,r);return r;
 }catch{result.textContent='The check could not complete. Confirm the selected versions share command coverage and the input is supported.';el('quick-status').textContent='The check could not complete. See the results.';return null;}};
 const updateRepoSource=()=>{
  const link=el('repo-source');
  link.hidden=!repoSource;
  link.href=repoSource?repoSource.url:'https://github.com/';
  link.textContent=repoSource?repoSource.owner+'/'+repoSource.repo+' · '+repoSource.path+' · blob '+repoSource.sha.slice(0,12)+(el('document').value!==repoSource.editorText?' (edited copy)':' (verified contents)'):'';
 };
 const cancelRepoRequest=()=>{
  if(!repoRequest)return;
  repoRequest.controller.abort();repoRequest=null;el('repo-load').disabled=false;
  el('repo-status').textContent='README request cancelled; the editor is unchanged.';
 };
 const importRepo=async()=>{
  if(selectionError())return;
  cancelRepoRequest();
  const request={controller:new AbortController()};repoRequest=request;clearExport();
  el('repo-load').disabled=true;el('repo-status').textContent='Loading the public README from GitHub…';
  try{
   const source=await loadReadme(el('repo-url').value,{signal:request.controller.signal});
   if(repoRequest!==request)return;
   editorOrigin='github-readme';repoSource={...source,editorText:source.text.replace(/\r\n?/g,'\n')};el('document').value=repoSource.editorText;el('format').value=source.format;
   el('sample-explanation').textContent='';
   lastMatch=null;updateRepoSource();active();const checked=run();
   el('repo-status').textContent='Loaded '+source.path+' ('+source.text.length.toLocaleString('en-US')+' characters). '+(checked?'Checked only the selected catalogs and mode. Confirm the documented CLI versions.':'The README was loaded, but the check did not complete. See the results.');
  }catch(err){
   if(repoRequest!==request)return;
   el('repo-status').textContent=(err instanceof Error?err.message:'Could not import the README.')+' The current editor is unchanged.';
  }finally{if(repoRequest===request){repoRequest=null;el('repo-load').disabled=false;}}
 };
 const sample=good=>{
  if(selectionError())return;
  cancelRepoRequest();repoSource=null;editorOrigin='sample';lastMatch=null;updateRepoSource();el('repo-status').textContent='';
  const mode=el('mode').value,source=el('source').value,target=el('target').value;let examples=mode==='usage'?USAGE_SAMPLES[source]:SAMPLES[source];
  if(mode==='review'&&source==='gh-2.108.0')examples=['gh repo list --private','gh repo list --visibility=private'];
  if(mode==='review'&&source==='compose-2.39.4')examples=['docker compose up --y','docker compose up --yes'];
  if(mode==='review'&&source==='docker-27.5.1')examples=['docker update --kernel-memory 32m sample','docker update --memory 128m sample'];
  if(mode==='migration'&&source==='kubectl-1.17.17'&&target==='kubectl-1.35')examples=['kubectl run sample --image=nginx --generator=run-pod/v1','kubectl run sample --image=nginx'];
  if(mode==='migration'&&source==='pip-26.3'&&target==='pip-25.3')examples=['python -m pip install --only-deps package','python -m pip install --no-deps package'];
  const names=selectedNames();
  const sampleCommands=names.map((name,index)=>{
   const pair=index===0?examples:(mode==='usage'?USAGE_SAMPLES:SAMPLES)[name];
   // A Windows invocation is deliberately not a usage-template contract.
   const command=pair?.[good?1:0]||((metadata.presets.find(p=>p.name===name)?.commands[0]||'')+(good?'':' --example-invalid-option'));
   return wrap(command,el('format').value,WINDOWS_INVOCATION_PRESETS.has(name)?'powershell':'bash');
  });
  el('document').value=sampleCommands.join('\n');
  el('sample-explanation').textContent=mode==='usage'?'This bracketed example declares CLI syntax; it is not an executable invocation. The corrected example shows supported option names for the selected version.':mode==='lint'&&source==='helm-3.17.3'?'Helm 3 expects a release name before the chart. The old --name flag is not accepted. The correction moves the same name into the first positional argument.':'This is a built-in illustration for '+source+'. No command runs.';
  if(sampleCommands.length>1)el('sample-explanation').textContent='One built-in example per selected catalog. No commands run.';
  if(mode==='usage'&&names.some(name=>WINDOWS_INVOCATION_PRESETS.has(name)))el('sample-explanation').textContent+=' Windows catalogs validate explicit invocations only; usage templates are not checked.';
  if(mode==='lint'&&names.includes('choco-windows-2.8.0'))el('sample-explanation').textContent+=' Chocolatey only attests help and a literal package name; unsupported arguments remain unresolved, not proven invalid.';
  active();run();
 };
 try{
  ({engine,metadata}=await loadEngine());
  for(const id of ['source','target']){const select=el(id);select.replaceChildren();for(const p of metadata.presets){const option=document.createElement('option');option.value=p.name;option.textContent=p.name+' ('+p.commands.length+')';select.append(option);}}
  const requested=new URLSearchParams(search).get('preset');
  el('source').value=metadata.presets.some(p=>p.name===requested)?requested:metadata.presets.some(p=>p.name==='helm-3.17.3')?'helm-3.17.3':metadata.presets[0].name;
  el('target').value=metadata.presets.some(p=>p.name==='kubectl-1.35')?'kubectl-1.35':metadata.presets[0].name;
  controls.forEach(c=>c.disabled=false);el('engine-version').textContent='Engine v'+metadata.version+' · '+metadata.presets.length+' presets';
 }catch{result.textContent='The verified engine could not load. Use the local CLI or try again with network access.';el('engine-version').textContent='Engine unavailable';el('quick-status').textContent='The browser engine is unavailable. Use the local CLI walkthrough below.';return;}
 const changed=()=>{cancelRepoRequest();active();el('sample-explanation').textContent='';stale();};
 if(metadata.multiPresets){
  const select=el('extra-preset');
  select.onchange=()=>{el('extra-toggle').disabled=!select.value||!multiMode(el('mode').value)||select.selectedOptions[0]?.disabled;el('extra-toggle').textContent=extras.has(select.value)?'Remove catalog':'Add catalog';};
  el('extra-toggle').onclick=()=>{
   if(!multiMode(el('mode').value)||!select.value||select.selectedOptions[0]?.disabled)return;
   if(extras.has(select.value))extras.delete(select.value);
   else if(!presetConflict([...selectedNames(),select.value],metadata.presets))extras.add(select.value);
   select.value='';changed();
  };
  el('extra-clear').onclick=()=>{extras.clear();changed();};
 }
 // Metadata is held only in this page's memory. It never uses the README
 // network import, local storage or an execution path.
 if(metadata.presetSuggestions){
  const files=new Map();let current=SUGGESTION_FILES[0],choices=[];
  const file=el('metadata-file'),input=el('metadata-text'),pick=el('metadata-preset');
  const status=el('metadata-status'),details=el('metadata-result'),apply=el('metadata-apply');
  const resetReport=()=>{
   choices=[];pick.replaceChildren();pick.value='';pick.disabled=true;apply.disabled=true;
   details.textContent='';details.hidden=true;
   status.textContent=files.size+' metadata file(s) ready. Analyze to see suggestions.';
  };
  const saveDraft=()=>{
   if(input.value.trim())files.set(current,input.value);else files.delete(current);
  };
  file.replaceChildren();
  for(const name of SUGGESTION_FILES){const o=document.createElement('option');o.value=name;o.textContent=name;file.append(o);}
  file.value=current;input.value='';
  el('metadata-panel').hidden=false;
  for(const id of ['metadata-file','metadata-text','metadata-analyze','metadata-clear'])el(id).disabled=false;
  resetReport();
  input.oninput=()=>{saveDraft();resetReport();};
  file.onchange=()=>{
   saveDraft();
   current=SUGGESTION_FILES.includes(file.value)?file.value:SUGGESTION_FILES[0];file.value=current;
   input.value=files.get(current)||'';resetReport();
  };
  el('metadata-clear').onclick=()=>{files.clear();input.value='';resetReport();};
  el('metadata-analyze').onclick=()=>{
   saveDraft();resetReport();
   if(!files.size){status.textContent='Paste at least one version declaration file first.';return;}
   try{
    const report=suggest(engine,Object.fromEntries(files));
    const formatted=formatPresetSuggestions(report,metadata.presets);
    choices=formatted.choices;details.hidden=false;details.textContent=formatted.text;
    const placeholder=document.createElement('option');placeholder.value='';placeholder.textContent='Choose an exact suggestion';pick.append(placeholder);
    for(const name of choices){const option=document.createElement('option');option.value=name;option.textContent=name;pick.append(option);}
    pick.value='';pick.disabled=!choices.length;
    status.textContent=choices.length?choices.length+' exact suggestion(s). Choose one after confirming the documented version.':'No exact suggestion. Review the evidence and choose a version manually.';
   }catch{status.textContent='Could not analyze metadata. Check the supported filenames and 256 KiB combined limit.';}
  };
  pick.onchange=()=>{apply.disabled=!choices.includes(pick.value);};
  el('metadata-apply').onclick=()=>{
   if(!choices.includes(pick.value)||!metadata.presets.some(p=>p.name===pick.value))return;
   if(metadata.multiPresets&&multiMode(el('mode').value)&&presetConflict([pick.value,...extras],metadata.presets)){
    status.textContent='This primary catalog conflicts with an additional catalog. Remove the conflicting catalog first.';return;
   }
   cancelRepoRequest();el('source').value=pick.value;changed();
   status.textContent='Selected '+pick.value+'. Documentation unchanged; run Check documentation when ready.';
  };
 }

 el('mode').onchange=()=>{if(el('mode').value==='review'&&!metadata.presets.find(p=>p.name===el('source').value)?.review_commands.length){const p=metadata.presets.find(p=>p.review_commands.length);if(p)el('source').value=p.name;}changed();};
 for(const id of ['source','target','format','strict','prompts','variables'])el(id).onchange=changed;
 el('document').oninput=()=>{cancelRepoRequest();if(!repoSource)editorOrigin='pasted-document';updateRepoSource();el('sample-explanation').textContent='';stale();};
 el('repo-url').oninput=cancelRepoRequest;
 el('repo-load').onclick=importRepo;
 el('bad').onclick=()=>sample(false);el('good').onclick=()=>sample(true);
 el('copy-patch').onclick=()=>{if(patch)return copy(el('copy-patch'),patch,'Copy patch preview');};
 el('copy-cli').onclick=()=>{if(starter)return copy(el('copy-cli'),starter.cli,'Copy CLI commands');};
 el('copy-workflow').onclick=()=>{if(starter)return copy(el('copy-workflow'),starter.workflow,'Copy workflow');};
 el('export-json').onclick=()=>saveExport('json');el('export-markdown').onclick=()=>saveExport('md');
 el('run').onclick=run;
 // The initial result is based on the real verified engine, not a hardcoded animation.
 sample(false);
}
if(typeof document!=='undefined')wirePlayground(document);
