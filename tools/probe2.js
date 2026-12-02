const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一','build','app.html').replace(/\\/g,'/');
(async()=>{
 const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
 const p=await b.newPage();await p.goto(APP,{waitUntil:'load',timeout:60000});await new Promise(r=>setTimeout(r,2500));
 const out=await p.evaluate(()=>{
   const r=window.__cn.byName('毛泽东');
   const id=window.__cn.CN_MERIT?Object.keys(window.__cn.CN_MERIT).length:null;
   const first=Object.keys(window.__cn.CN_MERIT).slice(0,3);
   return {r,meritCount:id,first,meritOfMao:window.__cn.famousMerit(88202537867),
     meritOfFirst:first.map(k=>[k,window.__cn.CN_MERIT[k],window.__cn.famousMerit(Number(k))]),
     scoreA:window.__cn.SCORE_A,scoreQ:window.__cn.SCORE_Q};
 });
 console.log(JSON.stringify(out,null,1));
 await b.close();
})();
