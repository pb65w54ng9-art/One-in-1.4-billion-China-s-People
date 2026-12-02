const puppeteer=require('puppeteer-core');const path=require('path');
const APP='file:///'+path.resolve('E:/AI产出/十四亿分之一','build/app_pack.html').replace(/\\/g,'/');
(async()=>{const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:'new',args:['--allow-file-access-from-files','--disable-gpu','--no-sandbox']});
const p=await b.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto(APP,{waitUntil:'load',timeout:120000});await new Promise(r=>setTimeout(r,2500));
const out=await p.evaluate(()=>{
  const res={};
  for(const key of ['goldFamous:1','famous:1','elder:1','warrior:1','beauty:1','cnRare:3','modern:3','gold:1','mega:1']){
    const nations=new Map(),names=[],tiers=[0,0,0,0,0];
    for(let i=0;i<300;i++){
      let got;try{got=__cn.drawFromPack(key,undefined,30);}catch(e){got={person:null,err:String(e.message)};}
      const person=got.person;
      if(!person){errs.push(key+' '+got.err);continue;}
      nations.set(person.nation,(nations.get(person.nation)||0)+1);
      tiers[person.tier]++;
      if(names.length<4)names.push(person.name+':'+person.nation);
    }
    res[key]={nations:[...nations.entries()],names,tiers};
  }
  return JSON.stringify(res);
});
console.log(out);console.log('errors',errs.slice(0,3));await b.close();})();
