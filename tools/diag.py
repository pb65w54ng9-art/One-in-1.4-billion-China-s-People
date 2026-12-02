#!/usr/bin/env python3
"""Inject a read-only diagnostic hook into any build artifact and report encodings."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

HOOK = '''
/* 诊断钩子（只读） */
window.__d={
  all:()=>HISTORICAL_ROWS_ALL.length,
  hr:()=>HISTORICAL_ROWS.length,
  hr0:()=>HISTORICAL_ROWS[0].slice(0,2),
  all0:()=>HISTORICAL_ROWS_ALL[0].slice(0,2),
  fame:()=>HISTORICAL_FAME_ORDER.length,
  fameAll:()=>HISTORICAL_FAME_ORDER_ALL.length,
  fam0:()=>HISTORICAL_FAME_ORDER.slice(0,4),
  ret:()=>retiredHistoricalIds.size,
  retHit:()=>{let n=0;for(const id of retiredHistoricalIds)if(historicalById.has(id))n++;return n;},
  fameHit:()=>{let n=0;for(const id of HISTORICAL_FAME_ORDER)if(historicalById.has(id))n++;return n;},
  idx:()=>HISTORICAL_FAME_INDEX.size,
  cn:()=>HISTORICAL_ROWS.filter(r=>r[11]==='CN').length,
  noncn:()=>HISTORICAL_ROWS.filter(r=>r[11]!=='CN'&&!retiredHistoricalIds.has(r[0])).length,
  draw:()=>drawId(),
  fo0:()=>HISTORICAL_FAME_ORDER_ALL.slice(0,3),
  fo1:()=>Array.isArray(HISTORICAL_FAME_ORDER_ALL)?'array':typeof HISTORICAL_FAME_ORDER_ALL,
  u0:()=>__u(136232504431),
  ordOf:n=>{const r=HISTORICAL_ROWS.find(x=>x[1]===n);return r?HISTORICAL_FAME_INDEX.get(r[0]):null;},
};
'''


def main():
    src = sys.argv[1]
    dst = sys.argv[2]
    html = open(src, encoding='utf-8').read()
    anchor = 'document.body.dataset.screen??=screen;'
    i = html.find(anchor)
    if i < 0:
        raise SystemExit('anchor missing')
    html = html[:i] + HOOK + '\n' + html[i:]
    open(dst, 'w', encoding='utf-8').write(html)
    print('wrote', dst)


if __name__ == '__main__':
    main()
