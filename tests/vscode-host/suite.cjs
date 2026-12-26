'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const vscode = require('vscode');
const mode = process.env.DOCFLAGS_TEST_MODE;
const logfile = process.env.DOCFLAGS_TEST_LOG;
const extensionId = 'kronossai.docflags';
const development = process.env.DOCFLAGS_TEST_DEVELOPMENT === '1';
const coverage = process.env.DOCFLAGS_TEST_COVERAGE === '1';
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
  if (extension) assert.equal(extension.packageJSON.version, process.env.DOCFLAGS_TEST_EXTENSION_VERSION || '0.1.0');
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
  if(process.env.DOCFLAGS_TEST_SUGGESTIONS==='1'){
    const manifest=vscode.Uri.joinPath(root,'package.json');
    await fs.writeFile(manifest.fsPath,JSON.stringify({packageManager:'pnpm@12.30.1',engines:{yarn:'4.19.0'}}));
    const prior=vscode.workspace.getConfiguration('docflags',root).get('presets');
    const details=await vscode.commands.executeCommand('docflags.suggestPresets');
    assert.match(details,/Suggested: pnpm-12.30.1 \(105 command prefixes\)/);
    assert.match(details,/yarn: Constraint only/);
    assert.deepEqual(vscode.workspace.getConfiguration('docflags',root).get('presets'),prior);
    const calls=(await fs.readFile(logfile,'utf8')).trim().split('\n').map(JSON.parse);
    assert(calls.some(row=>row.phase==='start'&&JSON.stringify(row.argv)===JSON.stringify(['suggest-presets','--root',root.fsPath,'--format','json'])));
  }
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
  const expected=development?['--workspace-root',root.fsPath,'--format','json','--catalog',path.join(root.fsPath,'cli-help.json'),'--shell-mode','structured','--',uri.fsPath]:
    ['--catalog',path.join(root.fsPath,'cli-help.json'),'--format','json','--',uri.fsPath];
  assert.deepEqual(lines.find(row=>row.phase==='start' && row.argv.at(-1)===uri.fsPath).argv,coverage?['--coverage-diagnostics',...expected]:expected);
  if(coverage){
    const sample=vscode.Uri.joinPath(root,'coverage.md');
    await fs.writeFile(sample.fsPath,'```bash\ngh pr list --state open\ngh pr list $UNKNOWN\ncat secret-value\n```\n');
    await vscode.workspace.getConfiguration('docflags',sample).update('presets',['gh-2.108.0','helm-3.17.3'],vscode.ConfigurationTarget.Workspace);
    const editor=await vscode.window.showTextDocument(await vscode.workspace.openTextDocument(sample));
    await vscode.commands.executeCommand('docflags.check');
    await until(async()=>{const rows=(await fs.readFile(logfile,'utf8')).trim().split('\n').map(JSON.parse);return rows.some(row=>row.phase==='finish'&&row.argv.at(-1)===sample.fsPath);},'coverage run never finished');
    await sleep(300);
    const details=await vscode.commands.executeCommand('docflags.showCoverage');
    assert.match(details,/Checked 1\/3 emitted records/);
    assert.match(details,/unresolved expansion: 1 \(line 3\)/);
    assert.match(details,/uncatalogued executable: 1 \(line 4\)/);
    assert.match(details,/gh-2.108.0: 1 matched; 0 finding/);
    assert.match(details,/helm-3.17.3: 0 matched.*not validated/);
    assert.doesNotMatch(details,/secret-value/);
    assert.equal(vscode.languages.getDiagnostics(sample).filter(x=>x.source==='DocFlags').length,0);
    await vscode.window.showTextDocument(editor.document);
    await editor.edit(builder=>builder.insert(new vscode.Position(0,0),'# changed\n'));
    assert.equal(await vscode.commands.executeCommand('docflags.showCoverage'),null);
  }
  if(development){
    await vscode.workspace.getConfiguration('docflags',uri).update('presets',['gh-2.108.0'],vscode.ConfigurationTarget.Workspace);
    const precise=vscode.Uri.joinPath(root,'precise.md');
    await vscode.window.showTextDocument(await vscode.workspace.openTextDocument(precise));
    await vscode.commands.executeCommand('docflags.check');
    const found=await until(()=>{const results=vscode.languages.getDiagnostics(precise).filter(x=>x.source==='DocFlags');return results.length && results;},'no precise diagnostic');
    assert.equal(found.length,1);assert.equal(found[0].range.start.line,2);assert.equal(found[0].range.start.character,2);
    assert.equal(found[0].range.end.character,13);
  }
  if (process.env.DOCFLAGS_TEST_USAGE==='1') {
    const usage=vscode.Uri.joinPath(root,'usage.md');
    await fs.writeFile(usage.fsPath,'```bash\ngh pr list [--reviewers]\n```\n');
    await vscode.workspace.getConfiguration('docflags',usage).update('shellMode','usage',vscode.ConfigurationTarget.Workspace);
    await vscode.window.showTextDocument(await vscode.workspace.openTextDocument(usage));
    await vscode.commands.executeCommand('docflags.check');
    const findings=await until(()=>{const results=vscode.languages.getDiagnostics(usage).filter(x=>x.source==='DocFlags');return results.length && results;},'no usage diagnostic');
    assert.equal(findings.length,1);
    assert.equal(findings[0].range.start.line,1);
    assert.equal(findings[0].range.start.character,12);
    assert.match(findings[0].message,/--reviewers/);
    const rows=(await fs.readFile(logfile,'utf8')).trim().split('\n').map(JSON.parse);
    const run=rows.find(row=>row.phase==='start' && row.argv.at(-1)===usage.fsPath);
    assert.equal(run.argv[run.argv.indexOf('--shell-mode')+1],'usage');
  }
  if(process.env.DOCFLAGS_TEST_TARGETS==='1'){
    const sample=vscode.Uri.joinPath(root,'targets.md');
    await fs.writeFile(sample.fsPath,'<!-- docflags:target gh=2.108.0 -->\n```sh\ngh pr list --reviewers\n```\n<!-- docflags:target gh=2.46.0 -->\n```sh\ngh pr list --docflags-absent\n```\n```sh\nkubectl get pods\n```\n');
    const config=vscode.workspace.getConfiguration('docflags',sample);
    await config.update('shellMode','structured',vscode.ConfigurationTarget.Workspace);
    await config.update('documentTargets',true,vscode.ConfigurationTarget.Workspace);
    await vscode.window.showTextDocument(await vscode.workspace.openTextDocument(sample));
    await vscode.commands.executeCommand('docflags.check');
    const found=await until(()=>{const rows=vscode.languages.getDiagnostics(sample).filter(x=>x.source==='DocFlags');return rows.length===2&&rows;},'no two explicit-target diagnostics');
    assert.match(found[0].message,/^\[gh-2.108.0\]/);assert.match(found[1].message,/^\[gh-2.46.0\]/);
    assert.equal(found[0].range.start.line,2);assert.equal(found[1].range.start.line,6);
    const details=await vscode.commands.executeCommand('docflags.showCoverage');
    assert.match(details,/checked 2\/3 emitted records/);assert.match(details,/1 recognized but unchecked/);assert.match(details,/Review required:/);
    const rows=(await fs.readFile(logfile,'utf8')).trim().split('\n').map(JSON.parse);
    assert.deepEqual(rows.find(row=>row.phase==='start'&&row.argv.at(-1)===sample.fsPath).argv,['audit-targets','--root',root.fsPath,'--format','json','--require-targets','--',sample.fsPath]);
    assert.equal(rows.find(row=>row.phase==='finish'&&row.argv.at(-1)===sample.fsPath).exit,2);
    await config.update('documentTargets',false,vscode.ConfigurationTarget.Workspace);
  }
  assert.equal(lines.find(row=>row.phase==='finish' && row.argv.at(-1)===uri.fsPath).exit,1);
  assert.equal(lines.find(row=>row.phase==='finish' && row.argv.at(-1)===clean.fsPath).exit,0);
  await assert.rejects(fs.access(path.join(root.fsPath,'MARKDOWN_INJECTION_SENTINEL')), {code:'ENOENT'});
  await fs.writeFile(process.env.DOCFLAGS_TEST_RESULT, 'PASS trusted workspace: exact invalid diagnostic, clean subprocess and argv preservation\n');
}
module.exports={run};
