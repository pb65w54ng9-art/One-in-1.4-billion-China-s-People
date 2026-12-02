// 真机开包：从市场买一包并按界面流程翻完，验证 drawFromPack 兜底层不影响开包流程
const puppeteer = require('puppeteer-core');
const path = require('path');
const os = require('os');

const APP = 'file:///' + path.resolve(__dirname, '..', 'build', process.env.APP || 'app_dbg.html').replace(/\\/g, '/');
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const wait = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox',
      '--user-data-dir=' + os.tmpdir() + '/cnopen_' + Date.now()],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 430, height: 900, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e.message).slice(0, 200)));
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text().slice(0, 160)); });
  await page.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await wait(3000);

  const before = await page.evaluate(() => ({ keys: window.__cn.save.keys.length, screen: document.body.dataset.screen }));

  // 市场 → 点第一个卡包
  await page.evaluate(() => { const b = document.getElementById('marketButton'); b.hidden = false; b.click(); });
  await wait(1500);
  const offer = await page.evaluate(() => {
    const c = document.querySelector('#marketGrid canvas');
    return c ? c.dataset.mini : null;
  });
  await page.evaluate(() => {
    const list = [...document.querySelectorAll('button')].filter(b => b.offsetParent && !b.disabled);
    const pick = list.find(b => /免费领取|领取/.test(b.textContent));
    (pick || list[0]).click();
  });
  await wait(1600);
  // 指定要开的包（多张包走 drawPackRest 分支）
  const PACK = process.env.PACK || 'cn:5';
  await page.evaluate(pk => {
    const s = window.__cn.save;
    s.currentPack = pk; s.packs[pk] = (s.packs[pk] || 0) + 3;
  }, PACK);
  // 回主页，点中间的卡包
  await page.evaluate(() => document.getElementById('homeButton').click());
  await wait(1500);
  await page.evaluate(() => document.getElementById('pouch').click());
  await wait(2500);

  const opening = await page.evaluate(() => ({
    screen: document.body.dataset.screen,
    title: (document.querySelector('[data-screen="pack"] h2, .pack-title, #packTitle') || {}).textContent,
    buttons: [...document.querySelectorAll('button')].filter(b => b.offsetParent).map(b => b.textContent.trim()).slice(0, 12),
  }));

  // 连续点"撕开 / 下一张 / 收下"，直到回到主页或没有可点的主按钮
  const clicked = [];
  for (let i = 0; i < 40; i++) {
    const label = await page.evaluate(() => {
      const list = [...document.querySelectorAll('button')].filter(b => b.offsetParent && !b.disabled);
      const pick = list.find(b => /撕开|下一张|收下|继续|完成|好$/.test(b.textContent.trim()));
      if (!pick) return null;
      const t = pick.textContent.trim(); pick.click(); return t;
    });
    if (!label) break;
    clicked.push(label);
    await wait(900);
  }

  const after = await page.evaluate(() => ({
    keys: window.__cn.save.keys.length,
    screen: document.body.dataset.screen,
    lastTiers: window.__cn.save.keys.slice(-6).map(k => {
      const p = window.__cn.loadPerson(k); return p ? p.tier : null;
    }),
    nations: window.__cn.save.keys.slice(-6).map(k => { const p = window.__cn.loadPerson(k); return p ? p.nation : null; }),
  }));

  console.log(JSON.stringify({ offer, before, opening, clicked, after, errors: errors.slice(0, 6) }, null, 1));
  await browser.close();
})();
