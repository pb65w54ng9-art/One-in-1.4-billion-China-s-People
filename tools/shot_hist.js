const puppeteer = require('puppeteer-core');
const path = require('path');
const APP = 'file:///' + path.resolve('E:/AI产出/十四亿分之一', process.argv[2] || 'build/app_diag.html').replace(/\\/g, '/');
const NAME = process.argv[3] || '毛泽东';
const OUT = 'build/shot-' + (process.argv[4] || 'hist') + '.png';
const wait = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const b = await puppeteer.launch({
    executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    headless: 'new', args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox'],
  });
  const page = await b.newPage();
  await page.setViewport({ width: 430, height: 900, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await wait(2500);
  const info = await page.evaluate(n => {
    const row = __cn.HR.find(r => r[1] === n);
    if (!row) return null;
    const card = __cn.loadPerson(row[0] + ':360');
    window.__card = card;
    return { id: row[0], name: row[1] };
  }, NAME);
  await wait(2500);
  await page.screenshot({ path: path.resolve(__dirname, '..', OUT) });
  const txt = await page.evaluate(() => document.body.innerText.replace(/\n+/g, ' | '));
  // 打开排名弹窗
  let dialog = null;
  try {
    await page.evaluate(() => {
      const el = [...document.querySelectorAll('button,[role=button]')]
        .find(b => /排名|第 .* 名/.test(b.textContent || ''));
      if (el) el.click();
    });
    await wait(1200);
    dialog = await page.evaluate(() => document.body.innerText.replace(/\n+/g, ' | ').slice(0, 600));
    await page.screenshot({ path: path.resolve(__dirname, '..', 'build/shot-rank.png') });
  } catch (e) { dialog = 'err ' + e.message; }
  console.log(JSON.stringify({ info, text: txt.slice(0, 700), dialog, errors: errors.slice(0, 3) }, null, 1));
  await b.close();
})();
