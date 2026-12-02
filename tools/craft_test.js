// 齐心实机测试：塞卡 → 合成人物 → 合成卡包 → 校验存档与奖杯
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
      '--user-data-dir=' + os.tmpdir() + '/cncraft_' + Date.now()],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 430, height: 900, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e.message).slice(0, 200)));
  await page.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await wait(2600);

  const seeded = await page.evaluate(() => {
    const cn = window.__cn;
    cn.resetKeys();
    for (let i = 0; i < 320; i++) {
      const r = cn.drawOne('base:1');
      if (r.key && !cn.save.keys.includes(r.key)) cn.save.keys.push(r.key);
    }
    const out = cn.seed(80);
    const byTier = [0, 0, 0, 0, 0];
    for (const k of cn.save.keys) byTier[cn.loadPerson(k).tier]++;
    return { n: cn.save.keys.length, byTier };
  });

  const before = await page.evaluate(() => ({
    keys: window.__cn.save.keys.length,
    packs: JSON.parse(JSON.stringify(window.__cn.save.packs)),
    ur: window.__cn.save.keys.filter(k => window.__cn.loadPerson(k).tier === 4).length,
  }));

  // 打开齐心
  await page.evaluate(() => document.getElementById('craftButton').click());
  await wait(1400);
  await page.screenshot({ path: path.resolve(__dirname, '..', 'build', 'v2-craft-full.png') });

  // 点「N×10 → R」
  const clickState = await page.evaluate(() => {
    const btn = document.getElementById('craft-c1');
    const state = { disabled: btn.disabled, label: btn.textContent };
    if (!btn.disabled) btn.click();
    return state;
  });
  await wait(900);
  const afterCard = await page.evaluate(() => ({
    keys: window.__cn.save.keys.length,
    dialog: document.getElementById('dialog').open,
    title: document.getElementById('dialogTitle').textContent,
    last: window.__cn.loadPerson(window.__cn.save.keys[window.__cn.save.keys.length - 1]).tier,
    merged: (window.__cn.save.merged || []).length,
  }));
  await page.screenshot({ path: path.resolve(__dirname, '..', 'build', 'v2-craft-result.png') });
  await page.evaluate(() => document.getElementById('dialog').close());
  await wait(400);

  // 点「N×12 → 基础包×5」
  const packClick = await page.evaluate(() => {
    const btn = document.getElementById('craft-p1');
    const state = { disabled: btn.disabled, label: btn.textContent };
    if (!btn.disabled) btn.click();
    return state;
  });
  await wait(900);
  const afterPack = await page.evaluate(() => ({
    keys: window.__cn.save.keys.length,
    packs: JSON.parse(JSON.stringify(window.__cn.save.packs)),
    dialog: document.getElementById('dialog').open,
    title: document.getElementById('dialogTitle').textContent,
    stored: !!localStorage.getItem('cn14-archive-1'),
  }));
  await page.evaluate(() => document.getElementById('dialog').close());

  // 奖杯不回退：统计能与存档里的 merged 对上
  const trophy = await page.evaluate(() => {
    const cn = window.__cn;
    const t = document.querySelectorAll('#trophyList .trophy-row').length;
    document.getElementById('trophyButton').click();
    return new Promise(r => setTimeout(() => r({
      rows: document.querySelectorAll('#trophyList .trophy-row').length,
      count: document.getElementById('trophyCount').textContent.replace(/\s+/g, ' ').trim(),
    }), 900));
  });
  await page.screenshot({ path: path.resolve(__dirname, '..', 'build', 'v2-trophy.png') });

  console.log(JSON.stringify({ seeded, before, clickState, afterCard, packClick, afterPack, trophy, errors: errors.slice(0, 6) }, null, 1));
  await browser.close();
})();
