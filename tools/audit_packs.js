// 卡包概率审计：标称权重 vs 实测分布、展示档位、国籍、过滤器违例、兜底失败次数
const puppeteer = require('puppeteer-core');
const path = require('path');
const os = require('os');
const fs = require('fs');

const APP = 'file:///' + path.resolve(__dirname, '..', 'build', 'app_dbg.html').replace(/\\/g, '/');
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const wait = ms => new Promise(r => setTimeout(r, ms));
const N = Number(process.env.N || 400);

(async () => {
  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox',
      '--user-data-dir=' + os.tmpdir() + '/cnaudit2_' + Date.now()],
  });
  const page = await browser.newPage();
  page.setDefaultTimeout(0);
  const errors = [];
  page.on('pageerror', e => errors.push(String(e.message).slice(0, 200)));
  await page.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await wait(2600);

  const keys = await page.evaluate(() => Object.keys(window.__cn.PACK_KINDS).map(k => k + ':1'));
  const rows = [];
  for (const key of keys) {
    const r = await page.evaluate((key, N) => {
      const cn = window.__cn, t = [0, 0, 0, 0, 0], nations = {};
      let bad = 0, miss = 0;
      const kind = cn.packKind(key), f = kind.filter || null;
      const fits = p => {
        if (!f) return true;
        if (f.from !== undefined && ((f.from !== null && p.birth < f.from) || (f.to !== null && p.birth >= f.to))) return false;
        if (f.countries && !f.countries.includes(p.nation) && !(p.nation === '中国' && f.countries.includes('CN'))) return false;
        if (f.female !== undefined && p.female !== f.female) return false;
        if (f.age && (p.age < f.age[0] || p.age > f.age[1])) return false;
        if (f.test && !f.test(p)) return false;
        return true;
      };
      const t0 = performance.now();
      for (let i = 0; i < N; i++) {
        cn.resetKeys(); cn.save.draws = 3; cn.save.urPity = 0;
        cn.save.pity = { off: true }; cn.save.pitySR = { off: true };
        const p = cn.drawFromPack(key, undefined, 30).person;
        t[p.tier]++; nations[p.nation] = (nations[p.nation] || 0) + 1;
        if (!fits(p)) bad++;
        const want = cn.lastWant();
        if (want >= 0 && p.tier !== want) miss++;
      }
      const w = kind.famous ? null : kind.weights;
      const sum = w ? w.reduce((a, b) => a + b, 0) : 0;
      return {
        key, name: kind.name, shelf: kind.shelf || 'normal', n: N, tiers: t,
        weights: w, expected: w ? w.map(x => x / sum * 100) : null,
        shown: cn.packTiers(key), nations, bad, miss,
        famous: kind.famous || null,
        ms: Math.round(performance.now() - t0),
      };
    }, key, N);
    rows.push(r);
    process.stdout.write('.');
  }
  console.log('');

  rows.sort((a, b) => (a.shelf + a.key).localeCompare(b.shelf + b.key));
  const L = [];
  L.push('| 卡包 | key | 货架 | 展示档位 | 标称 N/R/SR/SSR/UR | 实测 N/R/SR/SSR/UR | 最大偏差 | 国籍 | 过滤违例 | 兜底失败 |');
  L.push('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |');
  let worst = { key: '', d: 0 };
  for (const r of rows) {
    const got = r.tiers.map(v => v / r.n * 100);
    let exp, expStr;
    if (r.expected) {
      exp = r.expected; expStr = exp.map(v => v.toFixed(1)).join('/');
    } else {
      exp = null;
      expStr = r.famous.regularTiers.map(t => 'T' + t).join('+') + ' +UR ' + (r.famous.urChance * 100) + '%';
    }
    let d = 0;
    if (exp) exp.forEach((e, i) => { const dd = Math.abs(got[i] - e); if (dd > d) d = dd; });
    if (d > worst.d) worst = { key: r.key + ' ' + r.name, d };
    const nat = Object.keys(r.nations).join(',');
    L.push('| ' + [r.name, r.key, r.shelf, r.shown.join(''), expStr,
      got.map(v => v.toFixed(1)).join('/'),
      exp ? d.toFixed(1) + 'pp' : '—',
      nat, r.bad, r.miss].join(' | ') + ' |');
  }
  L.push('');
  L.push('最大偏差：' + worst.key + ' ' + worst.d.toFixed(1) + 'pp（N=' + N + '，二项 σ≈' +
    (100 * Math.sqrt(0.8 * 0.2 / N)).toFixed(2) + 'pp 量级）');
  L.push('errors: ' + JSON.stringify(errors.slice(0, 5)));
  console.log(L.join('\n'));
  fs.writeFileSync(path.resolve(__dirname, '..', 'build', 'audit-table.md'), L.join('\n') + '\n', 'utf8');
  await browser.close();
})();
