// Regression: draw 200k people in-page and report tier distribution + name samples.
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
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(APP, { waitUntil: 'load', timeout: 60000 });
  await new Promise(r => setTimeout(r, 2500));

  const out = await page.evaluate((N) => {
    const cn = window.__cn;
    const tiers = [0, 0, 0, 0, 0];
    const names = new Map();
    const places = new Map();
    const roles = new Map();
    let born = [9, 9];
    for (let i = 0; i < N; i++) {
      // uniform random id in the population space, same as a real ticket
      const id = 1 + Math.floor(Math.random() * 99_999_999_999);
      const p = cn.drawPerson(id);
      tiers[p.tier]++;
      names.set(p.name, (names.get(p.name) || 0) + 1);
      places.set(p.nation, (places.get(p.nation) || 0) + 1);
      roles.set(p.role, (roles.get(p.role) || 0) + 1);
      born[0] = Math.min(born[0], p.year);
      born[1] = Math.max(born[1], p.year);
    }
    const share = tiers.map(t => +(t / N * 100).toFixed(4));
    const top = [...names.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8);
    return {
      tiers, share, total: cn.TOTAL, rows: cn.rows, active: cn.active,
      nations: [...places.entries()].sort((a, b) => b[1] - a[1]).slice(0, 5),
      roleCount: roles.size, yearRange: born, topNames: top,
      sampleNames: [...names.keys()].slice(0, 12),
    };
  }, Number(process.env.N || 200000));

  console.log(JSON.stringify(out, null, 1));
  console.log('errors', errors.slice(0, 5));
  await browser.close();
})();
