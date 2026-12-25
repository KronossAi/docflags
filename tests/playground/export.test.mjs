import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createPlaygroundReport,serializePlaygroundReport,MAX_EXPORT_FINDINGS,REPORT_SCHEMA} from '../../docs/playground-report.mjs';
import {wirePlayground} from '../../docs/playground.mjs';
import {fixture} from './dom-fixture.mjs';

const presets=[
 {name:'helm-3.17.3',commands:['helm install'],review_commands:[]},
 {name:'gh-2.108.0',commands:['gh pr list'],review_commands:['gh pr list']},
 {name:'gh-2.46.0',commands:['gh pr list'],review_commands:[]}
];
const metadata={version:'1.5.0',wheelSha256:'a'.repeat(64),multiPresets:true,presets};
const params={mode:'lint',format:'markdown',source:'helm-3.17.3',target:'gh-2.46.0',presets:['helm-3.17.3','gh-2.108.0'],document:'SECRET_DOCUMENT',prompts:true,variables:true,strict:true};
const row={line:2,flag_line:3,column:4,command:'gh pr list',flag:'--reviewers',suggestion:'--reviewer',unexpected:'SECRET_METADATA'};
const result={matched:1,scope:2,finding_count:1,findings:[row],patch:'SECRET_PATCH',
 coverage:{read:2,checked:1,ignored:1,uncatalogued:0,coverage_percent:50,definition:'Coverage definition'},
 coverage_diagnostics:{record_reasons:{'unresolved-expansion':1},check_outcomes:{'unknown-option':1},scope_events:{},sample_lines:{'unresolved-expansion':[6]},catalog_definition:'Catalog definition',
 catalogs:[{preset:'helm-3.17.3',command_prefixes:1,matched_prefixes:0,checked:0,records_with_findings:0,findings:0,check_outcomes:{}},
 {preset:'gh-2.108.0',command_prefixes:1,matched_prefixes:1,checked:1,records_with_findings:1,findings:1,check_outcomes:{'unknown-option':1}}]}};

test('report snapshots verified engine, settings, origin, catalog diagnostics and findings without raw input',()=>{
 const report=createPlaygroundReport(metadata,params,result,{kind:'github-readme',url:'https://github.com/example/project',path:'.github/README.rst',sha:'b'.repeat(40),edited:true,text:'SECRET_SOURCE'});
 const json=serializePlaygroundReport(report,'json'),markdown=serializePlaygroundReport(report,'md');
 assert.equal(json.filename,'docflags-audit.json');assert.equal(markdown.filename,'docflags-audit.md');
 const data=JSON.parse(json.text);
 assert.equal(data.schema,REPORT_SCHEMA);assert.equal(data.engine.wheel_sha256,'a'.repeat(64));
 assert.deepEqual(data.check.presets,params.presets);assert.equal(data.check.strict_options,true);assert.equal(data.check.prompted_fences,true);assert.equal(data.check.quoted_variables,true);
 assert.equal(data.source.edited_copy,true);assert.equal(data.source.source_blob_sha,'b'.repeat(40));
 assert.deepEqual(data.coverage_diagnostics.catalogs,result.coverage_diagnostics.catalogs);
 assert.equal(data.findings[0].flag_line,3);assert.equal(data.summary.exported_findings,1);
 assert(!json.text.includes('SECRET_'));assert(!markdown.text.includes('SECRET_'));
 assert.match(markdown.text,/Selected catalog results/);assert.match(markdown.text,/edited copy \(not the original blob contents\)/);
 assert.match(markdown.text,/repository audit baseline/);
 assert.throws(()=>serializePlaygroundReport(report,'html'));
 result.findings[0].flag='--changed';assert.equal(report.findings[0].flag,'--reviewers');result.findings[0].flag='--reviewers';
});

