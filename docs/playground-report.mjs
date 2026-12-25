// A distinct, local-only report format; not a repository audit baseline.
import {parsePublicRepoUrl,readmePathFormat} from './github-readme.mjs';

export const REPORT_SCHEMA='docflags-playground-report/v1';
export const MAX_EXPORT_FINDINGS=2000;
const fields=(value,names)=>Object.fromEntries(names.filter(name=>Object.hasOwn(value||{},name)).map(name=>[name,value[name]]));
const count=n=>Number.isSafeInteger(n)&&n>=0;
const safePreset=name=>typeof name==='string'&&/^[a-z0-9][a-z0-9.-]{0,79}$/.test(name);

function finding(row){
 const out=fields(row,['line','command','flag','option','kind','suggestion','flag_line','column','end_column','guidance','reference','preview_replacement']);
 for(const key of ['source','target'])if(Object.hasOwn(row,key))out[key]=row[key]===null?null:fields(row[key],['canonical','takes_value']);
 return out;
}
function sourceInfo(origin){
 if(origin?.kind==='github-readme'){
  const repo=parsePublicRepoUrl(origin.url);
  if(!readmePathFormat(origin.path)||!/^[a-f0-9]{40}$/.test(origin.sha))throw Error('Invalid imported source identity.');
  return {kind:'github-readme',repository:repo.url,path:origin.path,source_blob_sha:origin.sha,edited_copy:!!origin.edited};
 }
 return {kind:origin?.kind==='sample'?'sample':'pasted-document'};
}
function diagnosticsInfo(result){
 const d=result.coverage_diagnostics;
 if(!result.coverage||!d)return null;
 const out=fields(d,['definition','record_reasons','check_outcomes','scope_events','sample_lines','catalog_definition']);
 if(Array.isArray(d.catalogs))out.catalogs=d.catalogs.map(row=>fields(row,['preset','command_prefixes','matched_prefixes','checked','records_with_findings','findings','check_outcomes']));
 return out;
}
export function createPlaygroundReport(metadata,params,result,origin){
 if(!/^\d+\.\d+\.\d+(?:\.dev\d+)?$/.test(metadata.version)||!['lint','usage','migration','review'].includes(params.mode)||
    !['markdown','rst','asciidoc'].includes(params.format)||![result.matched,result.scope,result.finding_count].every(count)||!Array.isArray(result.findings))throw Error('Invalid audit result.');
 const names=params.presets??[params.source];
 if(!Array.isArray(names)||!names.length||names.length>32||!names.every(safePreset)||names[0]!==params.source||
    (params.mode==='migration'&&!safePreset(params.target)))throw Error('Invalid catalog selection.');
 const rows=result.export_findings??result.findings;
 if(!Array.isArray(rows)||rows.length>result.finding_count)throw Error('Invalid findings count.');
 const exported=rows.slice(0,MAX_EXPORT_FINDINGS).map(finding);
 const coverage=result.coverage?fields(result.coverage,['read','checked','uncatalogued','ignored','coverage_percent','definition']):null;
 const check={mode:params.mode,document_format:params.format,shell_mode:params.mode==='usage'?'usage':'structured',
  presets:[...names],strict_options:['lint','usage'].includes(params.mode)&&!!params.strict,
  prompted_fences:!!params.prompts,quoted_variables:params.mode!=='usage'&&!!params.variables};
 if(params.mode==='migration')check.target_preset=params.target;
 const limitations=[
  'Static inspection only; no commands were executed. A matched record is not proof of runtime validity.',
  'Only the explicitly selected catalogs and supported document syntax were checked. Zero matches is not validation.',
  'Pasted document text, project metadata contents and review patch text are omitted. Findings retain option spellings and source positions; review before sharing.',
  'This browser report is not a repository audit baseline.'
 ];
 let modeSummary=null;
 if(params.mode==='migration'){
  modeSummary=fields(result.summary,['source_matched','shared_matched','source_only_matched']);
  limitations.push('Only shared source/target prefixes and recognized source options are compared. Missing options are absent from captured help, not proof of runtime failure.');
 }else if(params.mode==='review'){
  modeSummary=fields(result,['matched_examples','reviewed_examples','preview_edits','patch_truncated']);
  limitations.push('Only attested deprecation rules are reviewed. The patch itself is not included; use the separate patch preview.');
 }else if(!coverage){
  limitations.push('This engine does not provide detailed coverage diagnostics. The matched count alone does not measure document coverage.');
 }
 if(exported.length<result.finding_count)limitations.push('Findings export is truncated; use the local CLI for the full result.');
 // Snapshot only the allowlisted report data, never the editor or suggestion drafts.
 return JSON.parse(JSON.stringify({
  schema:REPORT_SCHEMA,engine:{version:metadata.version,wheel_sha256:/^[a-f0-9]{64}$/.test(metadata.wheelSha256||'')?metadata.wheelSha256:null},
  check,source:sourceInfo(origin),summary:{matched_examples:result.matched,scope_prefixes:result.scope,
   scope_kind:params.mode==='migration'?'shared-command-prefixes':params.mode==='review'?'deprecation-rule-prefixes':'selected-command-prefixes',
   finding_count:result.finding_count,exported_findings:exported.length,findings_truncated:exported.length<result.finding_count},
  coverage,coverage_diagnostics:diagnosticsInfo(result),mode_summary:modeSummary,findings:exported,limitations
 }));
}
// Escape Markdown/HTML and prevent active links, mentions or layout injection.
const md=value=>String(value??'n/a').replace(/[\r\n\t]/g,' ').replace(/[&<>"'|\\`*_\[\]()!#@~:\.]/g,c=>'&#'+c.charCodeAt(0)+';');
const table=(heads,rows)=>['| '+heads.join(' | ')+' |','| '+heads.map(()=> '---').join(' | ')+' |',...rows.map(row=>'| '+row.map(md).join(' | ')+' |')];
export function reportMarkdown(report){
 const {engine,check,source,summary:s,coverage:c,coverage_diagnostics:d}=report;
 const out=['# DocFlags browser audit','', 'Engine: '+md(engine.version)+(engine.wheel_sha256?' (wheel SHA-256 '+md(engine.wheel_sha256)+')':''),
  'Mode: '+md(check.mode)+'; format: '+md(check.document_format)+'; shell mode: '+md(check.shell_mode),
  'Selected catalogs: '+check.presets.map(md).join(', ')];
 if(check.target_preset)out.push('Target catalog: '+md(check.target_preset));
 out.push('Settings: strict options '+check.strict_options+'; prompted fences '+check.prompted_fences+'; quoted variables '+check.quoted_variables);
 out.push('Source: '+md(source.kind));
 if(source.kind==='github-readme')out.push('Repository: '+md(source.repository)+'; path: '+md(source.path),'Original blob SHA: '+md(source.source_blob_sha)+'; '+(source.edited_copy?'edited copy (not the original blob contents)':'imported contents (line endings normalized)'));
 out.push('', '## Summary','',s.matched_examples+' matched examples; '+s.scope_prefixes+' '+md(s.scope_kind)+'.',
  s.finding_count+' findings; '+s.exported_findings+' exported'+(s.findings_truncated?' (truncated).':'.'));
 if(!s.matched_examples)out.push('No matched examples: this is not a clean check.');
 if(report.mode_summary)out.push('', '### Mode details','',...table(['Metric','Count'],Object.entries(report.mode_summary)));
 if(c)out.push('', '## Coverage','',c.checked+' of '+c.read+' emitted records matched ('+(c.coverage_percent===null?'undefined':md(c.coverage_percent)+'%')+'); '+c.uncatalogued+' uncatalogued; '+c.ignored+' ignored.',md(c.definition));
 if(d){
  for(const [title,key] of [['Uncatalogued / ignored','record_reasons'],['Matched record outcomes','check_outcomes'],['Separate extraction events','scope_events']]){
   const rows=Object.entries(d[key]||{}).map(([reason,n])=>[reason,n,key==='scope_events'?'':(d.sample_lines?.[reason]||[]).join(', ')]);
   out.push('', '### '+title,'',...table(['Reason','Count','Sample lines'],rows.length?rows:[['None',0,'']]));
  }
  if(d.definition)out.push('',md(d.definition));
  if(d.catalogs){
   out.push('', '### Selected catalog results','',...table(['Catalog','Matched prefixes / scope','Checked','Parser end','Records with findings','Findings','Outcomes'],d.catalogs.map(row=>[row.preset??'Custom catalog',row.matched_prefixes+' / '+row.command_prefixes,row.checked,row.check_outcomes?.['scanned-to-parser-end']??0,row.records_with_findings,row.findings,Object.entries(row.check_outcomes||{}).map(([reason,n])=>reason+': '+n).join('; ')])));
   if(d.catalog_definition)out.push('',md(d.catalog_definition));
  }
 }
 out.push('', '## Findings','');
 if(report.findings.length)out.push(...table(['Line','Column','Command','Option','Kind','Suggestion / guidance / reference'],report.findings.map(row=>[
  row.flag_line??row.line,row.column,row.command,row.flag??row.option,row.kind??'unknown-option',
  [row.suggestion,row.preview_replacement,row.source&&('source '+row.source.canonical+' (takes value: '+row.source.takes_value+')'),row.target&&('target '+row.target.canonical+' (takes value: '+row.target.takes_value+')'),row.guidance,row.reference].filter(Boolean).join(' · ')
 ])));
 else out.push(s.matched_examples?'No findings in the matched scope.':'No findings exported; no matched examples.');
 out.push('', '## Limitations','',...report.limitations.map(value=>'- '+md(value)));
 return out.join('\n')+'\n';
}
export function serializePlaygroundReport(report,format){
 if(!report||report.schema!==REPORT_SCHEMA)throw Error('No current audit report.');
 if(format==='json')return {filename:'docflags-audit.json',mime:'application/json',text:JSON.stringify(report,null,2)+'\n'};
 if(format==='md')return {filename:'docflags-audit.md',mime:'text/markdown;charset=utf-8',text:reportMarkdown(report)};
 throw Error('Unsupported report format.');
}
export function downloadPlaygroundReport(document,file){
 const url=URL.createObjectURL(new Blob([file.text],{type:file.mime}));
 const link=document.createElement('a');
 try{
  link.href=url;link.download=file.filename;link.hidden=true;
  document.body.append(link);link.click();
 }finally{
  link.remove();
  // Give browsers time to start reading the local Blob.
  setTimeout(()=>URL.revokeObjectURL(url),1000);
 }
}
