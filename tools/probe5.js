const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一','build','app.html').replace(/\\/g,'/');
(async()=>{
 const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
 const p=await b.newPage();await p.goto(APP,{waitUntil:'load',timeout:60000});await new Promise(r=>setTimeout(r,2500));
 console.log(await p.evaluate(()=>{
   const h=__cn.historicalById;
   const r=h.get(3991713652);
   return JSON.stringify({size:h.size,found:!!r,row:r&&r.slice(0,4),
     keys:typeof [...h.keys()][0],sampleKey:[...h.keys()].slice(-3),
     src:__cn.baseIdentityOf.toString().slice(0,120)});
 }));
 await b.close();
})();
