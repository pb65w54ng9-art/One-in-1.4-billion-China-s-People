const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一','build','app.html').replace(/\\/g,'/');
(async()=>{
 const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
 const p=await b.newPage();await p.goto(APP,{waitUntil:'load',timeout:60000});await new Promise(r=>setTimeout(r,2500));
 console.log(await p.evaluate(()=>{
   const same=__cn.HR.filter(r=>r[1]==='毛泽东');
   return JSON.stringify({n:same.length,rows:same.map(r=>r.slice(0,6)),len:__cn.HR.length});
 }));
 await b.close();
})();
