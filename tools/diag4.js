const puppeteer = require('puppeteer-core');
const path = require('path');
const target = process.argv[2] || 'build/app.html';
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
  const out = await p.evaluate(() => {
    const d = window.__d || {};
    const places = new Map(), names = [];
    for (let i = 0; i < 3000; i++) {
      const c = __cn.famous();
      places.set(c.place, (places.get(c.place) || 0) + 1);
      if (names.length < 8) names.push(c.name);
    }
    return JSON.stringify({
      retHit: d.retHit ? d.retHit() : null,
      ret: d.ret ? d.ret() : null,
      fame: d.fame ? d.fame() : null,
      fameHit: d.fameHit ? d.fameHit() : null,
      idx: d.idx ? d.idx() : null,
      cn: d.cn ? d.cn() : null,
      noncn: d.noncn ? d.noncn() : null,
      places: [...places.entries()].sort((a, b) => b[1] - a[1]).slice(0, 12),
      names,
    });
  });
  console.log(target, out);
  console.log('errors', errs.slice(0, 3));
  await b.close();
})();
