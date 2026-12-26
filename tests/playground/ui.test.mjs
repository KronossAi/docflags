import {test} from 'node:test';
import assert from 'node:assert/strict';
import {wirePlayground,starterSnippets} from '../../docs/playground.mjs';

// A deliberately small DOM fixture tests control wiring without claiming a
// full visual browser check. The engine is exercised separately in WASM.
import {fixture} from './dom-fixture.mjs';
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

test('first visit automatically runs the broken sample and corrected example runs in one click',async()=>{
 const doc=fixture(),el=id=>doc.getElementById(id);let samples=[],copied=[];
 const released={version:'1.4.0',presets:[...metadata.presets,{name:'helm-3.17.3',commands:['helm install'],review_commands:[]}]};
 await wirePlayground(doc,{loadEngine:async()=>({engine:{},metadata:released}),check:(_engine,p)=>{samples.push(p);const bad=/--name(?:\s|\])/.test(p.document);return {matched:1,scope:1,finding_count:bad?1:0,findings:bad?[{line:2,command:'helm install',flag:'--name'}]:[]};},clipboard:{writeText:async text=>{copied.push(text);}}});
 assert.equal(el('source').value,'helm-3.17.3');assert.equal(samples.length,1);assert.match(el('quick-status').textContent,/1 finding/);
 assert.equal(el('starter-panel').hidden,false);assert.match(el('starter-cli').textContent,/--preset helm-3.17.3/);
 await el('copy-cli').onclick();await el('copy-workflow').onclick();assert.equal(copied.length,2);assert.match(copied[1],/preset: helm-3.17.3/);assert.match(copied[0],/docflags==1.4.0/);assert.match(copied[1],/3a9836c8a25ff95b904fbbdac2238264f77293eb # v1.4.0/);
 el('good').onclick();assert.equal(samples.length,2);assert.match(el('quick-status').textContent,/0 findings/);
 el('document').value='my own private text';el('document').oninput();assert.equal(samples.length,2);assert.match(el('quick-status').textContent,/Not checked/);
 el('source').value='gh-2.108.0';el('source').onchange();assert.equal(el('document').value,'my own private text');assert.match(el('starter-cli').textContent,/--preset gh-2.108.0/);assert(!el('starter-cli').textContent.includes('my own private text'));
 el('strict').checked=true;el('strict').onchange();assert.equal(el('starter-panel').hidden,true);assert.equal(el('copy-workflow').disabled,true);
});
test('preset query is validated against available catalogs; starter rejects unreviewed releases and injection',async()=>{
 const doc=fixture(),el=id=>doc.getElementById(id);await wirePlayground(doc,{loadEngine:async()=>({engine:{},metadata:{...metadata,version:'1.3.0'}}),search:'?preset=terraform-1.11.4',check:()=>({matched:1,scope:1,finding_count:0,findings:[]})});
 assert.equal(el('source').value,'terraform-1.11.4');assert.match(el('starter-cli').textContent,/terraform-1.11.4/);
 assert.equal(starterSnippets('gh-2.108.0','1.3.0.dev1'),null);
 assert.equal(starterSnippets('gh-2.108.0','1.3.0','usage'),null);
 assert.equal(starterSnippets('gh-2.108.0','1.4.0','usage\nrun: bad'),null);
 assert.equal(starterSnippets('gh-2.108.0\nrun: bad','1.3.0'),null);
 const invalid=fixture();await wirePlayground(invalid,{loadEngine:async()=>({engine:{},metadata}),search:'?preset=bogus',check:()=>({matched:0,scope:0,finding_count:0,findings:[]})});
 assert.equal(invalid.getElementById('source').value,'gh-2.108.0');assert.equal(invalid.getElementById('starter-panel').hidden,true);
});
test('engine load failure remains actionable without falsely reporting a result',async()=>{
 const doc=fixture();await wirePlayground(doc,{loadEngine:async()=>{throw Error('offline');},check:()=>{throw Error('must not run');}});
 assert.match(doc.getElementById('quick-status').textContent,/unavailable/);assert.equal(doc.getElementById('run').disabled,true);
});

