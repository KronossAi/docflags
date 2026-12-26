import {readFile} from 'node:fs/promises';import assert from 'node:assert/strict';import path from 'node:path';import {pathToFileURL} from 'node:url';
import {initializeEngine,runCheck,runPresetSuggestions,validateConfig,wirePlayground} from '../../docs/playground.mjs';
import {fixture} from './dom-fixture.mjs';
import {createPlaygroundReport,serializePlaygroundReport,MAX_EXPORT_FINDINGS} from '../../docs/playground-report.mjs';
const [preview,pyodideModule]=process.argv.slice(2);if(!preview||!pyodideModule)throw Error('Usage: smoke.mjs PREVIEW_DIR PYODIDE_MODULE_DIR');
const {loadPyodide}=await import(pathToFileURL(path.resolve(pyodideModule,'pyodide.mjs')));
const config=JSON.parse(await readFile(path.resolve(preview,'playground-config.json'),'utf8'));const bytes=await readFile(path.resolve(preview,config.wheel.slice(2)));const py=await loadPyodide();
const metadata=await initializeEngine(py,config,new Uint8Array(bytes));assert.equal(metadata.version,config.version);assert(metadata.presets.length>=10);console.log('engine',metadata.version,'presets',metadata.presets.length);
// Exercise the exact first-visit wiring with a real, checksum-verified WASM engine.
const doc=fixture(),el=id=>doc.getElementById(id);let copied;
await wirePlayground(doc,{loadEngine:async()=>({engine:py,metadata}),clipboard:{writeText:async text=>{copied=text;}}});
assert.equal(el('source').value,'helm-3.17.3');assert.equal(el('matched').textContent,1);assert.equal(el('findings').textContent,1);assert.match(el('result').textContent,/--name/);
el('good').onclick();assert.equal(el('matched').textContent,1);assert.equal(el('findings').textContent,0);
if(['1.3.0','1.4.0','1.5.0'].includes(metadata.version)) {await el('copy-workflow').onclick();assert.match(copied,/preset: helm-3.17.3/);assert.match(copied,/persist-credentials: false/);}
el('document').value='my own docs';el('document').oninput();assert.equal(el('matched').textContent,'—');
el('run').onclick();assert.match(el('quick-status').textContent,/not a clean check/);
console.log('first-visit WASM workflow: broken -> corrected -> unmatched passed');
if(['1.4.0','1.5.0','1.6.0'].includes(metadata.version)){
 const opts={mode:'usage',format:'markdown',source:'gh-2.108.0',document:'~~~bash\n'+('gh pr list [--zz] [--yy]\n'.repeat(1100))+'~~~'};
 const checked=runCheck(py,opts);
 assert.equal(checked.finding_count,2200);assert.equal(checked.findings.length,100);
 assert.equal(checked.export_findings.length,MAX_EXPORT_FINDINGS);
 const report=createPlaygroundReport(metadata,opts,checked,{kind:'pasted-document'});
 assert.equal(report.summary.findings_truncated,true);assert.equal(report.summary.finding_count,2200);
 assert.equal(report.findings.length,MAX_EXPORT_FINDINGS);assert.equal(report.engine.wheel_sha256,config.sha256);
 assert(!serializePlaygroundReport(report,'json').text.includes(opts.document));
 console.log('real WASM export: 2200 total, 100 preview, 2000 exported, explicit truncation');
}

