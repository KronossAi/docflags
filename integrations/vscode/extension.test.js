'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const {catalogPath, readFindings} = require('./extension');
test('resolve nested catalog but reject traversal or absolute settings', () => {
  const root = path.resolve('workspace');
  assert.equal(catalogPath(root, 'docs/cli-help.json'), path.join(root,'docs','cli-help.json'));
  for (const name of ['', '../outside.json', root, '.']) assert.throws(() => catalogPath(root, name));
});
test('read diagnostics from CLI exit 1 and handle malformed or failed output', () => {
  const finding = {line: 6, flag: '--no-parents', suggestion: '--parents=false'};
  assert.deepEqual(readFindings({code:1}, JSON.stringify({findings:[finding,{line:0}]}), ''), [finding]);
  assert.deepEqual(readFindings(null, '{"findings":[]}', ''), []);
  assert.throws(() => readFindings({code:2}, '', 'missing catalog'), /missing catalog/);
  assert.throws(() => readFindings(null, '{}', ''), /Invalid DocFlags output/);
});
const {readReport,cliArguments,codePointRange,safeLine,supportedDocument,findingMessage}=require('./extension');
test('use pinned presets, explicit options and workspace boundary, no shell',()=>{
  const root=path.resolve('workspace'); const file=path.join(root,'demo.adoc');
  const args=cliArguments(root,file,{presets:['uv-0.13.15','ripgrep-15.2.0'],shellMode:'structured',strictOptions:true,quotedVariables:true,promptedFences:true});
  assert.deepEqual(args,['--workspace-root',root,'--format','json','--preset','uv-0.13.15','--preset','ripgrep-15.2.0','--shell-mode','structured','--strict-options','--prompted-fences','--quoted-variables','--',file]);
  assert.throws(()=>cliArguments(root,file,{presets:['bad; echo'],shellMode:'structured'}));
  assert.throws(()=>cliArguments(root,file,{presets:['gh-2.108.0'],shellMode:'conservative',quotedVariables:true}));
  const usage=cliArguments(root,file,{presets:['gh-2.108.0'],shellMode:'usage'});
  assert.equal(usage[usage.indexOf('--shell-mode')+1],'usage');
  assert.throws(()=>cliArguments(root,file,{presets:['gh-2.108.0'],shellMode:'usage',quotedVariables:true}));
  assert.equal(supportedDocument({languageId:'plaintext',uri:{scheme:'file',fsPath:file}}),true);
});
test('precise physical lines and UTF-16 ranges for Unicode source',()=>{
  const text='echo 🐍; gh --bad';const idx=Array.from(text).indexOf('-');
  const f={line:1,flag_line:2,column:idx+1,end_column:idx+6,flag:'--bad'};
  assert.equal(safeLine(f,2),1);const [a,b]=codePointRange(text,f);assert.equal(text.slice(a,b),'--bad');
  assert.equal(codePointRange(text,{line:1,flag:'--bad'}),null);
  assert.equal(safeLine({line:99},2),null);
  assert.match(findingMessage({kind:'missing-option-value',flag:'--output'}),/Missing required value/);
  assert.equal(readReport(null,'{"findings":[],"matched_examples":0}','').matched,0);
});
