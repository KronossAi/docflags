'use strict';
const test=require('node:test');const assert=require('node:assert/strict');const fs=require('node:fs');const os=require('node:os');const path=require('node:path');const Module=require('node:module');
const {activate}=require('./extension');
const delay=ms=>new Promise(r=>setTimeout(r,ms));

test('activation, actual CLI subprocess and exact diagnostics in trusted mock workspace', {skip:process.platform==='win32'}, async()=>{
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'docflags-ext-test-'));let oldPath=process.env.PATH;const oldLoad=Module._load;
  try{
    const bin=path.join(root,'bin');fs.mkdirSync(bin);const engine=path.resolve(__dirname,'../../docflags.py');
    const shim=path.join(bin,'docflags');fs.writeFileSync(shim,'#!/bin/sh\nexec python3 '+JSON.stringify(engine)+' "$@"\n');fs.chmodSync(shim,0o755);process.env.PATH=bin+path.delimiter+oldPath;
    const name='example;touch sentinel;.md';const file=path.join(root,name);const content='```bash\ngh pr list \\\n  --reviewers\n```\n';fs.writeFileSync(file,content);
    const lines=content.split('\n');const uri={scheme:'file',fsPath:file,toString:()=>file};
    const doc={languageId:'markdown',uri,isDirty:false,version:1,lineCount:lines.length,lineAt:i=>({text:lines[i],range:{start:{line:i,character:0},end:{line:i,character:lines[i].length}}})};
    const settings={presets:['gh-2.108.0'],shellMode:'structured',catalog:'cli-help.json'};let run;const diagnostics=new Map();const messages=[];
    class Range{constructor(a,b,c,d){this.start={line:a,character:b};this.end={line:c,character:d};}}
    class Diagnostic{constructor(range,message,severity){Object.assign(this,{range,message,severity});}}
    const disposable=()=>({dispose(){}});
    const vscode={Range,Diagnostic,DiagnosticSeverity:{Warning:1},languages:{createDiagnosticCollection:()=>({set:(u,v)=>diagnostics.set(u.toString(),v),delete:u=>diagnostics.delete(u.toString()),dispose(){}})},window:{activeTextEditor:{document:doc},createOutputChannel:()=>({appendLine:m=>messages.push(m),dispose(){}}),showWarningMessage:m=>messages.push(m),setStatusBarMessage:m=>messages.push(m)},workspace:{isTrusted:true,getWorkspaceFolder:()=>({uri:{scheme:'file',fsPath:root}}),getConfiguration:()=>({get:k=>settings[k]}),onDidSaveTextDocument:disposable,onDidChangeTextDocument:disposable,onDidCloseTextDocument:disposable},commands:{registerCommand:(id,callback)=>{run=callback;return disposable();}}};
    Module._load=(name,...args)=>name==='vscode'?vscode:oldLoad(name,...args);const context={subscriptions:[]};activate(context);Module._load=oldLoad;
    run();let found;for(let i=0;i<100;i++){found=diagnostics.get(file);if(found)break;await delay(30);}
    assert(found, messages.join('\n')||'no diagnostics');assert.equal(found.length,1);assert.equal(found[0].range.start.line,2);assert.equal(found[0].range.start.character,2);assert.equal(found[0].range.end.character,13);assert.match(found[0].message,/--reviewers/);assert(!fs.existsSync(path.join(root,'sentinel')));
    // Restricted workspace must not invoke the subprocess, even manually.
    diagnostics.clear();vscode.workspace.isTrusted=false;run();await delay(100);assert.equal(diagnostics.size,0);assert(messages.some(x=>x.includes('trusted local workspace')));
    context.subscriptions.forEach(s=>s.dispose?.());
  }finally{Module._load=oldLoad;process.env.PATH=oldPath;fs.rmSync(root,{recursive:true,force:true});}
});
