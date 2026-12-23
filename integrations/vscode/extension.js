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
  return {matched: Number.isSafeInteger(parsed.matched_examples) && parsed.matched_examples >= 0 ? parsed.matched_examples : null,
    findings: parsed.findings.filter(f => f && Number.isSafeInteger(f.line) && f.line > 0 && typeof f.flag === 'string')};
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
    f.kind==='unknown-short-option'?'Short option absent from captured help: '+f.flag:'Unknown CLI option '+f.flag;
  if(typeof f.suggestion==='string') message+='; possible fix: '+f.suggestion;
  if(typeof f.guidance==='string') message+='; '+f.guidance+(typeof f.reference==='string'?' Reference: '+f.reference:'');
  return message;
}

function activate(context) {
  const vscode = require('vscode');
  const diagnostics = vscode.languages.createDiagnosticCollection('docflags');
  const output = vscode.window.createOutputChannel('DocFlags');
  const jobs = new Map();
  function stop(uri) {
    const key = uri.toString();
    const child = jobs.get(key);
    jobs.delete(key);
    if (child) child.kill();
    diagnostics.delete(uri);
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
    const child = execFile('docflags', args,
      {shell: false, windowsHide: true, timeout: 10000, maxBuffer: 1024 * 1024},
      (err, stdout, stderr) => {
        if (jobs.get(key) !== child) return;
        jobs.delete(key);
        if (doc.version !== version) return;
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
          if(manual && values.length===0) vscode.window.setStatusBarMessage(parsed.matched===0?'DocFlags: no examples matched the selected catalog':'DocFlags: no findings in covered examples',4000);
        } catch(e) {report(err&&err.code==='ENOENT'?'Install the current DocFlags CLI and ensure it is on the extension host PATH.':e.message);}
      });
    jobs.set(key,child);
  }
  context.subscriptions.push(diagnostics,output,{dispose:()=>{for(const child of jobs.values())child.kill();jobs.clear();}},
    vscode.commands.registerCommand('docflags.check',()=>check(vscode.window.activeTextEditor?.document,true)),
    vscode.workspace.onDidSaveTextDocument(doc=>{if(vscode.workspace.getConfiguration('docflags',doc.uri).get('checkOnSave'))check(doc,false);}),
    vscode.workspace.onDidChangeTextDocument(event=>stop(event.document.uri)),
    vscode.workspace.onDidCloseTextDocument(doc=>stop(doc.uri)));
}
module.exports={activate,catalogPath,readFindings,readReport,cliArguments,codePointRange,safeLine,supportedDocument,findingMessage};
