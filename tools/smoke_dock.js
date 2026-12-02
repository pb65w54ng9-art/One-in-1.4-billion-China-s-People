const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一','index.html').replace(/\\/g,'/');
const wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
const page=await b.newPage();await page.setViewport({width:430,height:900,deviceScaleFactor:2});
const errs=[];page.on('pageerror',e=>errs.push(e.message));page.on('console',m=>{if(m.type()==='error')errs.push('c:'+m.text());});
await page.goto(APP,{waitUntil:'load',timeout:120000});await wait(2500);
const box=await (await page.$('#pouch')).boundingBox();
const y=box.y+box.height*0.12;
await page.mouse.move(box.x+box.width*0.25,y);await page.mouse.down();
for(let i=1;i<=12;i++){await page.mouse.move(box.x+box.width*(0.25+0.06*i),y+i*2);await wait(25);}
await page.mouse.up();await wait(4000);
await page.evaluate(()=>{const el=[...document.querySelectorAll('button')].find(b=>(b.innerText||'').trim()==='下一包');if(el)el.click();});
await wait(1800);
console.log('ids', await page.evaluate(()=>[...document.querySelectorAll('[id]')].filter(e=>e.offsetParent&&/Button$/.test(e.id)).map(e=>e.id+':'+(e.innerText||e.getAttribute('aria-label')||'').trim())));
for(const [id,t] of [['binderButton','图鉴'],['trophyButton','奖杯'],['marketButton','市场']]){
  await page.evaluate(x=>{const el=document.getElementById(x);if(el)el.click();},id);
  await wait(1800);
  const txt=await page.evaluate(()=>document.body.innerText.replace(/\n+/g,' | ').slice(0,260));
  console.log(t,'=>',txt);
  await page.screenshot({path:path.resolve('E:/AI产出/十四亿分之一','build/shot-'+t+'.png')});
}
console.log('errs',errs.slice(0,5));
await b.close();})();
