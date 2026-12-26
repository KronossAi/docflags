'use strict';
const path = require('node:path');
const {execFile} = require('node:child_process');

function catalogPath(root, configured) {
  if (!configured || typeof configured !== 'string' || path.isAbsolute(configured) || /[\x00-\x1f\x7f]/.test(configured)) throw Error('Use a workspace-relative catalog path.');
  const absolute = path.resolve(root, configured);
  const relative = path.relative(root, absolute);
  if (!relative || relative === '..' || relative.startsWith('..' + path.sep) || path.isAbsolute(relative)) {
    throw Error('The catalog must be inside the workspace folder.');
  }
  return absolute;
}

function readReport(err, stdout, stderr) {
  if (err && err.code !== 1) throw Error((stderr.trim() || err.message).slice(0, 400));
  const parsed = JSON.parse(stdout);
  if (!Array.isArray(parsed.findings)) throw Error('Invalid DocFlags output.');
  const matched = Number.isSafeInteger(parsed.matched_examples) && parsed.matched_examples >= 0 ? parsed.matched_examples : null;
  return {matched, coverage: readCoverage(parsed, matched),
    findings: parsed.findings.filter(f => f && Number.isSafeInteger(f.line) && f.line > 0 && typeof f.flag === 'string')};
}
// Only render validated aggregate counts, bounded reason codes and line numbers.
function readCoverage(parsed, matched) {
  const c=parsed.coverage, d=parsed.coverage_diagnostics;
  if (c===undefined && d===undefined) return null; // Legacy CLI.
  const count=n=>Number.isSafeInteger(n) && n>=0;
  const object=x=>x && typeof x==='object' && !Array.isArray(x);
  const fields=['read','checked','uncatalogued','ignored'];
  if (!object(c) || !object(d) || !fields.every(k=>count(c[k])) ||
      c.checked!==matched || c.read!==c.checked+c.uncatalogued+c.ignored)
    throw Error('Invalid DocFlags coverage totals.');
  const groups=['record_reasons','check_outcomes','scope_events'];
  const validKey=k=>/^[a-z][a-z-]{0,79}$/.test(k);
  const sum=x=>Object.values(x).reduce((a,b)=>a+b,0);
  for(const g of groups) {
    if(!object(d[g]) || Object.keys(d[g]).length>128 ||
      !Object.entries(d[g]).every(([k,n])=>validKey(k)&&count(n)&&n>0))
        throw Error('Invalid DocFlags coverage reasons.');
  }
  if(sum(d.record_reasons)!==c.uncatalogued+c.ignored || sum(d.check_outcomes)!==matched ||
     !object(d.sample_lines) || Object.keys(d.sample_lines).length>256)
    throw Error('Invalid DocFlags coverage diagnostics.');
  const lines=Object.create(null);
  for(const [k,v] of Object.entries(d.sample_lines)) {
    if(!validKey(k) || !Array.isArray(v) || v.length>3 ||
      !v.every(n=>count(n)&&n>0) ||
      !(Object.hasOwn(d.record_reasons,k)||Object.hasOwn(d.check_outcomes,k)))
      throw Error('Invalid DocFlags coverage locations.');
    lines[k]=v;
  }
  let catalogs;
  if(d.catalogs!==undefined){
    const inventory=new Set();
    if(!Array.isArray(d.catalogs)||d.catalogs.length>40)throw Error('Invalid DocFlags catalog breakdown.');
    catalogs=d.catalogs.map(row=>{
      if(!object(row)||!(row.preset===null||(typeof row.preset==='string'&&/^[a-z0-9][a-z0-9.-]{0,79}$/.test(row.preset)))||
          inventory.has(row.preset)||!['checked','command_prefixes','matched_prefixes','records_with_findings','findings'].every(k=>count(row[k]))||
          row.matched_prefixes>row.command_prefixes||row.matched_prefixes>row.checked||
          row.records_with_findings>row.checked||row.records_with_findings>row.findings||
          !object(row.check_outcomes)||Object.keys(row.check_outcomes).length>128||
          !Object.entries(row.check_outcomes).every(([k,n])=>validKey(k)&&count(n)&&n>0)||
          sum(row.check_outcomes)!==row.checked)throw Error('Invalid DocFlags catalog row.');
      inventory.add(row.preset);
      return {preset:row.preset,checked:row.checked,command_prefixes:row.command_prefixes,matched_prefixes:row.matched_prefixes,
        records_with_findings:row.records_with_findings,findings:row.findings,check_outcomes:row.check_outcomes};
    });
    const combined=Object.create(null);
    for(const row of catalogs)for(const [reason,n] of Object.entries(row.check_outcomes))combined[reason]=(combined[reason]||0)+n;
    if(catalogs.reduce((n,row)=>n+row.checked,0)!==matched||
       catalogs.reduce((n,row)=>n+row.findings,0)!==parsed.findings.length||
       Object.keys(combined).length!==Object.keys(d.check_outcomes).length||
       Object.entries(combined).some(([reason,n])=>d.check_outcomes[reason]!==n))
      throw Error('Invalid DocFlags catalog totals.');
  }
  return {...Object.fromEntries(fields.map(k=>[k,c[k]])),
    record_reasons:d.record_reasons, check_outcomes:d.check_outcomes,
    scope_events:d.scope_events, sample_lines:lines, ...(catalogs===undefined?{}:{catalogs})};
}
function coverageText(report, lineCount) {
  const c=report.coverage;
  if(!c) return {short:'DocFlags: '+(report.matched===null?'coverage unavailable':report.matched+' matched'),
    details:'Detailed coverage requires DocFlags CLI 1.5.0 or later. Legacy CLI matched examples: '+(report.matched??'unknown')+'. A clean result is not proof every command was checked.'};
  const ratio=c.read ? (100*c.checked/c.read).toFixed(1)+'%' : 'no records';
  const lines=[`Checked ${c.checked}/${c.read} emitted records (${ratio}); ${c.uncatalogued} uncatalogued; ${c.ignored} ignored.`,
    'Checked means a catalog prefix matched and checking was attempted, not that every argument or runtime behavior was validated.'];
  if(c.catalogs?.length){
    lines.push('Results by selected catalog:');
    for(const row of c.catalogs){
      lines.push('  '+(row.preset??'Custom catalog')+': '+row.checked+' matched; '+row.findings+' finding(s) in '+row.records_with_findings+
        ' record(s); '+row.matched_prefixes+'/'+row.command_prefixes+' distinct prefixes; '+
        (row.checked?(row.check_outcomes['scanned-to-parser-end']||0)+' reached parser end':'no matched examples; not validated'));
      for(const [reason,n] of Object.entries(row.check_outcomes))if(reason!=='scanned-to-parser-end')lines.push('    '+reason.replaceAll('-',' ')+': '+n);
    }
    lines.push('Unmatched and ignored records are not attributed to a catalog.');
  }
  for(const [title,group] of [['Uncatalogued / ignored',c.record_reasons],['Matched-record outcomes',c.check_outcomes],['Excluded extraction events (outside record totals)',c.scope_events]]) {
    if(!Object.keys(group).length) continue;
    lines.push(title+':');
    for(const [reason,n] of Object.entries(group)) {
      const samples=title.startsWith('Excluded')?[]:(c.sample_lines[reason]||[]).filter(n=>n<=lineCount);
      lines.push('  '+reason.replaceAll('-',' ')+': '+n+(samples.length?' (line'+(samples.length===1?' ':'s ')+samples.join(', ')+')':''));
    }
  }
  return {short:`DocFlags: ${c.checked}/${c.read} checked`,details:lines.join('\n')};
}
function unsupportedCoverage(err,stderr) {
  // Retry only the exact old argparse error, not arbitrary CLI failures.
  return err?.code===2 && /(?:^|\n)docflags(?:\.py)?: error: unrecognized arguments: --coverage-diagnostics\s*$/.test(stderr);
}
function readFindings(err, stdout, stderr) {return readReport(err,stdout,stderr).findings;}

