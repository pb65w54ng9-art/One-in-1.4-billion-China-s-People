#!/usr/bin/env python3
"""Stage 1e: fetch P39 (position held) labels.

Used to tell a head of state / cabinet minister apart from a creative professional
who happens to carry the "politician" occupation tag (e.g. 梅兰芳).
Output: data/positions.json  {qid: [label, ...]}
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_people import sparql, qid  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, 'data', 'people_raw.json')
OUT = os.path.join(HERE, 'data', 'positions.json')

Q = """
SELECT ?p ?posLabel WHERE {
  VALUES ?p { %s }
  ?p wdt:P39 ?pos .
  ?pos rdfs:label ?posLabel FILTER(lang(?posLabel) IN ("zh-hans","zh-cn","zh"))
}
"""


def main():
    people = json.load(open(SRC, encoding='utf-8'))
    qids = [p['qid'] for p in people]
    out = {}
    for start in range(0, len(qids), 60):
        chunk = qids[start:start + 60]
        try:
            res = sparql(Q % ' '.join('wd:' + q for q in chunk), timeout=240)
        except Exception as exc:  # noqa: BLE001
            print('  fail', exc, file=sys.stderr)
            continue
        for r in res['results']['bindings']:
            out.setdefault(qid(r['p']['value']), set()).add(r['posLabel']['value'])
        if start % 600 == 0:
            print(f'  {start + len(chunk)}/{len(qids)}', flush=True)
        time.sleep(0.7)
    json.dump({k: sorted(v) for k, v in out.items()},
              open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('positions for', len(out), 'people')


if __name__ == '__main__':
    main()
