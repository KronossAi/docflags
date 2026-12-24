import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {parsePublicRepoUrl,readmePathFormat,fetchPublicReadme} from '../../docs/github-readme.mjs';
import {starterSnippets} from '../../docs/playground.mjs';
const validURL='https://github.com/KronossAi/docflags';
const readme='~~~bash\nhelm install --name sample ./chart\n~~~\n';
function metadata(text=readme,path='README.md'){
 const b=Buffer.from(text,'utf8');
 return {type:'file',encoding:'base64',size:b.length,path,content:b.toString('base64'),sha:createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')};
}
function response(data,status=200,headers={}){
 return new Response(JSON.stringify(data),{status,headers:{'Content-Type':'application/json',...headers}});
}
test('repository and README paths cannot redirect requests or inject into shell/YAML',()=>{
 assert.deepEqual(parsePublicRepoUrl(' https://github.com/KronossAi/docflags.git/ '),{owner:'KronossAi',repo:'docflags',url:validURL});
 for(const input of ['http://github.com/a/b','https://github.com.evil.example/a/b','https://github.com@evil.example/a/b','https://user:pw@github.com/a/b','https://github.com/a/b?token=secret','https://github.com/a/b#readme','https://github.com/a/b/tree/main','https://github.com/a/%2e%2e','https://github.com/a/../b','https://github.com:443/a/b','https://github.com/a/-bad','https://github.com/a/..','https://github.com/a/b\\c']){
  assert.throws(()=>parsePublicRepoUrl(input),undefined,input);
 }
 for(const p of ['../../README.md','/README.md','docs//README.md','docs/a;touch/README.md','docs/README.md\nrun: bad','-x/README.md','docs/../README.md','foo.txt','docs/README.md?x=1'])assert.equal(readmePathFormat(p),null,p);
 assert.equal(readmePathFormat('.github/README.rst'),'rst');assert.equal(readmePathFormat('docs/README.adoc'),'asciidoc');assert.equal(readmePathFormat('README.MD'),'markdown');
 assert.equal(starterSnippets('helm-3.17.3','1.4.0','structured','README.md\nrun: bad'),null);
});
test('one bounded request, no credentials or arbitrary response links, exact Git blob identity',async()=>{
 const data={...metadata(readme,'.github/README.md'),html_url:'https://evil.example/redirect',download_url:'https://evil.example/private'};
 let n=0;
 const actual=await fetchPublicReadme(validURL,{fetchImpl:async(url,options)=>{
  n++;assert.equal(url,'https://api.github.com/repos/KronossAi/docflags/readme');
  assert.equal(options.credentials,'omit');assert.equal(options.redirect,'error');assert.equal(options.referrerPolicy,'no-referrer');assert.equal(options.method,'GET');assert.deepEqual(options.headers,{Accept:'application/vnd.github+json'});return response(data);
 }});
 assert.equal(n,1);assert.equal(actual.text,readme);assert.equal(actual.path,'.github/README.md');assert.equal(actual.sha,data.sha);assert.equal(actual.url,validURL);
});
test('reject invalid, unauthenticated missing, rate-limited and malformed data without retries',async()=>{
 let n=0;
 await assert.rejects(fetchPublicReadme('https://evil.example/a/b',{fetchImpl:async()=>{n++;return response(metadata());}}),/HTTPS GitHub/);
 assert.equal(n,0);
 for(const [status,pattern] of [[404,/public README/],[403,/rate-limited/],[429,/rate-limited/],[500,/readable README/]]){
  await assert.rejects(fetchPublicReadme(validURL,{fetchImpl:async()=>{n++;return response({},status);}}),pattern);
 }
 assert.equal(n,4);
 for(const [data,pattern] of [[{...metadata(),sha:'a'.repeat(40)},/identity/],[{...metadata(),size:1},/identity/],[{...metadata(),path:'../README.md'},/not a supported/],[{...metadata(),encoding:'none'},/not a supported/],[{...metadata(),content:'not!base64'},/encoding/],[{...metadata(),size:200001},/browser limit/],[metadata('x'.repeat(50001)),/50,000/],[metadata(''),/empty/]]){
  await assert.rejects(fetchPublicReadme(validURL,{fetchImpl:async()=>response(data)}),pattern);
 }
});
test('large headers, oversized streaming response and invalid UTF-8 fail closed',async()=>{
 await assert.rejects(fetchPublicReadme(validURL,{fetchImpl:async()=>response(metadata(),200,{'Content-Length':'300001'})}),/too large/);
 await assert.rejects(fetchPublicReadme(validURL,{fetchImpl:async()=>new Response('x'.repeat(300001))}),/too large/);
 const b=Buffer.from([0xff,0xff]);const d={...metadata(),size:b.length,content:b.toString('base64'),sha:createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')};
 await assert.rejects(fetchPublicReadme(validURL,{fetchImpl:async()=>response(d)}),/UTF-8/);
});
test('timeout cancels a network request',async()=>{
 await assert.rejects(fetchPublicReadme(validURL,{timeoutMs:5,fetchImpl:async(_url,{signal})=>new Promise((resolve,reject)=>signal.addEventListener('abort',()=>reject(Error('aborted')),{once:true}))}),/timed out/);
});
test('targeted starter pins current CLI/action and exact verified text path',()=>{
 const s=starterSnippets('helm-3.17.3','1.4.0','structured','.github/README.rst');
 assert.match(s.cli,/--require-match -- \.github\/README.rst/);
 assert.match(s.workflow,/files: \.github\/README.rst/);
 assert.equal((s.workflow.match(/'\.github\/README.rst'/g)||[]).length,2);
 assert.match(s.workflow,/workflow_dispatch:/);
 assert.match(s.workflow,/contents: read/);
 assert.match(s.workflow,/persist-credentials: false/);
 assert.match(s.workflow,/3a9836c8a25ff95b904fbbdac2238264f77293eb/);
});
