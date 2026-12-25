// Minimal DOM fixture for checking the real event wiring without a browser.
export function fixture(){
 const nodes=new Map();
 const make=()=>({value:'',checked:false,disabled:true,hidden:false,textContent:'',options:[],
   get selectedOptions(){return this.options.filter(x=>x.value===this.value);},
   replaceChildren(){this.options=[];},append(x){this.options.push(x);}});
 for(const id of ['mode','format','source','target','strict','prompts','variables','bad','good','document','run','result','target-panel','coverage','engine-version','matched','findings','scope','copy-patch','match-label','scope-label','quick-status','sample-explanation','starter-panel','starter-cli','starter-workflow','starter-notice','copy-cli','copy-workflow','repo-url','repo-load','repo-status','repo-source','repo-version','diagnostics-panel','diagnostics-summary','diagnostics-detail','metadata-panel','metadata-file','metadata-text','metadata-preset','metadata-status','metadata-result','metadata-apply','metadata-analyze','metadata-clear','multi-panel','extra-preset','extra-toggle','extra-clear','multi-status','export-json','export-markdown','export-status'])nodes.set(id,make());
 nodes.get('metadata-panel').hidden=true;nodes.get('multi-panel').hidden=true;
 nodes.get('mode').value='lint';nodes.get('format').value='markdown';
 return {getElementById:id=>nodes.get(id),createElement:()=>make()};
}
