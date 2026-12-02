#!/usr/bin/env python3
"""Stage 1b (v2): enrich QIDs with labels, dates, birthplace, gender, cause of death, occupations.

Keeps the authoritative birth/death/sitelinks from raw_people.json, adds:
  name_zh (prefers zh-hans), name_en, dates with precision, pob, gender,
  occ_qids, cod (cause of death labels), countries.
Also dumps data/occupations.json  (occ QID -> {label, count}) for the mapping step.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_people import sparql, qid  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, 'data', 'raw_people.json')
OUT = os.path.join(HERE, 'data', 'people_raw.json')
OCC = os.path.join(HERE, 'data', 'occupations.json')

QUERY = """
SELECT ?p ?zh ?zl ?en ?birth ?bprec ?death ?dprec ?pob ?pobLabel ?gender ?cntry ?codLabel ?occ WHERE {
  VALUES ?p { %s }
  OPTIONAL { ?p rdfs:label ?zh FILTER(lang(?zh) IN ("zh-hans","zh-cn","zh","zh-my","zh-sg"))
             BIND(lang(?zh) AS ?zl) }
  OPTIONAL { ?p rdfs:label ?en FILTER(lang(?en) = "en") }
  OPTIONAL { ?p wdt:P569 ?birth }
  OPTIONAL { ?p p:P569/psv:P569/wikibase:timePrecision ?bprec }
  OPTIONAL { ?p wdt:P570 ?death }
  OPTIONAL { ?p p:P570/psv:P570/wikibase:timePrecision ?dprec }
  OPTIONAL { ?p wdt:P19 ?pob . OPTIONAL { ?pob rdfs:label ?pobLabel FILTER(lang(?pobLabel) IN ("zh-hans","zh-cn","zh")) } }
  OPTIONAL { ?p wdt:P21 ?gender }
  OPTIONAL { ?p wdt:P27 ?cntry }
  OPTIONAL { ?p wdt:P509 ?cod . ?cod rdfs:label ?codLabel FILTER(lang(?codLabel) IN ("zh-hans","zh-cn","zh")) }
  OPTIONAL { ?p wdt:P106 ?occ }
}
"""

LANG_RANK = {'zh-hans': 0, 'zh-cn': 1, 'zh-my': 2, 'zh-sg': 3, 'zh': 4}


def main():
    raw = json.load(open(SRC, encoding='utf-8'))
    by_qid = {}
    for p in raw:
        by_qid.setdefault(p['qid'], dict(qid=p['qid'], sl=p['sl'],
                                         birth_raw=p['birth'], death_raw=p['death'],
                                         zh=None, zh_lang=None, en=None, pob=None, pob_label=None,
                                         gender=None, countries=set(), cod=set(),
                                         occ=set(), bprec=None, dprec=None))
    qids = list(by_qid)
    batch = 50
    for start in range(0, len(qids), batch):
        chunk = qids[start:start + batch]
        res = sparql(QUERY % ' '.join('wd:' + q for q in chunk), timeout=240)
        for r in res['results']['bindings']:
            rec = by_qid[qid(r['p']['value'])]
            if 'zh' in r:
                rank = LANG_RANK.get(r['zl']['value'], 9)
                cur = LANG_RANK.get(rec.get('zh_lang'), 99)
                if rec['zh'] is None or rank < cur:
                    rec['zh'] = r['zh']['value']
                    rec['zh_lang'] = r['zl']['value']
            if 'en' in r and not rec['en']:
                rec['en'] = r['en']['value']
            if 'birth' in r:
                rec['birth_raw'] = r['birth']['value']
            if 'bprec' in r:
                rec['bprec'] = int(r['bprec']['value'])
            if 'death' in r:
                rec['death_raw'] = r['death']['value']
            if 'dprec' in r:
                rec['dprec'] = int(r['dprec']['value'])
            if 'pob' in r:
                rec['pob'] = qid(r['pob']['value'])
            if 'pobLabel' in r:
                rec['pob_label'] = r['pobLabel']['value']
            if 'gender' in r:
                rec['gender'] = qid(r['gender']['value'])
            if 'cntry' in r:
                rec['countries'].add(qid(r['cntry']['value']))
            if 'codLabel' in r:
                rec['cod'].add(r['codLabel']['value'])
            if 'occ' in r:
                rec['occ'].add(qid(r['occ']['value']))
        print(f'  {start + len(chunk):>5}/{len(qids)}', flush=True)
        time.sleep(0.8)

    out = []
    occ_count = {}
    for rec in by_qid.values():
        for o in rec['occ']:
            occ_count[o] = occ_count.get(o, 0) + 1
        rec['countries'] = sorted(rec['countries'])
        rec['occ'] = sorted(rec['occ'])
        rec['cod'] = sorted(rec['cod'])
        out.append(rec)
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # occupation labels
    occ_qids = sorted(occ_count, key=lambda k: -occ_count[k])
    labels = {}
    for start in range(0, len(occ_qids), 150):
        chunk = occ_qids[start:start + 150]
        q = ('SELECT ?o ?l WHERE { VALUES ?o { %s } ?o rdfs:label ?l '
             'FILTER(lang(?l) = "zh-hans" || lang(?l) = "zh-cn" || lang(?l) = "zh") }')
        res = sparql(q % ' '.join('wd:' + o for o in chunk), timeout=180)
        for r in res['results']['bindings']:
            labels.setdefault(qid(r['o']['value']), r['l']['value'])
        time.sleep(0.8)
    occ_out = {o: {'label': labels.get(o), 'count': occ_count[o]} for o in occ_qids}
    json.dump(occ_out, open(OCC, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'saved {len(out)} people, {len(occ_out)} occupations')


if __name__ == '__main__':
    main()
