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
  assert.match(findingMessage({kind:'invalid-option-value',flag:'--format'}),/Value outside verified choices/);
  assert.match(findingMessage({kind:'unknown-subcommand',flag:'<subcommand>'}),/Subcommand absent/);
  assert.match(findingMessage({kind:'missing-subcommand',flag:'<subcommand>'}),/Required subcommand missing/);
  assert.match(findingMessage({kind:'missing-required-option',flag:'--account'}),/Required option missing/);
  assert.match(findingMessage({kind:'conflicting-options',flag:'--slow',related_options:['--fast']}),/--slow conflicts with --fast/);
  assert.match(findingMessage({kind:'missing-required-option-group',flag:'<one-of>',related_options:['--fast','--slow']}),/Requires one of --fast, --slow/);
  assert.match(findingMessage({kind:'invalid-option-type',flag:'--count',expected_type:'integer'}),/Invalid integer/);
  assert.equal(readReport(null,'{"findings":[],"matched_examples":0}','').matched,0);
});

const {coverageText,unsupportedCoverage}=require('./extension');
test('coverage reports distinguish ignored, unmatched, stopped and excluded records',()=>{
  const report={matched_examples:2,findings:[],coverage:{read:4,checked:2,ignored:1,uncatalogued:1},
    coverage_diagnostics:{record_reasons:{'unresolved-expansion':1,'uncatalogued-executable':1},
      check_outcomes:{'abbreviated-option':1,'scanned-to-parser-end':1},
      scope_events:{'unsupported-fence-lines':2},sample_lines:{'unresolved-expansion':[4],'abbreviated-option':[2],'scanned-to-parser-end':[99]}}};
  const text=coverageText(readReport(null,JSON.stringify(report),''),8);
  assert.equal(text.short,'DocFlags: 2/4 checked');
  assert.match(text.details,/abbreviated option: 1 \(line 2\)/);
  assert.match(text.details,/unresolved expansion: 1 \(line 4\)/);
  assert.match(text.details,/outside record totals/);
  assert.doesNotMatch(text.details,/line 99/);
  assert.match(coverageText(readReport(null,'{"findings":[],"matched_examples":0}',''),8).details,/requires DocFlags CLI 1.5.0/);
  report.coverage.read=3;
  assert.throws(()=>readReport(null,JSON.stringify(report),''),/coverage totals/);
  report.coverage.read=4;report.coverage_diagnostics.sample_lines['abbreviated-option']=[1,2,3,4];
  assert.throws(()=>readReport(null,JSON.stringify(report),''),/coverage locations/);
});
test('fallback only on explicit legacy argparse rejection',()=>{
  assert(unsupportedCoverage({code:2},'usage: docflags ...\ndocflags: error: unrecognized arguments: --coverage-diagnostics\n'));
  assert(unsupportedCoverage({code:2},'docflags.py: error: unrecognized arguments: --coverage-diagnostics\n'));
  assert(!unsupportedCoverage({code:2},'docflags: missing catalog'));
  assert(!unsupportedCoverage({code:1},'docflags: error: unrecognized arguments: --coverage-diagnostics'));
  assert(!unsupportedCoverage({code:2},'docflags: error: unrecognized arguments: --coverage-diagnostics --another'));
});
test('catalog coverage validates totals and preserves no-match and partial outcomes',()=>{
 const report={matched_examples:2,findings:[{line:2,flag:'--old'}],coverage:{read:3,checked:2,ignored:1,uncatalogued:0},
  coverage_diagnostics:{record_reasons:{'unresolved-expansion':1},check_outcomes:{'unknown-option':1,'abbreviated-option':1},scope_events:{},sample_lines:{},
  catalogs:[
   {preset:'gh-2.108.0',command_prefixes:40,matched_prefixes:1,checked:1,findings:1,records_with_findings:1,check_outcomes:{'unknown-option':1}},
   {preset:'git-2.56.1',command_prefixes:39,matched_prefixes:1,checked:1,findings:0,records_with_findings:0,check_outcomes:{'abbreviated-option':1}},
   {preset:'helm-3.17.3',command_prefixes:21,matched_prefixes:0,checked:0,findings:0,records_with_findings:0,check_outcomes:{}}
  ]}};
 const read=()=>readReport(null,JSON.stringify(report),'');
 const detail=coverageText(read(),8).details;
 assert.match(detail,/gh-2.108.0: 1 matched; 1 finding/);
 assert.match(detail,/git-2.56.1: 1 matched; 0 finding/);
 assert.match(detail,/helm-3.17.3: 0 matched.*not validated/);
 assert.match(detail,/abbreviated option: 1/);
 const row=report.coverage_diagnostics.catalogs[0];
 row.findings=2;assert.throws(read,/catalog totals/);row.findings=1;
 row.check_outcomes={'unexpected-outcome':1};assert.throws(read,/catalog totals/);
 row.check_outcomes={'unknown-option':1};row.preset='bad\nname';assert.throws(read,/catalog row/);
});
