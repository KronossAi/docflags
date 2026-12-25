import {test} from 'node:test';
import assert from 'node:assert/strict';
import {wirePlayground,presetConflict,runCheck,starterSnippets} from '../../docs/playground.mjs';
import {fixture} from './dom-fixture.mjs';

const presets=[
 {name:'helm-3.17.3',commands:['helm install'],review_commands:[]},
 {name:'helm-3.17.2',commands:['helm upgrade'],review_commands:[]},
 {name:'gh-2.108.0',commands:['gh pr list'],review_commands:['gh pr list']},
 {name:'docker-27.5.1',commands:['docker ps'],review_commands:[]},
 {name:'compose-2.39.4',commands:['docker compose up'],review_commands:[]},
 {name:'overlap-1.0.0',commands:['gh pr list'],review_commands:[]},
];
const metadata={version:'1.4.0',multiPresets:true,presets};
const result={matched:2,scope:2,finding_count:0,findings:[]};

test('explicit add/remove preserves text, clears results, and pins every selected catalog',async()=>{
 const doc=fixture(),el=id=>doc.getElementById(id);let last,calls=0;
 await wirePlayground(doc,{loadEngine:async()=>({engine:{},metadata}),check:(_engine,p)=>{last=p;calls++;return result;}});
 assert.equal(el('multi-panel').hidden,false);
 el('document').value='my exact text';el('document').oninput();
 assert.equal(el('extra-preset').options.find(o=>o.value==='helm-3.17.2').disabled,true);
 el('extra-preset').value='gh-2.108.0';el('extra-preset').onchange();el('extra-toggle').onclick();
 assert.equal(calls,1);assert.equal(el('matched').textContent,'—');assert.equal(el('document').value,'my exact text');
 assert.match(el('multi-status').textContent,/2 selected/);
 assert.equal(el('extra-preset').options.find(o=>o.value==='overlap-1.0.0').disabled,true);
 assert.match(el('starter-cli').textContent,/--preset helm-3.17.3 --preset gh-2.108.0/);
 assert.match(el('starter-workflow').textContent,/preset: \|\n +helm-3.17.3\n +gh-2.108.0/);
 el('run').onclick();assert.deepEqual(last.presets,['helm-3.17.3','gh-2.108.0']);
 el('bad').onclick();assert.match(last.document,/helm install/);assert.match(last.document,/gh pr list/);
 el('mode').value='migration';el('mode').onchange();assert.match(el('multi-status').textContent,/paused/);
 el('run').onclick();assert(!('presets' in last));assert.equal(el('extra-toggle').disabled,true);
 el('mode').value='usage';el('mode').onchange();el('run').onclick();assert.equal(last.presets.length,2);
 el('source').value='gh-2.108.0';el('source').onchange();assert.equal(el('run').disabled,true);assert.match(el('multi-status').textContent,/one version/);
 const n=calls;el('run').onclick();assert.equal(calls,n);assert.match(el('result').textContent,/one version/);
 el('extra-preset').value='gh-2.108.0';el('extra-preset').onchange();el('extra-toggle').onclick();
 assert.equal(el('run').disabled,false);el('run').onclick();assert.deepEqual(last.presets,['gh-2.108.0']);
});

test('same CLI family and exact prefix overlap are conflicts, distinct Docker scopes are compatible',()=>{
 assert.match(presetConflict(['helm-3.17.3','helm-3.17.2'],presets),/one version/);
 assert.match(presetConflict(['gh-2.108.0','overlap-1.0.0'],presets),/overlap/);
 assert.match(presetConflict(['missing'],presets),/Unknown/);
 assert.equal(presetConflict(['docker-27.5.1','compose-2.39.4'],presets),'');
 assert.equal(starterSnippets(['helm-3.17.3','helm-3.17.2'],'1.4.0'),null);
 assert.equal(starterSnippets(['helm-3.17.3','gh-2.108.0'],'1.3.0'),null);
 assert.equal(starterSnippets(['helm-3.17.3','git-2.56.1'],'1.4.0'),null);
});

test('invalid multi-catalog inputs fail before crossing the Python boundary',()=>{
 let called=0;const py={globals:{set:()=>called++}};
 const p={mode:'lint',format:'markdown',source:'helm-3.17.3',document:'test'};
 for(const value of [[],['gh-2.108.0'],['helm-3.17.3','helm-3.17.3'],['helm-3.17.3','helm-3.17.2'],['helm-3.17.3','bad\nname'],'helm-3.17.3'])assert.throws(()=>runCheck(py,{...p,presets:value}));
 assert.throws(()=>runCheck(py,{...p,mode:'migration',presets:['helm-3.17.3','gh-2.108.0']}));
 assert.equal(called,0);
});
