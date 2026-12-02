#!/usr/bin/env python3
"""Stage 1a: pull Chinese (incl. HK/Macau/Taiwan) people born >= 1840 from Wikidata.

Output: data/raw_people.json  -- list of {qid, birth, death, sl}
Strategy: SQL-free SPARQL with ORDER BY sitelinks DESC + LIMIT/OFFSET paging.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

ENDPOINT = 'https://query.wikidata.org/sparql'
UA = 'ChinaEditionBuilder/1.0 (local personal project; contact: local)'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'data', 'raw_people.json')

QUERY = """
SELECT ?p ?birth ?death ?sl WHERE {
  { ?p wdt:P27 wd:Q148 } UNION { ?p wdt:P27 wd:Q865 } UNION { ?p wdt:P27 wd:Q8733 }
  ?p wdt:P31 wd:Q5; wdt:P569 ?birth; wikibase:sitelinks ?sl.
  FILTER(YEAR(?birth) >= 1840)
  FILTER(?sl >= %d)
  OPTIONAL { ?p wdt:P570 ?death }
} ORDER BY DESC(?sl) LIMIT %d OFFSET %d
"""


def sparql(query, tries=5, timeout=180):
    data = urllib.parse.urlencode({'query': query, 'format': 'json'}).encode()
    for attempt in range(tries):
        req = urllib.request.Request(
            ENDPOINT, data=data,
            headers={'User-Agent': UA, 'Accept': 'application/sparql-results+json',
                     'Content-Type': 'application/x-www-form-urlencoded'})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode('utf-8'))
        except Exception as exc:  # noqa: BLE001
            wait = 5 * (attempt + 1)
            print(f'  retry {attempt + 1}/{tries} after {wait}s: {exc}', file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError('SPARQL failed after retries')


def qid(uri):
    return uri.rsplit('/', 1)[-1]


def main():
    min_links = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    page = 400
    out = []
    offset = 0
    while True:
        q = QUERY % (min_links, page, offset)
        res = sparql(q)
        rows = res['results']['bindings']
        if not rows:
            break
        for r in rows:
            out.append({
                'qid': qid(r['p']['value']),
                'birth': r['birth']['value'],
                'death': r.get('death', {}).get('value'),
                'sl': int(r['sl']['value']),
            })
        print(f'  offset {offset:>5}  got {len(rows):>4}  total {len(out)}', flush=True)
        if len(rows) < page:
            break
        offset += page
        time.sleep(1.2)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False)
    print(f'saved {len(out)} rows -> {OUT}')


if __name__ == '__main__':
    main()
