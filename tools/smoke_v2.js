// v2 冒烟：报错、底部栏、货架白名单、齐心页渲染
const puppeteer = require('puppeteer-core');
const path = require('path');
const os = require('os');

const APP = 'file:///' + path.resolve(__dirname, '..', 'build', process.env.APP || 'app.html').replace(/\\/g, '/');
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const wait = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox',
      '--user-data-dir=' + os.tmpdir() + '/cnv2_' + Date.now()],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 430, height: 900, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e.message).slice(0, 200)));
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text().slice(0, 160)); });
  await page.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await wait(3000);

  const dock = await page.evaluate(() => [...document.querySelectorAll('.home-entries .entry')]
    .map(b => ({ id: b.id, text: b.textContent.trim(), hidden: !!b.hidden })));
  const cols = await page.evaluate(() => getComputedStyle(document.querySelector('.home-entries')).gridTemplateColumns);

  // 打开市场
  await page.evaluate(() => { const b = document.getElementById('marketButton'); b.hidden = false; b.click(); });
  await wait(1800);
  const market = await page.evaluate(() => ({
    offers: [...document.querySelectorAll('#marketGrid canvas')].map(c => c.dataset.mini),
    names: [...document.querySelectorAll('#marketGrid .offer-name')].map(e => e.textContent.trim()),
  }));
  await page.screenshot({ path: path.resolve(__dirname, '..', 'build', 'v2-market.png') });

  // 打开齐心
  await page.evaluate(() => document.getElementById('craftButton').click());
  await wait(1600);
  const craft = await page.evaluate(() => ({
    visible: !document.getElementById('craftView').hidden,
    screen: document.body.dataset.screen,
    count: document.getElementById('craftCount').textContent,
    pool: document.getElementById('craftPool').textContent.trim(),
    rows: [...document.querySelectorAll('#craftView .craft-row')].map(r => r.textContent.replace(/\s+/g, ' ').trim()),
    canvases: document.querySelectorAll('#craftPacks canvas').length,
  }));
  await page.screenshot({ path: path.resolve(__dirname, '..', 'build', 'v2-craft.png') });

  console.log(JSON.stringify({ dock, cols, market, craft, errors: errors.slice(0, 6) }, null, 1));
  await browser.close();
})();
