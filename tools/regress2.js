// 历史人物池的完整稀有度画像：逐个算出 tier，不抽样。
const puppeteer = require('puppeteer-core');
const path = require('path');

const APP = 'file:///' + path.resolve(__dirname, '..', 'build', process.env.APP || 'app.html').replace(/\\/g, '/');
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';

(async () => {
  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox'],
  });
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await new Promise(r => setTimeout(r, 3000));

  const out = await page.evaluate(() => {
    const cn = window.__cn;
    const tiers = [0, 0, 0, 0, 0];
    const nations = new Map();
    const nan = [];
    let n = 0, min = Infinity, max = -Infinity;
    const top = [];
    for (const row of cn.HR) {
      if (row[11] !== 'CN') continue;
      const it = cn.identityOf(row[0]);
      if (!it) { nan.push(['no-identity', row[1]]); continue; }
      const p = cn.snapshot(it, Math.min(it.maxAge, 30 * 12));
      if (!Number.isFinite(p.score) || !Number.isFinite(p.x)) { nan.push(['nan', row[1]]); continue; }
      n++;
      tiers[p.tier]++;
      nations.set(p.nation, (nations.get(p.nation) || 0) + 1);
      min = Math.min(min, p.score); max = Math.max(max, p.score);
      if (p.tier >= 3) top.push([row[1], p.tier, Math.round(p.score), p.role]);
    }
    return {
      n, tiers,
      share: tiers.map(t => +(t / n * 100).toFixed(2)),
      nations: [...nations.entries()].sort((a, b) => b[1] - a[1]),
      scoreRange: [Math.round(min), Math.round(max)],
      bad: nan.slice(0, 10), badCount: nan.length,
      urSample: top.filter(t => t[1] === 4).slice(0, 12),
      ssrCount: top.filter(t => t[1] === 3).length,
    };
  });

  console.log(JSON.stringify(out, null, 1));
  console.log('errors', errors.slice(0, 5));
  await browser.close();
})();
