import {readFile} from 'node:fs/promises';import assert from 'node:assert/strict';import path from 'node:path';import {pathToFileURL} from 'node:url';
import {initializeEngine,runCheck,validateConfig} from '../../docs/playground.mjs';
const [preview,pyodideModule]=process.argv.slice(2);if(!preview||!pyodideModule)throw Error('Usage: smoke.mjs PREVIEW_DIR PYODIDE_MODULE_DIR');
const {loadPyodide}=await import(pathToFileURL(path.resolve(pyodideModule,'pyodide.mjs')));
const config=JSON.parse(await readFile(path.resolve(preview,'playground-config.json'),'utf8'));const bytes=await readFile(path.resolve(preview,config.wheel.slice(2)));const py=await loadPyodide();
const metadata=await initializeEngine(py,config,new Uint8Array(bytes));assert.equal(metadata.version,config.version);assert(metadata.presets.length>=10);console.log('engine',metadata.version,'presets',metadata.presets.length);
const base={mode:'lint',format:'markdown',source:'gh-2.108.0',target:'gh-2.108.0',strict:false,prompts:false,variables:false};
let r=runCheck(py,{...base,document:'```bash\ngh pr list \\\n  --reviewers\n```'});assert.equal(r.finding_count,1);assert.equal(r.findings[0].flag_line,3);assert.equal(r.findings[0].column,3);
r=runCheck(py,{...base,document:'```bash\ngh pr list --state open\n```'});assert.equal(r.matched,1);assert.equal(r.finding_count,0);
r=runCheck(py,{...base,document:'hello'});assert.equal(r.matched,0);
r=runCheck(py,{...base,mode:'migration',source:'kubectl-1.17.17',target:'kubectl-1.35',document:'```bash\nkubectl run test --image=nginx --generator=run-pod/v1\n```'});assert.equal(r.finding_count,1);assert.equal(r.findings[0].kind,'missing-in-target');
r=runCheck(py,{...base,format:'rst',document:'.. code-block:: bash\n\n   gh pr list --reviewers\n'});assert.equal(r.findings[0].flag_line,3);
r=runCheck(py,{...base,source:'uv-0.13.15',document:'```bash\nuv run ruff --fix\n```'});assert.equal(r.matched,1);assert.equal(r.finding_count,0);
r=runCheck(py,{...base,source:'pip-26.3',document:'```bash\npy -m pip download --destination-directory DIR -r requirements.txt\n```'});assert.equal(r.matched,1);assert.equal(r.finding_count,0);
r=runCheck(py,{...base,source:'terraform-1.11.4',document:'```bash\nterraform -chdir=infra plan -var-fiel settings.tfvars\n```'});assert.equal(r.matched,1);assert.equal(r.findings[0].flag,'-var-fiel');assert.equal(r.findings[0].suggestion,'-var-file');
r=runCheck(py,{...base,mode:'review',document:'```bash\ngh repo list --private\ngh pr list --state open\n```'});assert.equal(r.matched,1);assert.equal(r.matched_examples,2);assert.equal(r.scope,2);assert.equal(r.finding_count,1);assert.equal(r.preview_edits,1);assert(r.patch.includes('+gh repo list --visibility=private'));
r=runCheck(py,{...base,mode:'review',source:'terraform-1.11.4',document:'```bash\nterraform plan -no-color\n```'});assert.equal(r.matched,0);assert.equal(r.matched_examples,1);assert.equal(r.scope,0);
assert.equal(py.globals.has('_df_text'),false);assert.equal(py.globals.has('_df_settings'),false);assert.equal(py.globals.has('_df_check'),false);
const badProxy=py.runPython(`import io,zipfile
_df_bad=io.BytesIO()
with zipfile.ZipFile(_df_bad,'w') as _df_z: _df_z.writestr('../outside.py','untrusted')
_df_bad.getvalue()`);
const bad=badProxy.toJs?badProxy.toJs():badProxy;
const badHash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bad)),x=>x.toString(16).padStart(2,'0')).join('');
await assert.rejects(initializeEngine(py,{...config,sha256:badHash},bad),/Unsafe or incomplete wheel member set/);
if(badProxy.destroy)badProxy.destroy();
await assert.rejects(initializeEngine(py,{...config,sha256:'f'.repeat(64)},new Uint8Array(bytes)),/checksum/);assert.throws(()=>validateConfig({...config,wheel:'https://example.net/x.whl'}));console.log('all WASM smoke paths pass');
