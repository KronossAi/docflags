'use strict';
const path = require('node:path');
const {execFile} = require('node:child_process');

function catalogPath(root, configured) {
  if (!configured || path.isAbsolute(configured)) throw Error('Use a workspace-relative catalog path.');
  const absolute = path.resolve(root, configured);
  const relative = path.relative(root, absolute);
  if (!relative || relative === '..' || relative.startsWith('..' + path.sep) || path.isAbsolute(relative)) {
    throw Error('The catalog must be inside the workspace folder.');
  }
  return absolute;
}

function readFindings(err, stdout, stderr) {
  if (err && err.code !== 1) throw Error((stderr.trim() || err.message).slice(0, 400));
  const parsed = JSON.parse(stdout);
  if (!Array.isArray(parsed.findings)) throw Error('Invalid DocFlags output.');
  return parsed.findings.filter(f => Number.isSafeInteger(f.line) && f.line > 0 && typeof f.flag === 'string');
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
    const report = msg => {
      output.appendLine(msg);
      if (manual) vscode.window.showWarningMessage('DocFlags: ' + msg);
    };
    if (!doc || doc.languageId !== 'markdown' || doc.uri.scheme !== 'file' || doc.isDirty) {
      if (manual) report('Open and save a local Markdown file first.');
      return;
    }
    const folder = vscode.workspace.getWorkspaceFolder(doc.uri);
    if (!vscode.workspace.isTrusted || !folder || folder.uri.scheme !== 'file') {
      if (manual) report('Open a trusted local workspace folder first.');
      return;
    }
    stop(doc.uri);
    const root = folder.uri.fsPath;
    let catalog;
    try {
      catalog = catalogPath(root, vscode.workspace.getConfiguration('docflags', doc.uri).get('catalog'));
    } catch (e) { report(e.message); return; }
    const uri = doc.uri, key = uri.toString(), version = doc.version;
    const child = execFile('docflags', ['--catalog', catalog, '--format', 'json', '--', uri.fsPath],
      {shell: false, windowsHide: true, timeout: 10000, maxBuffer: 1024 * 1024},
      (err, stdout, stderr) => {
        if (jobs.get(key) !== child) return;
        jobs.delete(key);
        if (doc.version !== version) return;
        try {
          const values = readFindings(err, stdout, stderr).filter(f => f.line <= doc.lineCount).map(f => {
            const message = 'Unknown CLI option ' + f.flag + (typeof f.suggestion === 'string' ? '; possible fix: ' + f.suggestion : '');
            const item = new vscode.Diagnostic(doc.lineAt(f.line - 1).range, message, vscode.DiagnosticSeverity.Warning);
            item.source = 'DocFlags';
            return item;
          });
          diagnostics.set(uri, values);
          if (manual && values.length === 0) vscode.window.setStatusBarMessage('DocFlags: no unknown options found in covered examples', 4000);
        } catch (e) {
          report(err && err.code === 'ENOENT' ? 'Install DocFlags and make sure its executable is on the extension host PATH.' : e.message);
        }
      });
    jobs.set(key, child);
  }
  context.subscriptions.push(diagnostics, output, {dispose: () => {for (const child of jobs.values()) child.kill(); jobs.clear();}},
    vscode.commands.registerCommand('docflags.check', () => check(vscode.window.activeTextEditor?.document, true)),
    vscode.workspace.onDidSaveTextDocument(doc => {
      if (vscode.workspace.getConfiguration('docflags', doc.uri).get('checkOnSave')) check(doc, false);
    }),
    vscode.workspace.onDidChangeTextDocument(event => stop(event.document.uri)),
    vscode.workspace.onDidCloseTextDocument(doc => stop(doc.uri)));
}

module.exports = {activate, catalogPath, readFindings};
