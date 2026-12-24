'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {execFile}=require('node:child_process');
const {parseSuggestions,suggestionText,mergeSelections,registerSuggestions}=require('./suggestions');

function report(){
  return {schema:'docflags-preset-suggestions/v1',definition:'not runtime',
    suggested_presets:['pnpm-12.30.1'],configured_presets:['pnpm-11.25.0'],
    sources:[{file:'package.json',status:'read',declarations:2},{file:'.docflags.json',status:'read',declarations:0}],
    tools:[{family:'pnpm',status:'exact-declaration',declared_versions:['12.30.1'],
      suggested_preset:'pnpm-12.30.1',command_count:105,configured_presets:['pnpm-11.25.0'],
      configured_version_mismatch:true,available_presets:['pnpm-11.25.0','pnpm-12.30.1'],
      evidence:[{family:'pnpm',file:'package.json',field:'packageManager',kind:'pin',version:'12.30.1'}]},
      {family:'yarn',status:'constraint-only',declared_versions:[],suggested_preset:null,configured_presets:[],
        available_presets:['yarn-4.19.0'],evidence:[{family:'yarn',file:'package.json',field:'engines.yarn',kind:'constraint',version:'4.19.0'}]}]};
}

test('schema validates suggestions, version evidence and safe rendering',()=>{
  const data=report();let parsed=parseSuggestions(JSON.stringify(data));
  assert.deepEqual(parsed.suggested,['pnpm-12.30.1']);
  const text=suggestionText(parsed);
  assert.match(text,/Suggested: pnpm-12.30.1 \(105 command prefixes\)/);
  assert.match(text,/yarn: Constraint only/);assert.match(text,/Project .docflags.json: pnpm-11.25.0/);
  data.tools[0].evidence[0].field='malicious\ncommand';
  assert.throws(()=>parseSuggestions(JSON.stringify(data)),/Invalid/);
  const mismatch=report();mismatch.suggested_presets.push('yarn-4.19.0');
  assert.throws(()=>parseSuggestions(JSON.stringify(mismatch)),/Invalid/);
  const wrongVersion=report();wrongVersion.tools[0].declared_versions=['12.30.2'];
  assert.throws(()=>parseSuggestions(JSON.stringify(wrongVersion)),/Invalid/);
  const arbitrary=report();arbitrary.sources[0].file='../../private';
  assert.throws(()=>parseSuggestions(JSON.stringify(arbitrary)),/Invalid/);
});

test('same-family presets replace only explicitly selected versions',()=>{
  assert.deepEqual(mergeSelections(['pnpm-11.25.0','gh-2.108.0'],['pnpm-12.30.1']),
    ['gh-2.108.0','pnpm-12.30.1']);
  assert.throws(()=>mergeSelections(['gh-2.46.0','gh-2.108.0'],['pnpm-12.30.1']),/multiple versions/);
  assert.throws(()=>mergeSelections([],['pnpm-11.25.0','pnpm-12.30.1']),/Invalid/);
  assert.throws(()=>mergeSelections(['bad;command'],['pnpm-12.30.1']),/Invalid/);
});

function harness(root,{fake=false,confirm=false,choose=true,changeOnConfirm=false,changeEvidence=false}={}){
  const folder={name:'project',uri:{scheme:'file',fsPath:root,toString:()=>root}};
  const commands=new Map(),outputs=[],warnings=[],updates=[],calls=[];
  let presets=['pnpm-11.25.0','gh-2.108.0'];
  const vscode={ConfigurationTarget:{WorkspaceFolder:3},workspace:{
    isTrusted:true,workspaceFolders:[folder],getWorkspaceFolder:()=>folder,
    getConfiguration:()=>({get:()=>[...presets],update:async(key,next,target)=>{updates.push({key,next,target});presets=next;}})
  },window:{activeTextEditor:{document:{uri:folder.uri}},
    showQuickPick:async(items,opts)=>choose?items.filter(x=>x.preset==='pnpm-12.30.1'):undefined,
    showWarningMessage:async(message,options)=>{
      warnings.push({message,options});
      if(options?.modal&&changeOnConfirm)presets=['gh-2.46.0'];
      return options?.modal&&confirm?'Apply presets':undefined;
    },showInformationMessage:async()=>{}},
    commands:{registerCommand:(id,callback)=>{commands.set(id,callback);return {dispose(){}};}}};
  const output={appendLine:m=>outputs.push(m),show(){}};
  function invoke(file,args,options,callback){
    calls.push({file,args,options});
    assert.equal(file,'docflags');assert.equal(options.shell,false);
    assert.deepEqual(args,['suggest-presets','--root',root,'--format','json']);
    if(fake){
      const data=report();
      if(changeEvidence&&calls.length===2){
        data.tools[0].evidence[0].field='volta.pnpm';
      }
      setImmediate(()=>callback(null,JSON.stringify(data),''));
      return {kill(){}};
    }
    const engine=process.env.DOCFLAGS_TEST_LEGACY_ENGINE||path.resolve(__dirname,'../../docflags.py');
    return execFile('python3',[engine,...args],options,callback);
  }
  const subscriptions=registerSuggestions(vscode,output,invoke);
  return {vscode,commands,outputs,warnings,updates,calls,subscriptions};
}

