// 卡包概率审计：每包 N 抽，逐抽重置，统计档位分布与国籍
const puppeteer = require('puppeteer-core');
const path = require('path');
const os = require('os');

const APP = 'file:///' + path.resolve(__dirname, '..', 'build', process.env.APP || 'app_dbg.html').replace(/\\/g, '/');
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const wait = ms => new Promise(r => setTimeout(r, ms));
const N = Number(process.env.N || 400);

const KEYS = [
  'base:1', 'cn:1', 'cnRare:1', 'rare:1', 'gold:1', 'superRare:1', 'mega:1',
  'ancient:1', 'antiquity:1', 'medieval:1', 'earlymodern:1', 'modern:1',
  'ancientRare:1', 'antiquityRare:1', 'medievalRare:1', 'earlymodernRare:1', 'modernRare:1',
  'kid:1', 'youth:1', 'elder:1', 'women:1', 'men:1', 'genius:1', 'beauty:1',
  'lucky:1', 'strong:1', 'happy:1', 'warrior:1',
  'past:1', 'namesake:1', 'famous:1', 'goldFamous:1',
];

(async () => {
  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox',
      '--user-data-dir=' + os.tmpdir() + '/cnaudit_' + Date.now()],
  });
  const page = await browser.newPage();
  page.setDefaultTimeout(0);
  const errors = [];
  page.on('pageerror', e => errors.push(String(e.message).slice(0, 200)));
  await page.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await wait(2600);

  const rows = [];
  for (const key of KEYS) {
    const r = await page.evaluate((key, N) => {
      const cn = window.__cn, t = [0, 0, 0, 0, 0], nations = {};
      const t0 = performance.now();
      for (let i = 0; i < N; i++) {
        cn.resetKeys(); cn.save.draws = 1; cn.save.urPity = 0;
        const got = cn.drawOne(key);
        t[got.tier]++;
        nations[got.nation] = (nations[got.nation] || 0) + 1;
      }
      const kind = cn.packKind(key);
      const w = kind.famous ? null : kind.weights;
      const sum = w ? w.reduce((a, b) => a + b, 0) : 0;
      return {
        key, n: N, tiers: t,
        weights: w, expected: w ? w.map(x => +(x / sum * 100).toFixed(1)) : null,
        shown: cn.packTiers(key), nations,
        ms: Math.round(performance.now() - t0),
      };
    }, key, N);
    rows.push(r);
    console.log(key.padEnd(14), 'tiers', r.tiers.join('/'), 'nations', JSON.stringify(r.nations), r.ms + 'ms');
  }

  console.log('\n=== 汇总（百分比）===');
  console.log('key\tN\tR\tSR\tSSR\tUR\t标称\t展示');
  for (const r of rows) {
    const pct = r.tiers.map(v => (v / r.n * 100).toFixed(1));
    console.log([r.key, ...pct, r.expected ? r.expected.join('/') : 'famous', r.shown.join('')].join('\t'));
  }
  console.log('errors', errors.slice(0, 5));
  await browser.close();
})();
