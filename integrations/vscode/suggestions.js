'use strict';

// Parse only the bounded, versioned schema. Never display raw CLI output or
// turn arbitrary strings from project metadata into settings.
const FILES=new Set(['package.json','.tool-versions','.terraform-version','.go-version','go.mod',
  'requirements.txt','requirements-dev.txt','requirements-ci.txt','.docflags.json']);
const SOURCE_STATES=new Set(['read','skipped-symlink','skipped-invalid-or-unreadable']);
const STATES=new Set(['exact-declaration','conflicting-versions','constraint-only','unresolved-version','catalog-unavailable']);
const KINDS=new Set(['pin','constraint','minimum','dependency-pin','preferred-toolchain']);
const obj=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
const safeFamily=x=>typeof x==='string'&&/^[a-z][a-z0-9-]{0,40}$/.test(x);
const safeVersion=x=>typeof x==='string'&&/^(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){1,2}$/.test(x);
const safePreset=x=>typeof x==='string'&&x.length<=80&&/^[a-z][a-z0-9-]*-[0-9]+(?:\.[0-9]+){1,2}$/.test(x);
const familyOf=x=>x.slice(0,x.lastIndexOf('-'));
const count=x=>Number.isSafeInteger(x)&&x>=0;
const unique=(items,limit,pred)=>Array.isArray(items)&&items.length<=limit&&items.every(pred)&&new Set(items).size===items.length;
function invalid(){throw Error('Invalid DocFlags preset suggestion report.');}
function parseSuggestions(stdout){
  const report=JSON.parse(stdout);
  if(!obj(report)||report.schema!=='docflags-preset-suggestions/v1'||
     !unique(report.suggested_presets,40,safePreset)||!unique(report.configured_presets,128,safePreset)||
     !Array.isArray(report.sources)||report.sources.length>FILES.size||
     !Array.isArray(report.tools)||report.tools.length>40)invalid();
  const sources=report.sources.map(s=>{
    if(!obj(s)||!FILES.has(s.file)||!SOURCE_STATES.has(s.status)||
       (s.status==='read'&&(!count(s.declarations)||s.declarations>128)))invalid();
    return {file:s.file,status:s.status,...(s.status==='read'?{declarations:s.declarations}:{})};
  });
  const readFiles=new Set(sources.filter(x=>x.status==='read').map(x=>x.file));
  if(new Set(sources.map(x=>x.file)).size!==sources.length)invalid();
  let total=0;
  const tools=report.tools.map(t=>{
    if(!obj(t)||!safeFamily(t.family)||!STATES.has(t.status)||
       !unique(t.declared_versions,1024,safeVersion)||
       !unique(t.available_presets,40,p=>safePreset(p)&&familyOf(p)===t.family)||
       !unique(t.configured_presets,128,p=>safePreset(p)&&familyOf(p)===t.family)||
       !Array.isArray(t.evidence)||t.evidence.length>1024)invalid();
    total+=t.evidence.length;if(total>1024)invalid();
    const evidence=t.evidence.map(e=>{
      if(!obj(e)||e.family!==t.family||!readFiles.has(e.file)||!KINDS.has(e.kind)||
         !(e.version===null||safeVersion(e.version))||
         typeof e.field!=='string'||!/^[A-Za-z0-9][A-Za-z0-9.-]{0,79}$/.test(e.field)||
         (e.line!==undefined&&(!Number.isSafeInteger(e.line)||e.line<1||e.line>262145)))invalid();
      return {file:e.file,field:e.field,kind:e.kind,version:e.version,...(e.line?{line:e.line}:{})};
    });
    let selected=null;
    if(t.status==='exact-declaration'){
      if(!safePreset(t.suggested_preset)||!t.available_presets.includes(t.suggested_preset)||
         t.declared_versions.length!==1||!count(t.command_count)||t.command_count<1||
         !evidence.some(e=>e.version===t.declared_versions[0]&&e.kind!=='minimum'&&e.kind!=='constraint'))invalid();
      const expected=t.family+'-'+t.declared_versions[0];
      if(t.suggested_preset!==expected&&!(expected==='kubectl-1.35.0'&&t.suggested_preset==='kubectl-1.35'))invalid();
      selected=t.suggested_preset;
    }else if(t.suggested_preset!==null)invalid();
    if(t.configured_version_mismatch!==undefined&&typeof t.configured_version_mismatch!=='boolean')invalid();
    if(t.configured_presets.some(p=>!report.configured_presets.includes(p)))invalid();
    return {family:t.family,status:t.status,versions:t.declared_versions,
      available:t.available_presets,configured:t.configured_presets,evidence,preset:selected,
      ...(selected?{commandCount:t.command_count}:{}),
      configuredMismatch:t.configured_version_mismatch===true};
  });
  if(new Set(tools.map(x=>x.family)).size!==tools.length)invalid();
  const proposed=tools.filter(x=>x.preset!==null).map(x=>x.preset).sort();
  if(JSON.stringify(proposed)!==JSON.stringify([...report.suggested_presets].sort()))invalid();
  return {tools,sources,suggested:proposed,configured:report.configured_presets};
}
const labels={
  'exact-declaration':'Exact declared version',
  'conflicting-versions':'Conflicting declarations',
  'constraint-only':'Constraint only; no selected version',
  'unresolved-version':'Unresolved version; review the original declaration',
  'catalog-unavailable':'No exact bundled catalog'
};
function evidenceText(e){return e.file+(e.line?':'+e.line:'')+' ['+e.field+'; '+e.kind+']'+(e.version?' = '+e.version:'');}
function suggestionText(report){
  const lines=['Declared CLI versions (not installed versions or proof of the documentation target).',
    'Review the evidence before applying any preset. No project files were modified.'];
  for(const tool of report.tools){
    lines.push('',tool.family+': '+labels[tool.status]+(tool.versions.length?' ('+tool.versions.join(', ')+')':''));
    for(const e of tool.evidence)lines.push('  '+evidenceText(e));
    if(tool.preset)lines.push('  Suggested: '+tool.preset+' ('+tool.commandCount+' command prefixes)');
    else if(tool.available.length)lines.push('  Available catalogs (not automatically selected): '+tool.available.join(', '));
    if(tool.configured.length)lines.push('  Project .docflags.json: '+tool.configured.join(', ')+(tool.configuredMismatch?' (differs from declaration)':''));
  }
  for(const source of report.sources)if(source.status!=='read')lines.push(source.file+': '+source.status);
  if(!report.suggested.length)lines.push('No exact catalog suggestion. Choose explicit versions manually.');
  else lines.push('','Review before use: '+report.suggested.map(x=>'--preset '+x).join(' '));
  return lines.join('\n');
}
function mergeSelections(current,selected){
  if(!unique(current,40,safePreset)||!unique(selected,40,safePreset)||!selected.length||
     new Set(selected.map(familyOf)).size!==selected.length)
    throw Error('Invalid or conflicting editor preset selection; review settings manually.');
  const families=new Set(selected.map(familyOf));
  const next=current.filter(p=>!families.has(familyOf(p))).concat(selected);
  if(next.length>40||new Set(next.map(familyOf)).size!==next.length)
    throw Error('Editor settings contain multiple versions of an unrelated tool; resolve them manually.');
  return next;
}