test('usage mode preserves text, generates exact release starter and runs bracketed samples',async()=>{
 const doc=fixture(),el=id=>doc.getElementById(id);let last,copied;
 const released={version:'1.4.0',presets:[...metadata.presets,{name:'helm-3.17.3',commands:['helm install'],review_commands:[]}]};
 await wirePlayground(doc,{loadEngine:async()=>({engine:{},metadata:released}),check:(_engine,p)=>{last=p;const bad=/--name(?:\s|\])/.test(p.document);return {matched:1,scope:1,finding_count:bad?1:0,findings:bad?[{line:2,command:'helm install',flag:'--name'}]:[]};},clipboard:{writeText:async text=>{copied=text;}}});
 el('document').value='my exact text';el('document').oninput();el('mode').value='usage';el('mode').onchange();
 assert.equal(el('document').value,'my exact text');assert.equal(el('strict').disabled,false);assert.equal(el('variables').disabled,true);
 assert.match(el('starter-cli').textContent,/docflags==1.4.0/);assert.match(el('starter-cli').textContent,/--shell-mode usage/);
 await el('copy-workflow').onclick();assert.match(copied,/shell-mode: usage/);assert.match(copied,/3a9836c8a25ff95b904fbbdac2238264f77293eb/);
 el('bad').onclick();assert.equal(last.mode,'usage');assert.match(last.document,/\[--name release\]/);assert.equal(el('findings').textContent,1);
 el('good').onclick();assert.match(last.document,/\[--namespace namespace\]/);assert.equal(el('findings').textContent,0);
 el('mode').value='lint';el('mode').onchange();assert.equal(el('variables').disabled,false);
});

test('public README import shows exact source, preserves selected preset and targets verified path',async()=>{
 const doc=fixture(),el=id=>doc.getElementById(id);let last;
 const released={version:'1.4.0',presets:[...metadata.presets,{name:'helm-3.17.3',commands:['helm install'],review_commands:[]}]};
 await wirePlayground(doc,{loadEngine:async()=>({engine:{},metadata:released}),loadReadme:async()=>({owner:'example',repo:'project',url:'https://github.com/example/project',path:'.github/README.rst',format:'rst',sha:'a'.repeat(40),text:'.. code-block:: bash\r\n\r\n   helm install --name sample ./chart\r\n'}),check:(_engine,p)=>{last=p;const n=p.document.includes('helm install')?1:0;return {matched:n,scope:1,finding_count:n,findings:n?[{line:3,command:'helm install',flag:'--name'}]:[]};}});
 el('source').value='helm-3.17.3';el('source').onchange();el('repo-url').value='https://github.com/example/project';
 await el('repo-load').onclick();
 assert.equal(last.source,'helm-3.17.3');assert.equal(last.format,'rst');assert.equal(el('matched').textContent,1);
 assert.match(el('repo-source').textContent,/\.github\/README.rst.*verified contents/);
 assert.match(el('starter-workflow').textContent,/files: \.github\/README.rst/);assert.match(el('starter-workflow').textContent,/paths:/);
 el('document').value='edited copy';el('document').oninput();assert.match(el('repo-source').textContent,/edited copy/);assert.equal(el('starter-panel').hidden,true);
 el('run').onclick();assert.match(el('quick-status').textContent,/not a clean check/);assert.equal(el('starter-panel').hidden,true);
 el('bad').onclick();assert.equal(el('repo-source').hidden,true);
});
test('failed or late import cannot overwrite edited text',async()=>{
 const doc=fixture(),el=id=>doc.getElementById(id);let resolve;
 const released={version:'1.4.0',presets:metadata.presets};
 await wirePlayground(doc,{loadEngine:async()=>({engine:{},metadata:released}),loadReadme:async url=>{
  if(url==='bad')throw Error('Missing README');
  return new Promise(r=>{resolve=r;});
 },check:()=>({matched:1,scope:1,finding_count:0,findings:[]})});
 el('document').value='keep my text';el('document').oninput();el('repo-url').value='bad';await el('repo-load').onclick();assert.equal(el('document').value,'keep my text');assert.match(el('repo-status').textContent,/Missing README/);
 el('repo-url').value='https://github.com/example/project';const pending=el('repo-load').onclick();
 el('document').value='new text typed while fetching';el('document').oninput();resolve({owner:'example',repo:'project',url:'https://github.com/example/project',text:'late README',path:'README.md',format:'markdown',sha:'a'.repeat(40)});await pending;
 assert.equal(el('document').value,'new text typed while fetching');assert.match(el('repo-status').textContent,/cancelled/);
});