if(metadata.multiPresets){
 const names=['helm-3.17.3','gh-2.108.0','docker-27.5.1','compose-2.39.4'];
 const base={mode:'lint',format:'markdown',source:names[0],presets:names};
 const mixed=runCheck(py,{...base,document:'~~~bash\nhelm install --name sample ./chart\ngh pr list --reviewers\ndocker ps --filter status=running\ndocker --context demo compose up -d\n~~~'});
 assert.equal(mixed.matched,4);assert.equal(mixed.finding_count,2);
 assert.deepEqual(mixed.findings.map(f=>f.flag),['--name','--reviewers']);
 const fixed=runCheck(py,{...base,document:'~~~bash\nhelm install sample ./chart\ngh pr list --state open\ndocker ps --filter status=running\ndocker --context demo compose up -d\n~~~'});
 assert.equal(fixed.matched,4);assert.equal(fixed.finding_count,0);
 assert.equal(mixed.scope,metadata.presets.filter(p=>names.includes(p.name)).reduce((n,p)=>n+p.commands.length,0));
 if(['1.5.0','1.6.0'].includes(metadata.version)){
  const byName=Object.fromEntries(mixed.coverage_diagnostics.catalogs.map(row=>[row.preset,row]));
  assert.equal(byName['helm-3.17.3'].findings,1);
  assert.equal(byName['gh-2.108.0'].findings,1);
  assert.equal(byName['compose-2.39.4'].checked,1);
  assert.equal(byName['docker-27.5.1'].checked,1);
  const sparse=runCheck(py,{...base,document:'~~~bash\ngh pr list --reviewers\nhelm install $UNKNOWN\n~~~'});
  assert.equal(sparse.coverage_diagnostics.catalogs.find(row=>row.preset==='helm-3.17.3').checked,0);
  assert.equal(sparse.coverage.ignored,1);
 }

 const usage=runCheck(py,{...base,mode:'usage',document:'~~~bash\nhelm install [--name release]\ngh pr list [--reviewers USER]\n~~~'});
 assert.equal(usage.matched,2);assert.equal(usage.finding_count,2);
 el('extra-preset').value='gh-2.108.0';el('extra-preset').onchange();el('extra-toggle').onclick();
 assert.equal(el('matched').textContent,'—');el('bad').onclick();assert.equal(el('matched').textContent,2);assert.equal(el('findings').textContent,2);
 el('good').onclick();assert.equal(el('findings').textContent,0);
 el('extra-clear').onclick();
 // Exercise one exact version for every compatible family in a single audit.
 const families=new Set(['helm']);
 for(const preset of metadata.presets){
  const family=preset.name.slice(0,preset.name.lastIndexOf('-'));
  if(families.has(family))continue;
  el('extra-preset').value=preset.name;
  const option=el('extra-preset').selectedOptions[0];
  if(!option||option.disabled)continue;
  el('extra-preset').onchange();el('extra-toggle').onclick();families.add(family);
 }
 assert.equal(families.size,new Set(metadata.presets.map(p=>p.name.slice(0,p.name.lastIndexOf('-')))).size);
 const partialChocolatey=families.has('choco-windows')?1:0;
 el('bad').onclick();assert.equal(el('matched').textContent,families.size-partialChocolatey);assert.equal(el('findings').textContent,families.size-partialChocolatey);
 el('good').onclick();assert.equal(el('matched').textContent,families.size);assert.equal(el('findings').textContent,0);
 console.log('single merged audit of '+families.size+' different CLI families passed');
 el('extra-clear').onclick();
 console.log('real multi-catalog WASM checks, cross-catalog Docker routing, usage and UI passed');
}else assert.equal(el('multi-panel').hidden,true);

