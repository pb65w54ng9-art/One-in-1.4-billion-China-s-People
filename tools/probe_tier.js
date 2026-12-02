// 档位漂移诊断：记录"掷出的档位"与"实际给出的档位"，并统计 REGIONAL_RESERVES 的余量
const puppeteer = require('puppeteer-core');
const path = require('path');
const os = require('os');

const APP = 'file:///' + path.resolve(__dirname, '..', 'build', 'app_dbg.html').replace(/\\/g, '/');
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const wait = ms => new Promise(r => setTimeout(r, ms));
const N = Number(process.env.N || 800);

(async () => {
  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox',
      '--user-data-dir=' + os.tmpdir() + '/cntier_' + Date.now()],
  });
  const page = await browser.newPage();
  page.setDefaultTimeout(0);
  const errors = [];
  page.on('pageerror', e => errors.push(String(e.message).slice(0, 300)));
  await page.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await wait(2600);

  const reserve = await page.evaluate(() => {
    const cn = window.__cn, R = cn.REGIONAL_RESERVES;
    return R.map((tier, t) => tier.map((g, gi) => (Array.isArray(g[0]) ? g.reduce((s, l) => s + l.length, 0) : g.length)));
  });
  console.log('REGIONAL_RESERVES 各档各组余量（档位 × 出生组）');
  reserve.forEach((row, t) => console.log('  tier' + t, row.join('\t'), 'total', row.reduce((a, b) => a + b, 0)));

  const hist = await page.evaluate(() => {
    const cn = window.__cn, out = [];
    for (let t = 0; t < cn.HISTORICAL_TIERS.length; t++) out.push(cn.HISTORICAL_TIERS[t].length);
    return out;
  });
  console.log('HISTORICAL_TIERS 各档条目', hist.join('\t'));

  for (const key of ['base:1', 'cn:1', 'rare:1', 'gold:1', 'superRare:1', 'mega:1', 'ancient:1']) {
    const r = await page.evaluate((key, N) => {
      const cn = window.__cn, kind = cn.packKind(key);
      const roll = [0, 0, 0, 0, 0], got = [0, 0, 0, 0, 0];
      let mismatch = 0;
      for (let i = 0; i < N; i++) {
        cn.resetKeys(); cn.save.draws = 3; cn.save.urPity = 0; cn.save.pity = { off: true }; cn.save.pitySR = { off: true };
        const want = cn.rollCardTier(kind.weights);
        const p = cn.drawFromPack(key, undefined, 30).person;
        roll[want]++; got[p.tier]++;
        if (p.tier !== want) mismatch++;
      }
      const pct = a => a.map(v => (v / N * 100).toFixed(1)).join('/');
      return { key, roll: pct(roll), got: pct(got), mismatch: (mismatch / N * 100).toFixed(1) + '%' };
    }, key, N);
    console.log(r.key.padEnd(12), 'roll', r.roll, '| got', r.got, '| 错档', r.mismatch);
  }
  console.log('errors', errors.slice(0, 5));
  await browser.close();
})();
