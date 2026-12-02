// 货架权重审计：6 格 × N 次，统计四档占比、白名单外卡包、各卡包出现次数
const puppeteer = require('puppeteer-core');
const path = require('path');
const os = require('os');
const fs = require('fs');

const APP = 'file:///' + path.resolve(__dirname, '..', 'build', 'app_dbg.html').replace(/\\/g, '/');
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const wait = ms => new Promise(r => setTimeout(r, ms));
const N = Number(process.env.N || 500);

(async () => {
  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox',
      '--user-data-dir=' + os.tmpdir() + '/cnshelf_' + Date.now()],
  });
  const page = await browser.newPage();
  page.setDefaultTimeout(0);
  const errors = [];
  page.on('pageerror', e => errors.push(String(e.message).slice(0, 200)));
  await page.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await wait(2600);

  const r = await page.evaluate((N) => {
    const cn = window.__cn, cat = { normal: 0, blue: 0, purple: 0, gold: 0 }, per = {}, outside = [];
    const allowed = new Set(Object.values(cn.CN_SHELF).flat());
    let total = 0, sizes = {};
    for (let i = 0; i < N; i++) {
      const offers = cn.rollShelf();
      sizes[offers.length] = (sizes[offers.length] || 0) + 1;
      for (const o of offers) {
        const kind = String(o).split(':')[0];
        if (!allowed.has(kind)) outside.push(o);
        const shelf = cn.packKind(o).shelf || 'normal';
        cat[shelf] = (cat[shelf] || 0) + 1;
        per[kind] = (per[kind] || 0) + 1;
        total++;
      }
    }
    return { cat, per, total, outside: [...new Set(outside)], sizes, allowed: [...allowed] };
  }, N);

  const pct = v => (v / r.total * 100).toFixed(1) + '%';
  console.log('货架抽样', N, '次 ×6 格，合计', r.total, '个');
  console.log('档位占比：normal', pct(r.cat.normal), '| blue', pct(r.cat.blue), '| purple', pct(r.cat.purple), '| gold', pct(r.cat.gold));
  console.log('目标权重：normal 40% | blue 32% | purple 20% | gold 8%');
  console.log('格数分布', JSON.stringify(r.sizes));
  console.log('白名单外卡包', r.outside.length ? r.outside : '无');
  console.log('各卡包出现次数：');
  const entries = Object.entries(r.per).sort((a, b) => b[1] - a[1]);
  for (const [k, v] of entries) console.log('  ' + k.padEnd(16), v);
  const missing = r.allowed.filter(k => !r.per[k]);
  console.log('未出现', missing.length ? missing : '无');
  console.log('errors', errors.slice(0, 3));
  fs.writeFileSync(path.resolve(__dirname, '..', 'build', 'audit-shelf.json'), JSON.stringify(r, null, 1), 'utf8');
  await browser.close();
})();
