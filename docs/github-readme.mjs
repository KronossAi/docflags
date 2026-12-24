// One explicitly requested, unauthenticated GitHub README fetch. Never follow
// URLs returned in the response and never transmit pasted documentation.
const MAX_README_BYTES=200000;
const MAX_RESPONSE_BYTES=300000;
export const MAX_README_CHARS=50000;
const API='https://api.github.com';
export function parsePublicRepoUrl(input){
 const text=typeof input==='string'?input.trim():'';
 const m=/^https:\/\/github\.com\/([a-z0-9](?:[a-z0-9-]{0,37}[a-z0-9])?)\/([a-z0-9._-]{1,100})\/?$/i.exec(text);
 if(!m)throw Error('Use an HTTPS GitHub repository URL, for example https://github.com/owner/repo. No file, branch, query or private token.');
 const owner=m[1],repo=m[2].replace(/\.git$/i,'');
 if(!repo||repo==='.'||repo==='..'||repo.startsWith('-'))throw Error('Invalid GitHub repository name.');
 return {owner,repo,url:'https://github.com/'+owner+'/'+repo};
}
export function readmePathFormat(path){
 if(typeof path!=='string'||path.length>240)return null;
 const parts=path.split('/');
 if(parts.length>8||parts.some(part=>!part||part==='.'||part==='..'||part.startsWith('-')||!/^[a-z0-9._-]+$/i.test(part)))return null;
 const match=/^readme\.(md|mdx|markdown|rst|rest|adoc|asciidoc)$/i.exec(parts.at(-1));
 if(!match)return null;
 return ['rst','rest'].includes(match[1].toLowerCase())?'rst':['adoc','asciidoc'].includes(match[1].toLowerCase())?'asciidoc':'markdown';
}
async function boundedJSON(response){
 if(!response.body||!response.body.getReader)throw Error('This browser cannot safely read the GitHub response.');
 const length=response.headers?.get('content-length');
 if(length&&Number(length)>MAX_RESPONSE_BYTES){await response.body.cancel();throw Error('GitHub response is too large. Paste a smaller section instead.');}
 const reader=response.body.getReader(), chunks=[];
 let total=0;
 try{
  while(true){
   const {done,value}=await reader.read();
   if(done)break;
   total+=value.byteLength;
   if(total>MAX_RESPONSE_BYTES){await reader.cancel();throw Error('GitHub response is too large. Paste a smaller section instead.');}
   chunks.push(value);
  }
 }finally{reader.releaseLock();}
 const bytes=new Uint8Array(total);let offset=0;
 for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.byteLength;}
 try{return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));}
 catch{throw Error('GitHub returned an invalid response. No document was loaded.');}
}
async function gitBlobSHA(bytes){
 const header=new TextEncoder().encode('blob '+bytes.byteLength+'\0');
 const joined=new Uint8Array(header.length+bytes.length);joined.set(header);joined.set(bytes,header.length);
 const hash=await crypto.subtle.digest('SHA-1',joined);
 return Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('');
}
export async function fetchPublicReadme(input,{fetchImpl=globalThis.fetch,signal,timeoutMs=15000}={}){
 const repo=parsePublicRepoUrl(input);
 const controller=new AbortController();
 const cancel=()=>controller.abort();
 if(signal?.aborted)cancel();
 signal?.addEventListener('abort',cancel,{once:true});
 const timer=setTimeout(cancel,timeoutMs);
 try{
  let response;
  try{response=await fetchImpl(API+'/repos/'+repo.owner+'/'+repo.repo+'/readme',{
   method:'GET',mode:'cors',credentials:'omit',cache:'no-store',redirect:'error',
   referrerPolicy:'no-referrer',headers:{Accept:'application/vnd.github+json'},signal:controller.signal
  });}
  catch{throw Error(controller.signal.aborted?'GitHub request cancelled or timed out.':'Could not load this public repository. Check the URL and your connection.');}
  if(response.status===403||response.status===429)throw Error('GitHub denied or rate-limited the request. Try later or paste the README manually.');
  if(response.status===404)throw Error('GitHub did not return a public README. The repository may be private, missing or have no README.');
  if(!response.ok||response.redirected)throw Error('GitHub did not return a readable README. Paste it manually if needed.');
  const result=await boundedJSON(response);
  const format=readmePathFormat(result?.path);
  if(!format||result.type!=='file'||result.encoding!=='base64')throw Error('The returned README is not a supported Markdown, reStructuredText or AsciiDoc file.');
  if(!Number.isInteger(result.size)||result.size<0||result.size>MAX_README_BYTES)throw Error('README exceeds the browser limit. Paste a smaller section instead.');
  if(typeof result.content!=='string'||typeof result.sha!=='string'||!/^[a-f0-9]{40}$/i.test(result.sha))throw Error('GitHub returned incomplete README metadata.');
  const encoded=result.content.replace(/[\r\n]/g,'');
  if(encoded.length>Math.ceil(MAX_README_BYTES/3)*4||encoded.length%4!==0||!/^[A-Za-z0-9+/]*={0,2}$/.test(encoded))
   throw Error('GitHub returned invalid README encoding.');
  let bytes;
  try{bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));}
  catch{throw Error('GitHub returned invalid README encoding.');}
  if(bytes.length!==result.size||await gitBlobSHA(bytes)!==result.sha.toLowerCase())throw Error('GitHub README size or blob identity did not match.');
  let text;
  try{text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes);}
  catch{throw Error('README is not valid UTF-8. Paste supported text manually.');}
  if(!text.trim()||text.length>MAX_README_CHARS)throw Error('README is empty or larger than 50,000 characters. Paste a smaller section.');
  return {...repo,path:result.path,format,sha:result.sha.toLowerCase(),text};
 }finally{clearTimeout(timer);signal?.removeEventListener('abort',cancel);}
}
