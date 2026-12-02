#!/usr/bin/env python3
"""Resolve the birthplace province of the 172 Chinese figures already in the parent game.

Their rows carry place='中国'; mapping them to provinces keeps the 走遍/同乡会 trophies coherent.
Output: data/original_places.json  {qid: '省'}
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_people import sparql, qid  # noqa: E402
from resolve_places import normalise  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'data', 'original_places.json')

Q = """
SELECT ?p ?pob ?pobLabel ?ancLabel WHERE {
  VALUES ?p { %s }
  ?p wdt:P19 ?pob .
  OPTIONAL { ?pob rdfs:label ?pobLabel FILTER(lang(?pobLabel) IN ("zh-hans","zh-cn","zh")) }
  OPTIONAL { ?pob wdt:P131+ ?anc . ?anc rdfs:label ?ancLabel FILTER(lang(?ancLabel) IN ("zh-hans","zh-cn","zh")) }
}
"""


def main():
    original = json.load(open(os.path.join(HERE, 'build', 'original_data.json'), encoding='utf-8'))
    rows = [r for r in original['rows'] if r[11] in ('CN', 'TW', 'HK', 'MO') and r[14]]
    qids = sorted({r[14] for r in rows})
    labels = {r[14]: r[1] for r in rows}
    found = {}
    for start in range(0, len(qids), 40):
        chunk = qids[start:start + 40]
        res = sparql(Q % ' '.join('wd:' + q for q in chunk), timeout=180)
        for b in res['results']['bindings']:
            person = qid(b['p']['value'])
            prov = normalise(b['ancLabel']['value']) if 'ancLabel' in b else None
            if prov and person not in found:
                found[person] = prov
        time.sleep(0.7)
    json.dump(found, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f'resolved {len(found)}/{len(qids)}')
    missing = [labels[q] for q in qids if q not in found]
    print('unresolved:', '、'.join(missing[:30]))


if __name__ == '__main__':
    main()