if(metadata.presetSuggestions){
 assert.equal(el('metadata-panel').hidden,false);
 el('metadata-text').value='{"packageManager":"pnpm@12.30.1","scripts":{"install":"DO_NOT_EXECUTE"}}';el('metadata-text').oninput();
 el('metadata-file').value='.tool-versions';el('metadata-file').onchange();
 el('metadata-text').value='aws-cli 2.44.8\n';el('metadata-text').oninput();
 el('metadata-file').value='go.mod';el('metadata-file').onchange();
 el('metadata-text').value='go 1.27\n';el('metadata-text').oninput();el('metadata-analyze').onclick();
 assert.match(el('metadata-result').textContent,/pnpm-12.30.1/);assert.match(el('metadata-result').textContent,/awscli-2.44.8/);assert.match(el('metadata-result').textContent,/compatibility constraint/);
 assert(!el('metadata-result').textContent.includes('DO_NOT_EXECUTE'));
 assert.equal(el('source').value,'helm-3.17.3');assert.equal(el('metadata-apply').disabled,true);
 el('document').value='~~~bash\npnpm add demo --save-type\n~~~';el('document').oninput();
 el('metadata-preset').value='pnpm-12.30.1';el('metadata-preset').onchange();el('metadata-apply').onclick();
 assert.equal(el('matched').textContent,'—');assert.match(el('document').value,/--save-type/);
 const suggested=el('run').onclick();assert.equal(suggested.finding_count,1);assert.equal(suggested.findings[0].flag,'--save-type');
 el('metadata-file').value='.tool-versions';el('metadata-file').onchange();
 el('metadata-text').value='pnpm 11.25.0';el('metadata-text').oninput();el('metadata-analyze').onclick();
 assert.match(el('metadata-result').textContent,/Conflicting declarations/);assert.equal(el('metadata-preset').disabled,true);
 el('metadata-clear').onclick();assert.equal(el('metadata-result').hidden,true);
 assert.equal(py.globals.has('_df_suggestion_input'),false);
 const direct=runPresetSuggestions(py,{'.tool-versions':'kubectl 1.35\n'});
 assert.equal(direct.suggested_presets.length,0);
 console.log('real WASM metadata suggestions, conflicting versions, explicit selection and subsequent lint passed');
}else assert.equal(el('metadata-panel').hidden,true);


if(['1.4.0','1.5.0','1.6.0'].includes(metadata.version)){
 el('mode').value='usage';el('mode').onchange();
 // Each preset's real usage sample must match and identify one obsolete flag,
 // and its corrected sample must retain coverage with zero findings.
 for(const preset of metadata.presets){
  el('source').value=preset.name;el('source').onchange();el('bad').onclick();
  const supported=preset.name.includes('-windows-')?0:1;
  assert.equal(el('matched').textContent,supported,preset.name+' bad usage match');assert.equal(el('findings').textContent,supported,preset.name+' bad usage finding');
  el('good').onclick();assert.equal(el('matched').textContent,supported,preset.name+' corrected usage match');assert.equal(el('findings').textContent,0,preset.name+' corrected usage finding');
 }
 el('source').value='helm-3.17.3';el('source').onchange();el('good').onclick();
 if(metadata.version!=='1.6.0'){await el('copy-workflow').onclick();assert.match(copied,/shell-mode: usage/);assert.match(copied,metadata.version==='1.4.0'?/3a9836c8a25ff95b904fbbdac2238264f77293eb/:/6a340f8cd486b1f810f6c02c68a92c811189150f/);}
 // A candidate has no immutable public release commit yet.
 else assert.equal(el('starter-panel').hidden,true);
 const mixed=runCheck(py,{mode:'usage',format:'markdown',source:'helm-3.17.3',document:'```bash\nhelm install --name sample ./chart\n```'});
 assert.equal(mixed.matched,0);
 console.log('usage sample pairs checked; '+metadata.presets.filter(p=>p.name.includes('-windows-')).length+' Windows catalogs explicitly abstain');
}