function registerSuggestions(vscode,output,execFile){
  let generation=0,child=null,disposed=false;
  const localFolders=()=> (vscode.workspace.workspaceFolders||[]).filter(f=>f.uri.scheme==='file');
  function open(folder){
    return !disposed&&vscode.workspace.isTrusted&&localFolders().some(f=>f.uri.toString()===folder.uri.toString());
  }
  function warn(message){output.appendLine(message);vscode.window.showWarningMessage('DocFlags: '+message);}
  async function chooseFolder(){
    if(!vscode.workspace.isTrusted)return null;
    const folders=localFolders();
    const doc=vscode.window.activeTextEditor?.document;
    const active=doc&&vscode.workspace.getWorkspaceFolder(doc.uri);
    if(active&&open(active))return active;
    if(folders.length===1)return folders[0];
    if(!folders.length)return null;
    const picked=await vscode.window.showQuickPick(folders.map(folder=>({label:folder.name,description:folder.uri.fsPath,folder})),
      {placeHolder:'Choose the local workspace folder to inspect'});
    return picked?.folder||null;
  }
  function inspect(folder,id){
    return new Promise((resolve,reject)=>{
      if(id!==generation||!open(folder)){resolve(null);return;}
      const process=execFile('docflags',['suggest-presets','--root',folder.uri.fsPath,'--format','json'],
        {shell:false,windowsHide:true,timeout:10000,maxBuffer:1024*1024},(err,stdout)=>{
          if(child===process)child=null;
          if(id!==generation||!open(folder)){resolve(null);return;}
          if(err){reject(Error(err.code==='ENOENT'?'Install the current DocFlags CLI and ensure it is on the extension host PATH.':
            'Could not retrieve suggestions. This command requires DocFlags CLI 1.5.0 or later.'));return;}
          try{resolve(parseSuggestions(stdout));}catch(e){reject(Error('Invalid DocFlags preset suggestion report.'));}
        });
      child=process;
    });
  }
  async function run(apply){
    const id=++generation;
    if(child){child.kill();child=null;}
    try{
      const folder=await chooseFolder();
      if(id!==generation)return null;
      if(!folder||!open(folder)){
        if(!localFolders().length||!vscode.workspace.isTrusted)warn('Open a trusted local workspace folder first.');
        return null;
      }
      const report=await inspect(folder,id);
      if(!report||id!==generation)return null;
      const folderLabel=String(folder.name??'workspace').replace(/[\x00-\x1f\x7f]/g,' ').slice(0,120);
      const details='Workspace folder: '+folderLabel+'\n'+suggestionText(report);
      output.appendLine(details);output.show(true);
      if(!apply||!report.suggested.length)return details;
      const choices=report.tools.filter(t=>t.preset).map(t=>({label:t.preset,
        description:t.commandCount+' command prefixes',detail:t.evidence.map(evidenceText).join('; ').slice(0,400),preset:t.preset}));
      const picked=await vscode.window.showQuickPick(choices,{canPickMany:true,
        placeHolder:'Select exact catalogs to apply (nothing selected by default)'});
      if(!picked?.length||id!==generation||!open(folder))return details;
      const selected=picked.map(x=>x.preset);
      if(selected.some(p=>!report.suggested.includes(p)))invalid();
      const config=vscode.workspace.getConfiguration('docflags',folder.uri);
      const current=config.get('presets',[]);
      const next=mergeSelections(current,selected);
      const currentSnapshot=JSON.stringify(current);
      if(currentSnapshot===JSON.stringify(next)){
        vscode.window.showInformationMessage('DocFlags: selected presets are already configured.');return details;
      }
      const confirm=await vscode.window.showWarningMessage(
        'Apply selected DocFlags presets to workspace folder '+folderLabel+'?',
        {modal:true,detail:'Current: '+(current.join(', ')||'(none)')+'\nNew: '+next.join(', ')+
          '\nSame-tool presets are replaced; unrelated presets are preserved. A nonempty preset list overrides the editor help catalog. The project .docflags.json is not changed.'},
        'Apply presets');
      if(confirm!=='Apply presets'||id!==generation||!open(folder))return details;
      // Re-read the evidence and effective configuration before writing,
      // in case the project or settings changed while the picker was open.
      const fresh=await inspect(folder,id);
      const latest=vscode.workspace.getConfiguration('docflags',folder.uri);
      if(!fresh||id!==generation||!open(folder))return details;
      if(JSON.stringify(fresh)!==JSON.stringify(report)||JSON.stringify(latest.get('presets',[]))!==currentSnapshot){
        warn('Project declarations or settings changed. Review suggestions again.');return details;
      }
      await latest.update('presets',next,vscode.ConfigurationTarget.WorkspaceFolder);
      vscode.window.showInformationMessage('DocFlags: workspace folder presets updated.');
      return details;
    }catch(e){if(id===generation&&!disposed)warn(e.message);return null;}
  }
  return [
    vscode.commands.registerCommand('docflags.suggestPresets',()=>run(false)),
    vscode.commands.registerCommand('docflags.applySuggestedPresets',()=>run(true)),
    {dispose:()=>{disposed=true;generation++;if(child)child.kill();child=null;}}
  ];
}
module.exports={parseSuggestions,suggestionText,mergeSelections,registerSuggestions};
