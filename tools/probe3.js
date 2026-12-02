const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一','build','app.html').replace(/\\/g,'/');
(async()=>{
 const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
 const p=await b.newPage();await p.goto(APP,{waitUntil:'load',timeout:60000});await new Promise(r=>setTimeout(r,2500));
 console.log(await p.evaluate(()=>{
   const id=3991713652;
   return JSON.stringify({merit:__cn.CN_MERIT[id],fm:__cn.famousMerit(id),
     rowFound:!!__cn.identityOf(id),
     name:__cn.identityOf(id).name,
     keys:Object.keys(__cn.CN_MERIT).length,
     hasKey:String(id) in __cn.CN_MERIT});
 }));
 await b.close();
})();
