const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一','build','app.html').replace(/\\/g,'/');
(async()=>{
 const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
 const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
 await p.goto(APP,{waitUntil:'load',timeout:60000});await new Promise(r=>setTimeout(r,2500));
 console.log(await p.evaluate(()=>{
   const names=__cn.all();
   const i=names.indexOf('毛泽东');
   return JSON.stringify({has:i>=0,idx:i,count:names.length,active:__cn.active,
     first:names.slice(0,5),
     idName:__cn.identityOf(3991713652).name,
     hm:__cn.byName('毛泽东')&&__cn.byName('毛泽东').name,
     tier:__cn.byName('毛泽东')&&__cn.byName('毛泽东').tier});
 }));
 console.log('errors',errs.slice(0,3));
 await b.close();
})();