function cliArguments(root, docPath, settings) {
  const presets=settings.presets || [];
  if (!Array.isArray(presets) || presets.length > 40 || presets.some(x=>typeof x!=='string' || !/^[a-z0-9][a-z0-9.-]*$/.test(x))) throw Error('Use explicit versioned preset names.');
  const args=['--workspace-root',root,'--format','json'];
  if (presets.length) for (const preset of [...new Set(presets)]) args.push('--preset',preset);
  else args.push('--catalog',catalogPath(root,settings.catalog));
  const shellMode=settings.shellMode || 'structured';
  if (!['conservative','structured','usage'].includes(shellMode)) throw Error('Invalid shell mode.');
  args.push('--shell-mode',shellMode);
  if(settings.strictOptions) args.push('--strict-options');
  if(settings.promptedFences) args.push('--prompted-fences');
  if(settings.quotedVariables){
    if(shellMode!=='structured') throw Error('Quoted variables require structured mode.');
    args.push('--quoted-variables');
  }
  args.push('--',docPath);
  return args;
}
function supportedDocument(doc) {
  return !!doc && doc.uri.scheme==='file' && (doc.languageId==='markdown' || /\.(?:md|markdown|mdx|mdown|mkd|rst|rest|adoc|asciidoc)$/i.test(doc.uri.fsPath));
}
function safeLine(f,lineCount) {
  const line=Number.isSafeInteger(f.flag_line) && f.flag_line>0 ? f.flag_line : f.line;
  return line>0 && line<=lineCount ? line-1 : null;
}
function codePointRange(text,f) {
  if (!Number.isSafeInteger(f.column) || f.column<1) return null;
  const chars=Array.from(text);
  const start=f.column-1;
  if(start>=chars.length) return null;
  let end=Number.isSafeInteger(f.end_column) && f.end_column>f.column ? f.end_column-1 : start+1;
  end=Math.min(end,chars.length);
  return [chars.slice(0,start).join('').length,chars.slice(0,end).join('').length];
}
function findingMessage(f) {
  let message=f.kind==='missing-option-value'?'Missing required value for '+f.flag:
    f.kind==='unknown-subcommand'?'Subcommand absent from verified parser':
    f.kind==='missing-subcommand'?'Required subcommand missing':
    f.kind==='missing-required-option'?'Required option missing: '+f.flag:
    f.kind==='conflicting-options'?f.flag+' conflicts with '+(Array.isArray(f.related_options)?f.related_options:[]).join(', '):
    f.kind==='missing-required-option-group'?'Requires one of '+(Array.isArray(f.related_options)?f.related_options:[]).join(', '):
    f.kind==='invalid-option-type'?'Invalid '+(f.expected_type||'number')+' for '+f.flag:
    f.kind==='invalid-option-value'?'Value outside verified choices for '+f.flag:
    f.kind==='unknown-short-option'?'Short option absent from captured help: '+f.flag:'Unknown CLI option '+f.flag;
  if(typeof f.suggestion==='string') message+='; possible fix: '+f.suggestion;
  if(typeof f.guidance==='string') message+='; '+f.guidance+(typeof f.reference==='string'?' Reference: '+f.reference:'');
  return message;
}

