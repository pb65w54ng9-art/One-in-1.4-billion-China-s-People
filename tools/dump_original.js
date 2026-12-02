// Evaluate the parent's data literals and dump them as JSON for the Python pipeline.
const fs = require('fs');
const path = require('path');
const root = path.resolve(__dirname, '..');
const html = fs.readFileSync(path.join(root, 'source', 'original.html'), 'utf8');

function literal(marker) {
  const i = html.indexOf(marker);
  if (i < 0) throw new Error('not found: ' + marker);
  let j = html.indexOf('=', i) + 1;
  while (' \t\r\n'.includes(html[j])) j++;
  const open = html[j], close = open === '[' ? ']' : '}';
  let depth = 0, q = null;
  for (let k = j; k < html.length; k++) {
    const c = html[k];
    if (q) { if (c === '\\') { k++; continue; } if (c === q) q = null; continue; }
    if (c === '"' || c === "'" || c === '`') { q = c; continue; }
    if (c === open) depth++;
    else if (c === close) { depth--; if (!depth) return html.slice(j, k + 1); }
  }
  throw new Error('unterminated ' + marker);
}

const PRELUDE = 'const BUFFETT_ID=100000000001,CHIANG_ID=88202537867;';
const ev = code => eval(PRELUDE + ';(' + code + ')');
const rows = ev(literal('const HISTORICAL_ROWS_ALL'));
const out = {
  rows,
  fameOrder: ev(literal('const HISTORICAL_FAME_ORDER_ALL')),
  occCodes: ev(literal('const HISTORICAL_OCCUPATION_CODES_ALL')),
  retired: ev(literal('const RETIRED_HISTORICAL_IDS')),
  occNames: ev(literal('const HISTORICAL_OCCUPATION_NAMES')),
  profiles: ev(literal('const HISTORICAL_PROFILES')),
};
fs.mkdirSync(path.join(root, 'build'), { recursive: true });
fs.writeFileSync(path.join(root, 'build', 'original_data.json'), JSON.stringify(out));
console.log('rows', rows.length, 'fame', out.fameOrder.length, 'codes', out.occCodes.length,
  'retired', out.retired.length, 'occNames', out.occNames.length,
  'profiles', Object.keys(out.profiles).length);