test('export count is distinct from UI preview and reports truncation, zero matches and no legacy coverage',()=>{
 const rows=Array.from({length:MAX_EXPORT_FINDINGS+10},()=>({...row}));
 const big=createPlaygroundReport(metadata,params,{...result,findings:rows.slice(0,100),export_findings:rows,finding_count:rows.length});
 assert.equal(big.findings.length,MAX_EXPORT_FINDINGS);assert.equal(big.summary.findings_truncated,true);
 assert.match(serializePlaygroundReport(big,'md').text,/truncated/);
 const legacy=createPlaygroundReport({version:'1.4.0'},params,{matched:0,scope:2,findings:[],finding_count:0},{kind:'pasted-document'});
 assert.equal(legacy.coverage,null);assert.equal(legacy.coverage_diagnostics,null);
 assert.match(serializePlaygroundReport(legacy,'md').text,/not a clean check/);
 assert.match(serializePlaygroundReport(legacy,'md').text,/does not provide detailed coverage/);
});

test('review and migration preserve mode semantics and escape Markdown without exporting patch',()=>{
 const review=createPlaygroundReport(metadata,{...params,mode:'review',presets:undefined}, {matched:1,scope:2,finding_count:1,
  findings:[{line:2,command:'gh repo list',flag:'--private',guidance:'<script>alert(1)</script> [link](https://bad.example) @person|\n# heading'}],
  matched_examples:2,reviewed_examples:1,preview_edits:1,patch:'SECRET_PATCH'},{kind:'sample'});
 assert.equal(review.check.strict_options,false);
 const text=serializePlaygroundReport(review,'md').text;
 assert(!text.includes('<script>'));assert(!text.includes('[link]'));assert(!text.includes('@person'));assert(!text.includes('SECRET_PATCH'));
 assert.equal(review.mode_summary.preview_edits,1);
 const migration=createPlaygroundReport(metadata,{...params,presets:undefined,mode:'migration',source:'gh-2.108.0',target:'gh-2.46.0'},
  {matched:1,scope:3,finding_count:1,summary:{source_matched:2,shared_matched:1,source_only_matched:1},findings:[{line:2,command:'gh pr list',option:'--state',kind:'arity-changed',source:{canonical:'--state',takes_value:false},target:{canonical:'--state',takes_value:true}}]});
 assert.equal(migration.check.target_preset,'gh-2.46.0');assert.equal(migration.scope_kind,undefined);
 assert.equal(migration.summary.scope_kind,'shared-command-prefixes');
 assert.equal(migration.mode_summary.source_only_matched,1);
 assert.match(serializePlaygroundReport(migration,'md').text,/takes value&#58; true/);
});

test('download controls only use successful current results and never auto-download',async()=>{
 const doc=fixture(),el=id=>doc.getElementById(id);let files=[],fail=false;
 await wirePlayground(doc,{loadEngine:async()=>({engine:{},metadata}),check:()=>{if(fail)throw Error('check failed');return result;},download:file=>files.push(file),
 loadReadme:async()=>({owner:'example',repo:'project',url:'https://github.com/example/project',path:'README.md',format:'markdown',sha:'b'.repeat(40),text:'imported SECRET_SOURCE'})});
 assert.equal(files.length,0);assert.equal(el('export-json').disabled,false);
 el('export-json').onclick();assert.equal(JSON.parse(files[0].text).source.kind,'sample');
 el('document').value='changed SECRET_SOURCE';el('document').oninput();assert.equal(el('export-json').disabled,true);
 el('export-json').onclick();assert.equal(files.length,1);
 el('run').onclick();el('export-markdown').onclick();assert.equal(files.length,2);assert(!files[1].text.includes('SECRET_SOURCE'));
 el('source').value='gh-2.108.0';el('source').onchange();assert.equal(el('export-markdown').disabled,true);
 await el('repo-load').onclick();el('export-json').onclick();
 assert.equal(JSON.parse(files[2].text).source.edited_copy,false);
 el('document').value='edited imported content';el('document').oninput();el('run').onclick();el('export-json').onclick();
 assert.equal(JSON.parse(files[3].text).source.edited_copy,true);
 fail=true;el('run').onclick();assert.equal(el('export-json').disabled,true);
 el('export-json').onclick();assert.equal(files.length,4);
});