if(['1.5.0','1.6.0'].includes(metadata.version)){
 el('mode').value='lint';el('mode').onchange();
 for(const preset of metadata.presets){
  el('source').value=preset.name;el('source').onchange();el('bad').onclick();
  const proven=preset.name==='choco-windows-2.8.0'?0:1;
  assert.equal(el('matched').textContent,proven,preset.name+' bad lint match');assert.equal(el('findings').textContent,proven,preset.name+' bad lint finding');
  el('good').onclick();assert.equal(el('matched').textContent,1,preset.name+' corrected lint match');assert.equal(el('findings').textContent,0,preset.name+' corrected lint finding');
 }
 console.log('invocation sample pairs checked; unsupported Chocolatey flags remain unresolved');
 el('source').value='git-2.56.1';el('source').onchange();
 el('document').value='~~~bash\ngit status --porc\ngit status --short\ngit status $UNKNOWN\ncat value\n~~~';
 el('document').oninput();assert.equal(el('diagnostics-panel').hidden,true);
 const checked=el('run').onclick();
 assert.equal(checked.coverage.checked,2);assert.equal(checked.coverage.read,4);
 assert.equal(checked.finding_count,0);
 assert.equal(checked.coverage_diagnostics.check_outcomes['abbreviated-option'],1);
 assert.equal(checked.coverage_diagnostics.record_reasons['unresolved-expansion'],1);
 assert.equal(checked.coverage_diagnostics.sample_lines['unresolved-expansion'][0],4);
 assert.match(el('diagnostics-summary').textContent,/2 of 4.*50%/);
 assert.match(el('diagnostics-detail').textContent,/Stopped at an abbreviated option/);
 el('mode').value='migration';el('mode').onchange();assert.equal(el('diagnostics-panel').hidden,true);
}

const base={mode:'lint',format:'markdown',source:'gh-2.108.0',target:'gh-2.108.0',strict:false,prompts:false,variables:false};
let r=runCheck(py,{...base,document:'```bash\ngh pr list \\\n  --reviewers\n```'});assert.equal(r.finding_count,1);assert.equal(r.findings[0].flag_line,3);assert.equal(r.findings[0].column,3);
r=runCheck(py,{...base,document:'```bash\ngh pr list --state open\n```'});assert.equal(r.matched,1);assert.equal(r.finding_count,0);
r=runCheck(py,{...base,document:'hello'});assert.equal(r.matched,0);
r=runCheck(py,{...base,source:'helm-3.17.3',document:'```bash\nhelm install --name sample ./chart\n```'});assert.equal(r.matched,1);assert.equal(r.finding_count,1);assert.equal(r.findings[0].flag,'--name');assert.match(r.findings[0].guidance,/positional argument/);
r=runCheck(py,{...base,source:'helm-3.17.3',document:'```bash\nhelm install sample ./chart\n```'});assert.equal(r.matched,1);assert.equal(r.finding_count,0);

r=runCheck(py,{...base,mode:'migration',source:'kubectl-1.17.17',target:'kubectl-1.35',document:'```bash\nkubectl run test --image=nginx --generator=run-pod/v1\n```'});assert.equal(r.finding_count,1);assert.equal(r.findings[0].kind,'missing-in-target');
const migrationReport=createPlaygroundReport(metadata,{...base,mode:'migration',source:'kubectl-1.17.17',target:'kubectl-1.35'},r,{kind:'sample'});
assert.equal(migrationReport.mode_summary.shared_matched,1);assert.equal(migrationReport.check.target_preset,'kubectl-1.35');
assert.equal(migrationReport.findings[0].option,'--generator');

r=runCheck(py,{...base,format:'rst',document:'.. code-block:: bash\n\n   gh pr list --reviewers\n'});assert.equal(r.findings[0].flag_line,3);
r=runCheck(py,{...base,source:'uv-0.13.15',document:'```bash\nuv run ruff --fix\n```'});assert.equal(r.matched,1);assert.equal(r.finding_count,0);
r=runCheck(py,{...base,source:'pip-26.3',document:'```bash\npy -m pip download --destination-directory DIR -r requirements.txt\n```'});assert.equal(r.matched,1);assert.equal(r.finding_count,0);
r=runCheck(py,{...base,source:'terraform-1.11.4',document:'```bash\nterraform -chdir=infra plan -var-fiel settings.tfvars\n```'});assert.equal(r.matched,1);assert.equal(r.findings[0].flag,'-var-fiel');assert.equal(r.findings[0].suggestion,'-var-file');
r=runCheck(py,{...base,mode:'review',document:'```bash\ngh repo list --private\ngh pr list --state open\n```'});assert.equal(r.matched,1);assert.equal(r.matched_examples,2);assert.equal(r.scope,2);assert.equal(r.finding_count,1);assert.equal(r.preview_edits,1);assert(r.patch.includes('+gh repo list --visibility=private'));
const reviewReport=createPlaygroundReport(metadata,{...base,mode:'review'},r,{kind:'sample'});
assert.equal(reviewReport.mode_summary.preview_edits,1);assert.equal(reviewReport.mode_summary.matched_examples,2);
assert.equal(reviewReport.findings[0].preview_replacement,'--visibility=private');
assert(!Object.hasOwn(reviewReport,'patch'));