function activate(context) {
  const vscode = require('vscode');
  const diagnostics = vscode.languages.createDiagnosticCollection('docflags');
  const output = vscode.window.createOutputChannel('DocFlags');
  const jobs = new Map(), reports = new Map();
  const status = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 30);
  status.command='docflags.showCoverage';
  function refreshStatus() {
    const doc=vscode.window.activeTextEditor?.document;
    const value=doc && !doc.isDirty && vscode.workspace.isTrusted && reports.get(doc.uri.toString());
    if(!value) {status.hide();return;}
    status.text=value.short;status.tooltip=value.details;status.show();
  }
  function stop(uri) {
    const key = uri.toString();
    const child = jobs.get(key);
    jobs.delete(key);
    if (child) child.kill();
    diagnostics.delete(uri);
    reports.delete(key);refreshStatus();
  }
  function check(doc, manual) {
    const report = msg => {output.appendLine(msg);if(manual)vscode.window.showWarningMessage('DocFlags: '+msg);};
    if (!supportedDocument(doc) || doc.isDirty) {
      if (manual) report('Open and save a local Markdown, reStructuredText or AsciiDoc file first.');
      return;
    }
    const folder = vscode.workspace.getWorkspaceFolder(doc.uri);
    if (!vscode.workspace.isTrusted || !folder || folder.uri.scheme !== 'file') {
      if (manual) report('Open a trusted local workspace folder first.');
      return;
    }
    stop(doc.uri);
    let args;
    try {
      const config=vscode.workspace.getConfiguration('docflags',doc.uri);
      args=cliArguments(folder.uri.fsPath,doc.uri.fsPath,Object.fromEntries(['catalog','presets','shellMode','strictOptions','promptedFences','quotedVariables'].map(k=>[k,config.get(k)])));
    } catch (e) { report(e.message); return; }
    const uri = doc.uri, key = uri.toString(), version = doc.version;
    function launch(detailed) {
    const request=detailed?['--coverage-diagnostics',...args]:args;
    const child = execFile('docflags', request,
      {shell: false, windowsHide: true, timeout: 10000, maxBuffer: 1024 * 1024},
      (err, stdout, stderr) => {
        if (jobs.get(key) !== child) return;
        jobs.delete(key);
        if (doc.version !== version || doc.isDirty || !vscode.workspace.isTrusted) return;
        if(detailed && unsupportedCoverage(err,stderr)) {launch(false);return;}
        try {
          const parsed=readReport(err,stdout,stderr);
          const values=[];
          for (const f of parsed.findings) {
            const index=safeLine(f,doc.lineCount);
            if(index===null)continue;
            const line=doc.lineAt(index);
            const span=codePointRange(line.text,f);
            const range=span ? new vscode.Range(index,span[0],index,span[1]) : line.range;
            const item=new vscode.Diagnostic(range,findingMessage(f),vscode.DiagnosticSeverity.Warning);
            item.source='DocFlags'; item.code=f.kind || 'unknown-cli-option'; values.push(item);
          }
          diagnostics.set(uri,values);
          reports.set(key,coverageText(parsed,doc.lineCount));refreshStatus();
          if(manual && values.length===0) vscode.window.setStatusBarMessage(parsed.matched===0?'DocFlags: no examples matched the selected catalog':'DocFlags: no findings in covered examples',4000);
        } catch(e) {report(err&&err.code==='ENOENT'?'Install the current DocFlags CLI and ensure it is on the extension host PATH.':e.message);}
      });
    jobs.set(key,child);
    }
    launch(true);
  }
  context.subscriptions.push(...require('./suggestions').registerSuggestions(vscode,output,execFile));
  context.subscriptions.push(diagnostics,output,status,{dispose:()=>{for(const child of jobs.values())child.kill();jobs.clear();}},
    vscode.commands.registerCommand('docflags.check',()=>check(vscode.window.activeTextEditor?.document,true)),
    vscode.commands.registerCommand('docflags.showCoverage',()=>{
      const doc=vscode.window.activeTextEditor?.document;
      const value=doc && !doc.isDirty && vscode.workspace.isTrusted && reports.get(doc.uri.toString());
      if(!value) {vscode.window.showWarningMessage('DocFlags: check the saved active document first.');return null;}
      output.appendLine(value.details);output.show(true);return value.details;
    }),
    vscode.window.onDidChangeActiveTextEditor(refreshStatus),
    vscode.workspace.onDidChangeConfiguration(event=>{
      if(event.affectsConfiguration('docflags')) {
        for(const doc of vscode.workspace.textDocuments) stop(doc.uri);
      }
    }),
    vscode.workspace.onDidSaveTextDocument(doc=>{if(vscode.workspace.getConfiguration('docflags',doc.uri).get('checkOnSave'))check(doc,false);}),
    vscode.workspace.onDidChangeTextDocument(event=>stop(event.document.uri)),
    vscode.workspace.onDidCloseTextDocument(doc=>stop(doc.uri)));
}
module.exports={activate,catalogPath,readFindings,readReport,cliArguments,codePointRange,safeLine,supportedDocument,findingMessage,coverageText,unsupportedCoverage};
