const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一',process.argv[2]||'build/app_diag.html').replace(/\\/g,'/');
const OUT=p=>path.resolve('E:/AI产出/十四亿分之一','build',p);
const wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
const page=await b.newPage();await page.setViewport({width:430,height:900,deviceScaleFactor:2});
const errs=[];page.on('pageerror',e=>errs.push(e.message));
await page.goto(APP,{waitUntil:'load',timeout:120000});await wait(2500);
const nav=await page.evaluate(()=>[...document.querySelectorAll('nav button, nav a, .dock button')].map(e=>({t:(e.innerText||e.getAttribute('aria-label')||'').trim(),id:e.id})).filter(x=>x.t));
console.log('nav',JSON.stringify(nav));
for(const item of nav){
  try{
    await page.evaluate(t=>{const el=[...document.querySelectorAll('nav button, nav a, .dock button')].find(e=>((e.innerText||e.getAttribute('aria-label')||'').trim()===t));if(el)el.click();},item.t);
    await wait(1500);
    const safe=item.t.replace(/[^\u4e00-\u9fa5a-zA-Z0-9]/g,'')||'nav';
    await page.screenshot({path:OUT('shot-nav-'+safe+'.png')});
    const txt=await page.evaluate(()=>document.body.innerText.replace(/\n+/g,' | ').slice(0,300));
    console.log(item.t,'=>',txt);
  }catch(e){console.log(item.t,'ERR',e.message);}
}
console.log('errors',errs.slice(0,3));
await b.close();})();
