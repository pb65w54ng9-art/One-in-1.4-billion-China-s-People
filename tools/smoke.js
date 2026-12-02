// Headless smoke test for the built China edition.
// Launches local Edge against build/app.html, records console errors, and reports
// what the first screen actually renders.
const puppeteer = require('puppeteer-core');
const path = require('path');

const APP = 'file:///' + path.resolve(__dirname, '..', 'build', 'app.html').replace(/\\/g, '/');
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';

(async () => {
  const browser = await puppeteer.launch({
    executablePath: EDGE,
    headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox',
           '--window-size=430,900'],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 430, height: 900, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', e => errors.push('pageerror: ' + e.message + '\n' + (e.stack||'')));
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });

  await page.goto(APP, { waitUntil: 'load', timeout: 60000 });
  await new Promise(r => setTimeout(r, 3500));

  const info = await page.evaluate(() => {
    const title = document.getElementById('gameTitle')?.textContent?.trim();
    const tagline = document.getElementById('gameTagline')?.textContent?.trim();
    const tray = document.getElementById('tray')?.textContent?.trim();
    const body = document.body;
    const screen = body.dataset.screen;
    return { title, tagline, screen, trayLen: tray?.length || 0, trayText: tray?.slice(0, 120),
             h: document.documentElement.scrollHeight };
  });

  console.log(JSON.stringify(info, null, 1));
  await page.screenshot({ path: path.resolve(__dirname, '..', 'build', 'shot-home.png') });
  console.log('errors:', errors.length ? errors.slice(0, 8) : 'none');
  await browser.close();
})();
