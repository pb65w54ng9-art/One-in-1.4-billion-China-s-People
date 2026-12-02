const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一',process.argv[2]||'build/app_diag.html').replace(/\\/g,'/');
(async()=>{const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
const p=await b.newPage();await p.goto(APP,{waitUntil:'load',timeout:120000});await new Promise(r=>setTimeout(r,2500));
console.log(await p.evaluate(()=>{
  const m=new Map();
  for(const r of __cn.HR){if(r[11]!=='CN')continue;m.set(r[9],(m.get(r[9])||0)+1);}
  const bad=[...m.entries()].filter(([k])=>!/(市|省|自治区|特别行政区)$/.test(k));
  const sample=['李白','孔子','蒋介石','苏轼'].map(n=>{const r=__cn.HR.find(x=>x[1]===n);return r?[n,r[9]]:null;});
  return JSON.stringify({distinct:m.size,bad,sample});
}));
await b.close();})();
