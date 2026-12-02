const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一','build/app_shot.html').replace(/\\/g,'/')+'?pid=93278183829';
const OUT=p=>path.resolve('E:/AI产出/十四亿分之一','build',p);
const wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
const page=await b.newPage();await page.setViewport({width:430,height:900,deviceScaleFactor:2});
const errs=[];page.on('pageerror',e=>errs.push(e.message));
await page.goto(APP,{waitUntil:'load',timeout:120000});await wait(2500);
const box=await (await page.$('#pouch')).boundingBox();
const y=box.y+box.height*0.12;
await page.mouse.move(box.x+box.width*0.25,y);await page.mouse.down();
for(let i=1;i<=12;i++){await page.mouse.move(box.x+box.width*(0.25+0.06*i),y+i*2);await wait(25);}
await page.mouse.up();await wait(4000);
await page.screenshot({path:OUT('shot-mao.png')});
const t=await page.evaluate(()=>document.body.innerText.replace(/\n+/g,' | '));
console.log(JSON.stringify({text:t.slice(0,600),errs:errs.slice(0,3)},null,1));
await b.close();})();