r=runCheck(py,{...base,mode:'review',source:'terraform-1.11.4',document:'```bash\nterraform plan -no-color\n```'});assert.equal(r.matched,0);assert.equal(r.matched_examples,1);assert.equal(r.scope,0);

if(metadata.presets.some(p=>p.name==='awscli-2.44.8')) {
  const awsRst='The following ``describe-instances`` example describes a sample. ::\n\n    aws ec2 describe-instances --docflags-rst-mutated\n\nOutput::\n\n    aws ec2 describe-instances --not-a-command\n';
  r=runCheck(py,{...base,source:'awscli-2.44.8',format:'rst',document:awsRst});
  assert.equal(r.matched,1);assert.equal(r.finding_count,1);
  assert.equal(r.findings[0].flag_line,3);assert.equal(r.findings[0].column,32);
}

// The development wheel must carry the new catalogs, not just the source tree.
for(const [preset,valid,invalid,flag] of [
 ['git-2.56.1','git clone --depth 1 sample','git clone --depth-typo 1 sample','--depth-typo'],
 ['awscli-1.46.3','aws s3 cp data s3://sample --dryrun','aws s3 cp data s3://sample --dry-run','--dry-run'],
 ['ansible-core-2.21.7','ansible-playbook --check play.yml','ansible-playbook --not-a-docflags-option-xyz play.yml','--not-a-docflags-option-xyz'],
 ['pnpm-11.25.0','pnpm add --save-dev demo','pnpm add --not-a-docflags-option-xyz demo','--not-a-docflags-option-xyz'],
 ['pnpm-12.30.1','pnpm install --minimum-release-age 1440','pnpm add demo --save-type','--save-type'],
 ['awscli-2.44.8','aws ec2 describe-instances --cli-input-yaml file://example.yml','aws s3 cp data s3://sample --dry-run','--dry-run'],
 ['go-1.27.5','go build -race ./...','go build -rac','-rac'],
 ['cargo-1.101.0','cargo build --release','cargo build --not-a-docflags-option-xyz','--not-a-docflags-option-xyz'],
 ['yarn-4.19.0','yarn install --immutable','yarn install --frozen-lockfile','--frozen-lockfile'],
 ['npm-12.2.3','npm install --legacy-peer-deps','npm install --legacy-peer-dep','--legacy-peer-dep'],
 ['gcloud-596.0.2','gcloud --project demo compute instances list --limit 3','gcloud compute instances list --lim 3','--lim'],
 ['azure-cli-2.94.1','az group create -g demo --location francecentral','az group list --outputt json','--outputt'],
]) {
 if(!metadata.presets.some(p=>p.name===preset))continue;
 for(const [command,count] of [[valid,0],[invalid,1]]) {
  const result=runCheck(py,{...base,source:preset,document:'```bash\n'+command+'\n```'});
  assert.equal(result.matched,1,preset);assert.equal(result.finding_count,count,preset);
  if(count)assert.equal(result.findings[0].flag,flag,preset);
 }
}

