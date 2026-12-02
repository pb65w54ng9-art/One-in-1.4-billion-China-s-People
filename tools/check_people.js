const puppeteer = require('puppeteer-core');
const path = require('path');
const target = process.argv[2] || 'build/app_diag.html';
const APP = 'file:///' + path.resolve('E:/AI产出/十四亿分之一', target).replace(/\\/g, '/');
const NAMES = ['毛泽东', '鲁迅', '钱学森', '李白', '杜甫', '苏轼', '孔子', '袁隆平', '邓丽君', '李安',
  '郎朗', '成龙', '姚明', '刘翔', '莫言', '张艺谋', '蔡依林', '周杰伦', '屠呦呦', '杨振宁',
  '蒋介石', '孙中山', '康有为', '詹天佑', '聂耳', '梅兰芳', '费孝通', '华罗庚'];
(async () => {
  const b = await puppeteer.launch({
    executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    headless: 'new',
    args: ['--allow-file-access-from-files', '--disable-gpu', '--no-sandbox'],
  });
  const p = await b.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto(APP, { waitUntil: 'load', timeout: 120000 });
  await new Promise(r => setTimeout(r, 3000));
  const out = await p.evaluate(names => {
    const rows = [];
    for (const n of names) {
      const d = __cn.byName(n);
      if (!d) { rows.push([n, 'MISSING']); continue; }
      const bad = [];
      if (!Number.isFinite(d.score)) bad.push('scoreNaN');
      if (!Number.isFinite(d.age)) bad.push('ageNaN');
      for (const a of d.attrs) if (!Number.isFinite(a[1])) bad.push('attrNaN:' + a[0]);
      rows.push([n, d.role, d.year, d.age, d.tier, Math.round(d.score), d.attrs.map(a => a[1]).join('/'),
        d.tags.length, bad.join(',')]);
    }
    return JSON.stringify(rows);
  }, NAMES);
  console.log(out);
  console.log('errors', errs.slice(0, 3));
  await b.close();
})();
