'use strict';
const test=require('node:test');const assert=require('node:assert/strict');const fs=require('node:fs');const os=require('node:os');const path=require('node:path');const Module=require('node:module');
const {activate}=require('./extension');
const delay=ms=>new Promise(r=>setTimeout(r,ms));

test('activation, actual CLI subprocess and exact diagnostics in trusted mock workspace', {skip:process.platform==='win32'}, async()=>{
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'docflags-ext-test-'));let oldPath=process.env.PATH;const oldLoad=Module._load;
  try{
    const bin=path.join(root,'bin');fs.mkdirSync(bin);const engine=process.env.DOCFLAGS_TEST_LEGACY_ENGINE || path.resolve(__dirname,'../../docflags.py');
    const shim=path.join(bin,'docflags');fs.writeFileSync(shim,'#!/bin/sh\nexec python3 '+JSON.stringify(engine)+' "$@"\n');fs.chmodSync(shim,0o755);process.env.PATH=bin+path.delimiter+oldPath;
    const name='example;touch sentinel;.md';const file=path.join(root,name);const content='```bash\ngh pr list \\\n  --reviewers\n```\n';fs.writeFileSync(file,content);
    const lines=content.split('\n');const uri={scheme:'file',fsPath:file,toString:()=>file};
    const doc={languageId:'markdown',uri,isDirty:false,version:1,lineCount:lines.length,lineAt:i=>({text:lines[i],range:{start:{line:i,character:0},end:{line:i,character:lines[i].length}}})};
    const settings={presets:['gh-2.108.0'],shellMode:'structured',catalog:'cli-help.json'};const commands=new Map();let changed,configurationChanged;const diagnostics=new Map();const messages=[];
    class Range{constructor(a,b,c,d){this.start={line:a,character:b};this.end={line:c,character:d};}}
    class Diagnostic{constructor(range,message,severity){Object.assign(this,{range,message,severity});}}
    const disposable=()=>({dispose(){}});
    const status={text:'',tooltip:'',visible:false,show(){this.visible=true;},hide(){this.visible=false;},dispose(){}};
    const vscode={Range,Diagnostic,StatusBarAlignment:{Right:2},DiagnosticSeverity:{Warning:1},languages:{createDiagnosticCollection:()=>({set:(u,v)=>diagnostics.set(u.toString(),v),delete:u=>diagnostics.delete(u.toString()),dispose(){}})},window:{activeTextEditor:{document:doc},createStatusBarItem:()=>status,onDidChangeActiveTextEditor:disposable,createOutputChannel:()=>({appendLine:m=>messages.push(m),show(){},dispose(){}}),showWarningMessage:m=>messages.push(m),setStatusBarMessage:m=>messages.push(m)},workspace:{isTrusted:true,getWorkspaceFolder:()=>({uri:{scheme:'file',fsPath:root}}),getConfiguration:()=>({get:k=>settings[k]}),onDidSaveTextDocument:disposable,textDocuments:[doc],onDidChangeConfiguration:cb=>{configurationChanged=cb;return disposable();},onDidChangeTextDocument:cb=>{changed=cb;return disposable();},onDidCloseTextDocument:disposable},commands:{registerCommand:(id,callback)=>{commands.set(id,callback);return disposable();}}};
    Module._load=(name,...args)=>name==='vscode'?vscode:oldLoad(name,...args);const context={subscriptions:[]};activate(context);Module._load=oldLoad;
    const run=commands.get('docflags.check');const showCoverage=commands.get('docflags.showCoverage');
    run();let found;for(let i=0;i<100;i++){found=diagnostics.get(file);if(found)break;await delay(30);}
    assert(found, messages.join('\n')||'no diagnostics');assert.equal(found.length,1);assert.equal(found[0].range.start.line,2);assert.equal(found[0].range.start.character,2);assert.equal(found[0].range.end.character,13);assert.match(found[0].message,/--reviewers/);assert(!fs.existsSync(path.join(root,'sentinel')));
    assert.equal(status.visible,true);
    if(process.env.DOCFLAGS_TEST_LEGACY_ENGINE){
      assert.equal(status.text,'DocFlags: 1 matched');assert.match(showCoverage(),/requires DocFlags CLI 1.5.0/);
    }else{
      assert.equal(status.text,'DocFlags: 1/1 checked');assert.match(showCoverage(),/unknown option: 1 \(line 2\)/);
    }
    changed({document:doc});assert.equal(status.visible,false);assert.equal(showCoverage(),null);
    run();for(let i=0;i<100&&!status.visible;i++)await delay(30);
    assert.equal(status.visible,true);configurationChanged({affectsConfiguration:()=>true});assert.equal(status.visible,false);
    settings.documentTargets=true;configurationChanged({affectsConfiguration:()=>true});
    const targetContent='<!-- docflags:target gh=2.108.0 -->\n```sh\ngh pr list --reviewers\n```\n<!-- docflags:target gh=2.46.0 -->\n```sh\ngh pr list --docflags-absent\n```\n```sh\nkubectl get pods\n```\n';
    fs.writeFileSync(file,targetContent);lines.splice(0,lines.length,...targetContent.split('\n'));doc.lineCount=lines.length;doc.version++;
    messages.length=0;run();
    if(process.env.DOCFLAGS_TEST_LEGACY_ENGINE){
      for(let i=0;i<100&&!messages.some(x=>x.includes('audit-targets support'));i++)await delay(30);
      assert(messages.some(x=>x.includes('audit-targets support')));assert.equal(diagnostics.has(file),false);assert.equal(status.visible,false);
    }else{
      for(let i=0;i<100&&!status.visible;i++)await delay(30);
      assert.equal(status.text,'DocFlags targets: 2/3 checked (review required)');assert.equal(diagnostics.get(file).length,2);
      assert.match(diagnostics.get(file)[0].message,/^\[gh-2.108.0\]/);assert.match(diagnostics.get(file)[1].message,/^\[gh-2.46.0\]/);
      assert.match(showCoverage(),/1 recognized but unchecked/);assert.match(showCoverage(),/no document target: 1 \(line 10\)/);
    }
    // Restricted workspace must not invoke the subprocess, even manually.
    diagnostics.clear();vscode.workspace.isTrusted=false;run();await delay(100);assert.equal(diagnostics.size,0);assert(messages.some(x=>x.includes('trusted local workspace')));
    context.subscriptions.forEach(s=>s.dispose?.());
  }finally{Module._load=oldLoad;process.env.PATH=oldPath;fs.rmSync(root,{recursive:true,force:true});}
});
