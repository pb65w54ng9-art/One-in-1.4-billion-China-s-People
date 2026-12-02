const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一',process.argv[2]||'build/app_diag.html').replace(/\\/g,'/');
const wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
const p=await b.newPage();await p.goto(APP,{waitUntil:'load',timeout:120000});await wait(2500);
console.log(await p.evaluate(()=>{
  const out=[];
  for(const n of ['丁肇中','朱棣文','马友友','毛泽东','李白','袁隆平']){
    const row=__cn.HR.find(z=>z[1]===n);
    const it=__cn.identityOf(row[0]);
    const s=__cn.snapshot(it,Math.min(it.maxAge,30*12));
    out.push([n, it.place, it.nation, it.birth+Math.floor(it.maxAge/12), s.tier, Math.round(s.score), s.attributes.map(a=>a.score).join('/')]);
  }
  return JSON.stringify(out);
}));
await b.close();})();
