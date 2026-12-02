const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一',process.argv[2]||'build/app_diag.html').replace(/\\/g,'/');
(async()=>{const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
const p=await b.newPage();await p.goto(APP,{waitUntil:'load',timeout:120000});await new Promise(r=>setTimeout(r,2500));
console.log(await p.evaluate(()=>JSON.stringify(__cn.HR.filter(r=>r[11]==='CN'&&r[9]==='中国').map(r=>r[1]))));
await b.close();})();
