const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一',process.argv[2]||'build/app_diag.html').replace(/\\/g,'/');
const wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
const p=await b.newPage();await p.setViewport({width:430,height:900,deviceScaleFactor:2});
await p.goto(APP,{waitUntil:'load',timeout:120000});await wait(2500);
for(const n of ['丁肇中','朱棣文','马友友']){
  const r=await p.evaluate(x=>{const row=__cn.HR.find(z=>z[1]===x);if(!row)return null;__cn.loadPerson(row[0]+':360');return [row[0],row[9]];},n);
  await wait(1500);
  const txt=await p.evaluate(()=>document.body.innerText.replace(/\n+/g,' | '));
  console.log(n, JSON.stringify(r), '=>', txt.slice(0,260));
}
await b.close();})();
