// 验收截图：主页（五格底栏）/ 市场 / 齐心
const puppeteer = require('puppeteer-core');
const path = require('path');
const os = require('os');

const APP = 'file:///' + path.resolve(__dirname, '..', process.env.APP || 'index.html').replace(/\\/g, '/');
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const wait = ms => new Promise(r => setTimeout(r, ms));
const OUT = p => path.resolve(__dirname, '..', 'build', p);

(async () => {
  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox',
      '--user-data-dir=' + os.tmpdir() + '/cnshot_' + Date.now()],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 430, height: 900, deviceScaleFactor: 2 });
  await page.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await wait(2600);
  if (process.env.LEVEL) {
    // 底栏要到 2 级才会出现"市场"，这里把等级写进存档再刷新一次
    await page.evaluate(lv => {
      for (const k of Object.keys(localStorage)) {
        const s = JSON.parse(localStorage.getItem(k));
        if (s && s.level) { s.level = { lv, charge: 0 }; localStorage.setItem(k, JSON.stringify(s)); }
      }
    }, Number(process.env.LEVEL));
    await page.reload({ waitUntil: 'load' });
    await wait(3000);
  }
  await page.evaluate(() => document.body.classList.remove('fresh'));
  await wait(600);
  await page.screenshot({ path: OUT('v2-home.png') });

  await page.evaluate(() => { const b = document.getElementById('marketButton'); b.hidden = false; b.click(); });
  await wait(1800);
  await page.screenshot({ path: OUT('v2-market.png') });

  await page.evaluate(() => document.getElementById('craftButton').click());
  await wait(1600);
  await page.screenshot({ path: OUT('v2-craft.png') });

  const info = await page.evaluate(() => ({
    dock: [...document.querySelectorAll('.home-entries .entry')].map(b => b.textContent.trim()),
    cols: getComputedStyle(document.querySelector('.home-entries')).gridTemplateColumns,
    marketOffers: [...document.querySelectorAll('#marketGrid .offer-name')].map(e => e.textContent.trim()),
  }));
  console.log(JSON.stringify(info, null, 1));
  await browser.close();
})();
