// 卡包封面墙：把每种卡包的正面按原尺寸画出来，拼成一张对照图
const puppeteer = require('puppeteer-core');
const path = require('path');
const os = require('os');

const APP = 'file:///' + path.resolve(__dirname, '..', 'build', process.env.APP || 'app_dbg.html').replace(/\\/g, '/');
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const wait = ms => new Promise(r => setTimeout(r, ms));

const KEYS = [
  'base:1', 'cn:1', 'cnRare:1', 'rare:1', 'gold:1', 'superRare:1', 'mega:1',
  'ancient:1', 'antiquity:1', 'medieval:1', 'earlymodern:1', 'modern:1',
  'kid:1', 'youth:1', 'elder:1', 'women:1', 'men:1', 'genius:1', 'beauty:1',
  'lucky:1', 'strong:1', 'happy:1', 'warrior:1',
  'past:1', 'namesake:1', 'famous:1', 'goldFamous:1',
];

(async () => {
  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox',
      '--user-data-dir=' + os.tmpdir() + '/cnart_' + Date.now()],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 900, height: 900, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e.message).slice(0, 160)));
  await page.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await wait(2600);

  await page.evaluate((keys) => {
    document.body.innerHTML = '';
    document.body.style.cssText = 'margin:0;background:#efeee9;display:grid;grid-template-columns:repeat(7,1fr);gap:10px;padding:14px;font:12px serif';
    for (const key of keys) {
      const cell = document.createElement('div');
      cell.style.cssText = 'text-align:center;color:#221b25';
      const cv = document.createElement('canvas');
      cv.width = 208; cv.height = 300;
      cv.style.cssText = 'width:104px;height:150px';
      try { window.__cn.paintLabel(cv, false, true, key); } catch (e) { console.error('paint ' + key + ': ' + e.message); }
      const cap = document.createElement('div');
      cap.style.cssText = 'margin-top:4px;letter-spacing:.04em';
      cap.textContent = key.replace(':1', '') + ' · ' + window.__cn.packKind(key).name;
      cell.appendChild(cv); cell.appendChild(cap);
      document.body.appendChild(cell);
    }
  }, KEYS);
  await wait(900);
  await page.screenshot({ path: path.resolve(__dirname, '..', 'build', 'v2-packfaces.png'), fullPage: true });
  console.log('errors', JSON.stringify(errors.slice(0, 5)));
  await browser.close();
})();
