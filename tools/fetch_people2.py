#!/usr/bin/env python3
"""Stage 1a (v2): balanced candidate set for a China edition.

Group A  1840-1949 with >=5 sitelinks  -> 近现代历史人物（厚重）
Group B  1950-    with >=20 sitelinks  -> 当代顶级名人（精选）

Rationale: a flat sitelinks>=10 filter is 73% living pop celebrities; splitting by era
keeps the historical backbone while still covering contemporary fame.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_people import sparql, qid  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'data', 'raw_people.json')

GROUPS = [
    ('A', 'YEAR(?birth) < 1950 && ?sl >= 5'),
    ('B', 'YEAR(?birth) >= 1950 && ?sl >= 20'),
]

QUERY = """
SELECT ?p ?birth ?death ?sl WHERE {
  { ?p wdt:P27 wd:Q148 } UNION { ?p wdt:P27 wd:Q865 } UNION { ?p wdt:P27 wd:Q8733 }
  ?p wdt:P31 wd:Q5; wdt:P569 ?birth; wikibase:sitelinks ?sl.
  FILTER(YEAR(?birth) >= 1840)
  FILTER(%s)
  OPTIONAL { ?p wdt:P570 ?death }
} ORDER BY DESC(?sl) LIMIT %d OFFSET %d
"""


def fetch_group(cond, page=500):
    rows_out, offset = [], 0
    while True:
        res = sparql(QUERY % (cond, page, offset), timeout=240)
        rows = res['results']['bindings']
        if not rows:
            break
        for r in rows:
            rows_out.append({'qid': qid(r['p']['value']), 'birth': r['birth']['value'],
                             'death': r.get('death', {}).get('value'),
                             'sl': int(r['sl']['value'])})
        print(f'    offset {offset:>4} rows {len(rows):>3} total {len(rows_out)}', flush=True)
        if len(rows) < page:
            break
        offset += page
        time.sleep(1.0)
    return rows_out


def main():
    seen, merged = set(), []
    for tag, cond in GROUPS:
        print(f'group {tag}: {cond}')
        got = fetch_group(cond)
        new = 0
        for rec in got:
            if rec['qid'] in seen:
                continue
            seen.add(rec['qid'])
            merged.append(rec)
            new += 1
        print(f'  group {tag}: {len(got)} fetched, {new} new', flush=True)
    json.dump(merged, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'saved {len(merged)} -> {OUT}')


if __name__ == '__main__':
    main()
