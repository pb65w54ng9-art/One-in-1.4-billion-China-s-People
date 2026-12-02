const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一','build','app.html').replace(/\\/g,'/');
(async()=>{
 const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
 const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
 await p.goto(APP,{waitUntil:'load',timeout:60000});await new Promise(r=>setTimeout(r,2500));
 const out=await p.evaluate(()=>{
   const names=['鲁迅','毛泽东','袁隆平','莫言','姚明','钱学森','梅兰芳','孙中山','屠呦呦','李小龙','张三丰不存在'];
   const rows=names.map(n=>[n,window.__cn.byName(n)]);
   const all=window.__cn.all();
   const tiers=[0,0,0,0,0];let bad=[];
   for(const n of all){try{const t=window.__cn.tierOf(n);tiers[t]++;}catch(e){bad.push(n+':'+e.message);}}
   return {rows,allCount:all.length,tiers,bad:bad.slice(0,5)};
 });
 console.log(JSON.stringify(out.rows,null,1));
 console.log('famous tiers',out.tiers,'of',out.allCount,'errors',out.bad);
 console.log('page errors',errs.slice(0,3));
 await b.close();
})();
