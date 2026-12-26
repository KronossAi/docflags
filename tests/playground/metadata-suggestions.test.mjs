import {test} from 'node:test';
import assert from 'node:assert/strict';
import {wirePlayground,runPresetSuggestions,MAX_METADATA_BYTES} from '../../docs/playground.mjs';
import {fixture} from './dom-fixture.mjs';

const presets=[{name:'helm-3.17.3',commands:['helm install'],review_commands:[]},{name:'pnpm-12.30.1',commands:['pnpm add'],review_commands:[]}];
const report={schema:'docflags-preset-suggestions/v1',sources:[{file:'go.mod',status:'skipped-invalid-or-unreadable'}],
 tools:[{family:'pnpm',declared_versions:['12.30.1'],status:'exact-declaration',suggested_preset:'pnpm-12.30.1',
 evidence:[{file:'package.json',field:'packageManager',version:'12.30.1'}],configured_version_mismatch:true},
 {family:'go',declared_versions:[],status:'constraint-only',evidence:[]}],
 suggested_presets:['pnpm-12.30.1']};

test('local multi-file metadata, explicit selection, no document replacement or automatic check',async()=>{
 const doc=fixture(),el=id=>doc.getElementById(id);let count=0,input;
 await wirePlayground(doc,{loadEngine:async()=>({engine:{},metadata:{version:'1.5.0',presets,presetSuggestions:true}}),
  suggest:(_engine,metadata)=>{input=metadata;return report;},
  check:()=>{count++;return {matched:1,scope:1,finding_count:0,findings:[]};}});
 assert.equal(el('metadata-panel').hidden,false);assert.equal(count,1);
 el('document').value='keep my documentation';el('document').oninput();
 el('metadata-text').value='{"packageManager":"pnpm@12.30.1"}';el('metadata-text').oninput();
 el('metadata-file').value='go.mod';el('metadata-file').onchange();
 el('metadata-text').value='go 1.27';el('metadata-text').oninput();
 el('metadata-file').value='package.json';el('metadata-file').onchange();
 assert.equal(el('metadata-text').value,'{"packageManager":"pnpm@12.30.1"}');
 el('metadata-analyze').onclick();
 assert.deepEqual(input,{'package.json':'{"packageManager":"pnpm@12.30.1"}','go.mod':'go 1.27'});
 assert.match(el('metadata-result').textContent,/differs from configured preset/);
 assert.match(el('metadata-result').textContent,/compatibility constraint/);
 assert.match(el('metadata-result').textContent,/skipped/);
 assert.equal(el('source').value,'helm-3.17.3');assert.equal(el('metadata-apply').disabled,true);
 el('metadata-preset').value='pnpm-12.30.1';el('metadata-preset').onchange();assert.equal(el('metadata-apply').disabled,false);
 el('metadata-apply').onclick();assert.equal(el('source').value,'pnpm-12.30.1');
 assert.equal(el('document').value,'keep my documentation');assert.equal(count,1);assert.equal(el('matched').textContent,'—');
 assert.equal(el('starter-panel').hidden,false);
 assert.match(el('starter-cli').textContent,/docflags==1.5.0/);
 assert.match(el('starter-cli').textContent,/--preset pnpm-12.30.1/);
 el('metadata-text').value='different version';el('metadata-text').oninput();
 assert.equal(el('metadata-apply').disabled,true);assert.equal(el('metadata-result').hidden,true);
 el('metadata-clear').onclick();assert.equal(el('metadata-text').value,'');assert.match(el('metadata-status').textContent,/0 metadata/);
});

test('legacy engines keep the feature hidden; failed or conflicting detection never applies a preset',async()=>{
 const old=fixture();await wirePlayground(old,{loadEngine:async()=>({engine:{},metadata:{version:'1.4.0',presets}}),check:()=>({matched:1,scope:1,finding_count:0,findings:[]})});
 assert.equal(old.getElementById('metadata-panel').hidden,true);
 const doc=fixture(),el=id=>doc.getElementById(id);let fail=false;
 await wirePlayground(doc,{loadEngine:async()=>({engine:{},metadata:{version:'1.5.0',presets,presetSuggestions:true}}),
  suggest:()=>{if(fail)throw Error('arbitrary sensitive metadata');return {...report,tools:[{family:'pnpm',declared_versions:['11.25.0','12.30.1'],status:'conflicting-versions',evidence:[]}],suggested_presets:[]};},
  check:()=>({matched:1,scope:1,finding_count:0,findings:[]})});
 el('metadata-text').value='metadata';el('metadata-text').oninput();el('metadata-analyze').onclick();
 assert.match(el('metadata-status').textContent,/No exact suggestion/);assert.equal(el('metadata-preset').disabled,true);
 fail=true;el('metadata-analyze').onclick();assert.match(el('metadata-status').textContent,/Could not analyze/);
 assert(!el('metadata-status').textContent.includes('sensitive'));assert.equal(el('metadata-apply').disabled,true);
 assert.equal(el('source').value,'helm-3.17.3');
});

test('invalid input is rejected before entering Python and interpreter input is cleared on errors',()=>{
 let called=0, keys=new Set();
 const py={globals:{set:(key)=>keys.add(key),delete:(key)=>keys.delete(key)},runPython:()=>{called++;throw Error('engine error');}};
 for(const bad of [{},{'../package.json':'x'},{'package.json':'é'.repeat(MAX_METADATA_BYTES/2+1)},{'package.json':'x'.repeat(MAX_METADATA_BYTES),'go.mod':'x'},{'package.json':5}])assert.throws(()=>runPresetSuggestions(py,bad));
 assert.equal(called,0);assert.equal(keys.size,0);
 assert.throws(()=>runPresetSuggestions(py,{'package.json':'{}'}));assert.equal(called,1);assert.equal(keys.size,0);
});
