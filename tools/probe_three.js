const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一',process.argv[2]||'build/app_diag.html').replace(/\\/g,'/');
(async()=>{const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
const p=await b.newPage();await p.goto(APP,{waitUntil:'load',timeout:120000});await new Promise(r=>setTimeout(r,2500));
console.log(await p.evaluate(()=>{
  const out=[];
  for(const n of ['丁肇中','朱棣文','马友友']){
    const d=__cn.byName(n);
    if(!d){out.push([n,'MISSING']);continue;}
    out.push([n,d.role,d.place,d.year,d.age,d.tier,Math.round(d.score),d.nation,d.attrs.map(a=>a[1]).join('/')]);
  }
  return JSON.stringify(out);
}));
await b.close();})();
