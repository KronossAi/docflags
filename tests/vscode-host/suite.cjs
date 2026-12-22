'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const vscode = require('vscode');
const mode = process.env.DOCFLAGS_TEST_MODE;
const logfile = process.env.DOCFLAGS_TEST_LOG;
const extensionId = 'kronossai.docflags';
const sleep = n => new Promise(resolve => setTimeout(resolve, n));

async function until(fn, msg) {
  for (let i=0; i<160; i++) {
    const value = await fn();
    if (value) return value;
    await sleep(100);
  }
  throw Error(msg);
}
async function run() {
  const root = vscode.workspace.workspaceFolders[0].uri;
  const extension = vscode.extensions.getExtension(extensionId);
  // VS Code can omit disabled extensions from the restricted host's API.
  if (mode === 'trusted') assert(extension, 'installed VSIX not found');
  if (extension) assert.equal(extension.packageJSON.version, '0.1.0');
  assert.equal(vscode.workspace.isTrusted, mode === 'trusted');
  const flagFile = 'known;touch MARKDOWN_INJECTION_SENTINEL;.md';
  const uri = vscode.Uri.joinPath(root, flagFile);
  await vscode.window.showTextDocument(await vscode.workspace.openTextDocument(uri));

  if (mode === 'untrusted') {
    await sleep(800);
    assert(!extension || !extension.isActive);
    await assert.rejects(fs.access(logfile), {code: 'ENOENT'});
    await fs.writeFile(process.env.DOCFLAGS_TEST_RESULT, 'PASS restricted workspace: no activation or subprocess\n');
    return;
  }
  await extension.activate();
  await vscode.commands.executeCommand('docflags.check');
  const warnings = await until(() => {
    const values = vscode.languages.getDiagnostics(uri).filter(x=>x.source==='DocFlags');
    return values.length && values;
  }, 'no known-invalid diagnostic');
  assert.equal(warnings.length,1);
  assert.equal(warnings[0].range.start.line,1);
  assert.equal(warnings[0].severity,vscode.DiagnosticSeverity.Warning);
  assert.match(warnings[0].message,/Unknown CLI option --no-parents; possible fix: --parents=false/);

  const clean = vscode.Uri.joinPath(root,'clean.md');
  await vscode.window.showTextDocument(await vscode.workspace.openTextDocument(clean));
  await vscode.commands.executeCommand('docflags.check');
  const lines = await until(async () => {
    const rows = (await fs.readFile(logfile,'utf8')).trim().split('\n').map(JSON.parse);
    return rows.some(row=>row.phase==='finish' && row.argv.at(-1)===clean.fsPath) && rows;
  }, 'clean run never completed');
  await sleep(300);
  assert.equal(vscode.languages.getDiagnostics(clean).filter(x=>x.source==='DocFlags').length,0);
  assert.deepEqual(lines.find(row=>row.phase==='start' && row.argv.at(-1)===uri.fsPath).argv,
    ['--catalog',path.join(root.fsPath,'cli-help.json'),'--format','json','--',uri.fsPath]);
  assert.equal(lines.find(row=>row.phase==='finish' && row.argv.at(-1)===uri.fsPath).exit,1);
  assert.equal(lines.find(row=>row.phase==='finish' && row.argv.at(-1)===clean.fsPath).exit,0);
  await assert.rejects(fs.access(path.join(root.fsPath,'MARKDOWN_INJECTION_SENTINEL')), {code:'ENOENT'});
  await fs.writeFile(process.env.DOCFLAGS_TEST_RESULT, 'PASS trusted workspace: exact invalid diagnostic, clean subprocess and argv preservation\n');
}
module.exports={run};
