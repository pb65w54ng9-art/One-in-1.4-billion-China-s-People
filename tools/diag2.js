const puppeteer = require('puppeteer-core');
const path = require('path');
const target = process.argv[2] || 'build/orig_debug.html';
const APP = 'file:///' + path.resolve('E:/AI产出/十四亿分之一', target).replace(/\\/g, '/');
(async () => {
  const b = await puppeteer.launch({
    executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox'],
  });
  const p = await b.newPage();
  await p.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await new Promise(r => setTimeout(r, 3000));
  const out = await p.evaluate(() => {
    const txt = [...document.scripts].map(s => s.textContent).join('\n');
    return JSON.stringify({
      scripts: document.scripts.length,
      textLen: txt.length,
      hasPublic: txt.includes('136232504431'),
      hasInternal: txt.includes('46744181390'),
      uCount: (txt.match(/__u/g) || []).length,
      constU: txt.includes('const __u=i=>'),
      i1: txt.indexOf('HISTORICAL_FAME_ORDER_ALL'),
      i2: txt.lastIndexOf('HISTORICAL_FAME_ORDER_ALL'),
      around: txt.slice(txt.indexOf('HISTORICAL_FAME_ORDER_ALL'), txt.indexOf('HISTORICAL_FAME_ORDER_ALL') + 90),
    });
  });
  console.log(out);
  await b.close();
})();