test('actual CLI suggestion command is read-only and old CLI remains usable',{skip:process.platform==='win32'},async()=>{
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'docflags-suggest-;'));
  try{
    fs.writeFileSync(path.join(root,'package.json'),JSON.stringify({packageManager:'pnpm@12.30.1',engines:{yarn:'4.19.0'},scripts:{install:'touch sentinel'}}));
    const h=harness(root);
    const result=await h.commands.get('docflags.suggestPresets')();
    if(process.env.DOCFLAGS_TEST_LEGACY_ENGINE){
      assert.equal(result,null);assert(h.warnings.some(x=>x.message.includes('requires DocFlags CLI 1.5.0')));
    }else{
      assert.match(result,/Suggested: pnpm-12.30.1/);assert.match(result,/yarn: Constraint only/);
    }
    assert.equal(h.updates.length,0);assert(!fs.existsSync(path.join(root,'sentinel')));
    assert.equal(h.calls.length,1);
    h.vscode.workspace.isTrusted=false;
    await h.commands.get('docflags.suggestPresets')();
    assert.equal(h.calls.length,1);
    h.subscriptions.forEach(s=>s.dispose());
  }finally{fs.rmSync(root,{recursive:true,force:true});}
});

test('application requires explicit selection and modal confirmation',async()=>{
  const root=path.resolve('workspace');
  for(const opts of [{choose:false},{confirm:false}]){
    const h=harness(root,{fake:true,...opts});
    await h.commands.get('docflags.applySuggestedPresets')();
    assert.equal(h.updates.length,0);assert.equal(h.calls.length,1);
  }
  const h=harness(root,{fake:true,confirm:true});
  await h.commands.get('docflags.applySuggestedPresets')();
  assert.equal(h.calls.length,2);
  assert.deepEqual(h.updates,[{key:'presets',next:['gh-2.108.0','pnpm-12.30.1'],target:3}]);
  assert.match(h.warnings[0].options.detail,/Current: pnpm-11.25.0, gh-2.108.0/);
  assert.match(h.warnings[0].options.detail,/project .docflags.json is not changed/);
});

test('changed settings or evidence abort a confirmed stale application',async()=>{
  for(const opts of [{changeOnConfirm:true},{changeEvidence:true}]){
    const h=harness(path.resolve('workspace'),{fake:true,confirm:true,...opts});
    await h.commands.get('docflags.applySuggestedPresets')();
    assert.equal(h.updates.length,0);assert.equal(h.calls.length,2);
    assert(h.warnings.some(x=>x.message.includes('changed. Review suggestions again')));
  }
});

test('multi-root inspection chooses explicitly selected local folder and never inspects remote roots',async()=>{
  const make=(name,scheme='file')=>({name,uri:{scheme,fsPath:path.resolve(name),toString:()=>scheme+':'+name}});
  const folders=[make('first'),make('second'),make('remote','vscode-remote')];
  let callback, invocation;
  const vscode={workspace:{isTrusted:true,workspaceFolders:folders,getWorkspaceFolder:()=>undefined},
    window:{activeTextEditor:undefined,showQuickPick:async(items)=>{
      assert.deepEqual(items.map(i=>i.label),['first','second']);return items[1];
    },showWarningMessage:m=>assert.fail(m)},
    commands:{registerCommand:(id,fn)=>{if(id==='docflags.suggestPresets')callback=fn;return {dispose(){}};}}};
  const dispose=registerSuggestions(vscode,{appendLine(){},show(){}},(file,args,opts,done)=>{
    invocation=args;setImmediate(()=>done(null,JSON.stringify(report()),''));return {kill(){}};
  });
  assert.match(await callback(),/pnpm-12.30.1/);
  assert.deepEqual(invocation,['suggest-presets','--root',folders[1].uri.fsPath,'--format','json']);
  dispose.forEach(s=>s.dispose());
});
