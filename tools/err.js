const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一',process.argv[2]||'build/app.html').replace(/\\/g,'/');
(async()=>{const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
const p=await b.newPage();const errs=[];
p.on('pageerror',e=>errs.push(String(e.message||e)));
p.on('console',m=>{if(m.type()==='error')errs.push('console:'+m.text());});
await p.goto(APP,{waitUntil:'load',timeout:120000});await new Promise(r=>setTimeout(r,3000));
console.log(JSON.stringify({errs:errs.slice(0,5), has_cn: await p.evaluate(()=>typeof window.__cn), title: await p.evaluate(()=>document.title)},null,1));
await b.close();})();
