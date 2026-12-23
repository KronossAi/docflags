import {test} from 'node:test';
import assert from 'node:assert/strict';
import {wirePlayground} from '../../docs/playground.mjs';

// A deliberately small DOM fixture tests control wiring without claiming a
// full visual browser check. The engine is exercised separately in WASM.
function fixture(){
 const nodes=new Map();
 const make=()=>({value:'',checked:false,disabled:true,hidden:false,textContent:'',options:[],
   get selectedOptions(){return this.options.filter(x=>x.value===this.value);},
   replaceChildren(){this.options=[];},append(x){this.options.push(x);}});
 for(const id of ['mode','format','source','target','strict','prompts','variables','bad','good','document','run','result','target-panel','coverage','engine-version','matched','findings','scope','copy-patch','match-label','scope-label'])nodes.set(id,make());
 nodes.get('mode').value='lint';nodes.get('format').value='markdown';
 return {getElementById:id=>nodes.get(id),createElement:()=>make()};
}
const metadata={version:'1.3.0.dev0',presets:[{name:'gh-2.108.0',commands:['gh repo list','gh pr list'],review_commands:['gh repo list']},{name:'gh-2.46.0',commands:['gh pr list'],review_commands:[]},{name:'terraform-1.11.4',commands:['terraform plan'],review_commands:[]}]};

test('changing format, version or mode preserves pasted text and clears stale results',async()=>{
 const doc=fixture(),el=id=>doc.getElementById(id);let params,clipboardText;
 await wirePlayground(doc,{loadEngine:async()=>({engine:{},metadata}),check:(_engine,p)=>{params=p;return p.mode==='review'?{matched:1,scope:1,finding_count:1,findings:[{line:2,command:'gh repo list',flag:'--private'}],preview_edits:1,patch:'+gh repo list --visibility=private'}:{matched:1,scope:2,finding_count:0,findings:[]};},clipboard:{writeText:async text=>{clipboardText=text;}}});
 el('document').value='my exact pasted document';el('document').oninput();
 el('format').value='rst';el('format').onchange();assert.equal(el('document').value,'my exact pasted document');
 el('mode').value='migration';el('mode').onchange();assert.equal(el('document').value,'my exact pasted document');assert.equal(el('target').value,'gh-2.46.0');
 el('run').onclick();assert.equal(params.document,'my exact pasted document');assert.equal(el('matched').textContent,1);
 el('mode').value='review';el('mode').onchange();assert.equal(el('document').value,'my exact pasted document');assert.equal(el('matched').textContent,'—');
 el('run').onclick();assert.match(el('result').textContent,/Static patch preview/);assert.equal(el('copy-patch').hidden,false);await el('copy-patch').onclick();assert.equal(clipboardText,'+gh repo list --visibility=private');
 el('document').value='new input';el('document').oninput();assert.equal(el('copy-patch').hidden,true);assert.equal(el('matched').textContent,'—');
});
test('a catalog match with no deprecation rules is not classed as a clean review',async()=>{
 const doc=fixture(),el=id=>doc.getElementById(id);await wirePlayground(doc,{loadEngine:async()=>({engine:{},metadata}),check:()=>({matched:0,matched_examples:1,scope:0,finding_count:0,findings:[]})});
 el('mode').value='review';el('mode').onchange();el('source').value='terraform-1.11.4';el('source').onchange();el('run').onclick();assert.match(el('result').textContent,/not a clean review/);assert.equal(el('copy-patch').hidden,true);
});