const imported=fixture(),imp=id=>imported.getElementById(id);
await wirePlayground(imported,{loadEngine:async()=>({engine:py,metadata}),loadReadme:async()=>({owner:'example',repo:'demo',url:'https://github.com/example/demo',path:'.github/README.rst',format:'rst',sha:'a'.repeat(40),text:'.. code-block:: bash\n\n   helm install --name sample ./chart\n'})});
imp('repo-url').value='https://github.com/example/demo';imp('source').value='helm-3.17.3';imp('source').onchange();await imp('repo-load').onclick();
assert.equal(imp('matched').textContent,1);assert.equal(imp('findings').textContent,1);assert.match(imp('result').textContent,/--name/);
if(['1.4.0','1.5.0'].includes(metadata.version)){assert.match(imp('starter-workflow').textContent,/files: \.github\/README.rst/);assert.match(imp('starter-workflow').textContent,/workflow_dispatch:/);}
imp('document').value='.. code-block:: bash\n\n   helm install sample ./chart\n';imp('document').oninput();imp('run').onclick();
assert.equal(imp('matched').textContent,1);assert.equal(imp('findings').textContent,0);assert.match(imp('repo-source').textContent,/edited copy/);
console.log('repository import wiring with real WASM engine passed');

assert.equal(py.globals.has('_df_text'),false);assert.equal(py.globals.has('_df_settings'),false);assert.equal(py.globals.has('_df_check'),false);
const badProxy=py.runPython(`import io,zipfile
_df_bad=io.BytesIO()
with zipfile.ZipFile(_df_bad,'w') as _df_z: _df_z.writestr('../outside.py','untrusted')
_df_bad.getvalue()`);
const bad=badProxy.toJs?badProxy.toJs():badProxy;
const badHash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bad)),x=>x.toString(16).padStart(2,'0')).join('');
await assert.rejects(initializeEngine(py,{...config,sha256:badHash},bad),/Unsafe or incomplete wheel member set/);
if(badProxy.destroy)badProxy.destroy();
// The browser and wheel builder share the same bounded limits; a valid
// member name must not let an oversized member bypass extraction checks.
const oversizedProxy=py.runPython(`import io,zipfile
_df_large=io.BytesIO()
with zipfile.ZipFile(_df_large,'w',compression=zipfile.ZIP_DEFLATED) as _df_z:
    for _df_name in ('docflags.py','docflags_presets.py','docflags_review.py'):
        _df_z.writestr(_df_name, b'x'*(2*1024*1024+1) if _df_name=='docflags.py' else b'')
    for _df_name in ('METADATA','WHEEL','entry_points.txt','top_level.txt','RECORD','licenses/LICENSE'):
        _df_z.writestr('docflags-'+docflags.__version__+'.dist-info/'+_df_name,b'')
_df_large.getvalue()`);
const oversized=oversizedProxy.toJs?oversizedProxy.toJs():oversizedProxy;
const oversizedHash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',oversized)),x=>x.toString(16).padStart(2,'0')).join('');
await assert.rejects(initializeEngine(py,{...config,sha256:oversizedHash},oversized),/Unsafe or incomplete wheel member set/);
if(oversizedProxy.destroy)oversizedProxy.destroy();

await assert.rejects(initializeEngine(py,{...config,sha256:'f'.repeat(64)},new Uint8Array(bytes)),/checksum/);assert.throws(()=>validateConfig({...config,wheel:'https://example.net/x.whl'}));console.log('all WASM smoke paths pass');

// The development engine also handles Microsoft Learn labels and initial scalar bindings.
if(['1.5.0','1.6.0'].includes(metadata.version)&&metadata.presets.some(p=>p.name==='azure-cli-2.94.1')) {
 const result=runCheck(py,{mode:'lint',format:'markdown',source:'azure-cli-2.94.1',document:'```azurecli-interactive\nRG=demo\naz group create -n $RG --location francecentral --unknown\n```'});
 assert.equal(result.matched,1);assert.equal(result.finding_count,1);assert.equal(result.findings[0].flag,'--unknown');
}