test('coverage reasons show partial inspection and clear on input or mode changes',async()=>{
 const doc=fixture(),el=id=>doc.getElementById(id);
 const result={matched:2,scope:1,finding_count:0,findings:[],
  coverage:{read:4,checked:2,uncatalogued:1,ignored:1,coverage_percent:50},
  coverage_diagnostics:{record_reasons:{'uncatalogued-executable':1,'unresolved-expansion':1},check_outcomes:{'scanned-to-parser-end':1,'abbreviated-option':1},scope_events:{'console-output-lines':2},sample_lines:{'unresolved-expansion':[6]}}};
 await wirePlayground(doc,{loadEngine:async()=>({engine:{},metadata}),check:(_engine,p)=>p.mode==='lint'?result:{matched:0,scope:1,finding_count:0,findings:[]}});
 assert.equal(el('diagnostics-panel').hidden,false);
 assert.match(el('diagnostics-summary').textContent,/2 of 4.*50%.*1 uncatalogued.*1 ignored/);
 assert.match(el('diagnostics-detail').textContent,/Unresolved shell expansion: 1 \(sample line 6\)/);
 assert.match(el('diagnostics-detail').textContent,/Stopped at an abbreviated option/);
 assert.match(el('quick-status').textContent,/Coverage limits/);
 el('document').oninput();assert.equal(el('diagnostics-panel').hidden,true);assert.equal(el('diagnostics-detail').textContent,'');
 el('run').onclick();assert.equal(el('diagnostics-panel').hidden,false);
 el('mode').value='migration';el('mode').onchange();el('run').onclick();assert.equal(el('diagnostics-panel').hidden,true);
 assert.equal(starterSnippets('git-2.56.1','1.4.0'),null);
});

test('new 1.5.0 catalog versions cannot generate old released-install snippets',()=>{
 assert.equal(starterSnippets('pip-26.3.1','1.4.0'),null);
 assert.equal(starterSnippets('ripgrep-16.0.0','1.4.0'),null);
 assert.equal(starterSnippets('kind-0.33.0','1.4.0'),null);
 assert.equal(starterSnippets('task-3.55.0','1.4.0'),null);
 assert.equal(starterSnippets('uv-0.14.0','1.4.0'),null);
 assert.equal(starterSnippets('buildx-0.39.1','1.4.0'),null);
});

test('released 1.5.0 starters pin the reviewed commit and support new catalogs',()=>{
 const starter=starterSnippets(['helm-3.17.3','git-2.56.1'],'1.5.0','usage');
 assert.match(starter.cli,/docflags==1.5.0/);
 assert.match(starter.cli,/--preset git-2.56.1/);
 assert.match(starter.workflow,/6a340f8cd486b1f810f6c02c68a92c811189150f # v1.5.0/);
 assert.match(starter.workflow,/shell-mode: usage/);
 assert.equal(starterSnippets(['helm-3.17.3','helm-3.17.2'],'1.5.0'),null);
 assert.equal(starterSnippets('git-2.56.1','1.5.0.dev1'),null);
});
