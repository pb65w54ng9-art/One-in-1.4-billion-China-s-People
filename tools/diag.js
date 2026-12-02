const puppeteer = require('puppeteer-core');
const path = require('path');
const target = process.argv[2] || 'build/orig_diag.html';
const APP = 'file:///' + path.resolve('E:/AI产出/十四亿分之一', target).replace(/\\/g, '/');
(async () => {
  const b = await puppeteer.launch({
    executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox'],
  });
  const p = await b.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await new Promise(r => setTimeout(r, 3000));
  const out = await p.evaluate(() => JSON.stringify({
    all: __d.all(), hr: __d.hr(), all0: __d.all0(), hr0: __d.hr0(),
    fame: __d.fame(), fameAll: __d.fameAll(), fam0: __d.fam0(),
    ret: __d.ret(), retHit: __d.retHit(), fameHit: __d.fameHit(), idx: __d.idx(),
    fo0: __d.fo0(), fo1: __d.fo1(), u0: __d.u0(),
    ordMao: __d.ordOf('毛泽东'), ordLu: __d.ordOf('鲁迅'), ordLi: __d.ordOf('李白'),
  }));
  console.log(target, out);
  console.log('errors', errs.slice(0, 3));
  await b.close();
})();
