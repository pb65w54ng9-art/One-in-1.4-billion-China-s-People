// Interaction test: tear a pack open, then visit 图鉴 / 奖杯 / 市场.
const puppeteer = require('puppeteer-core');
const path = require('path');

const APP = 'file:///' + path.resolve(__dirname, '..', 'build', 'app.html').replace(/\\/g, '/');
const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const OUT = p => path.resolve(__dirname, '..', 'build', p);
const wait = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox'],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 430, height: 900, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message + '\n' + (e.stack || '').split('\n')[1]));
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  await page.goto(APP, { waitUntil: 'load', timeout: 60000 });
  await wait(2500);

  const pouch = await page.$('#pouch');
  const box = pouch ? await pouch.boundingBox() : null;
  console.log('pouch box', box);
  if (box) {
    const y = box.y + box.height * 0.12;
    await page.mouse.move(box.x + box.width * 0.25, y);
    await page.mouse.down();
    for (let i = 1; i <= 12; i++) {
      await page.mouse.move(box.x + box.width * (0.25 + 0.06 * i), y + i * 2);
      await wait(25);
    }
    await page.mouse.up();
  }
  await wait(4000);
  await page.screenshot({ path: OUT('shot-card.png') });

  const card = await page.evaluate(() => {
    const t = document.body.innerText.replace(/\n+/g, ' | ');
    return { screen: document.body.dataset.screen, text: t.slice(0, 700) };
  });
  console.log(JSON.stringify(card, null, 1));

  // flip to a second card if the stack has one
  await page.evaluate(() => {
    const stack = document.getElementById('cardStack');
    if (stack) stack.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }));
  });
  await wait(1200);

  // visit the other screens through the dock
  for (const [id, shot] of [['binderButton', 'shot-binder.png'], ['trophyButton', 'shot-trophy.png']]) {
    const el = await page.$('#' + id);
    if (!el) { console.log('missing', id); continue; }
    await el.click();
    await wait(1500);
    await page.screenshot({ path: OUT(shot) });
    console.log(id, 'ok');
  }

  console.log('errors', errors.slice(0, 6));
  await browser.close();
})();
