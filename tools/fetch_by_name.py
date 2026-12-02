#!/usr/bin/env python3
"""Stage 1e: supplementary fetch for a hand-curated list of names.

Reads  data/extra_names.txt   (one simplified-Chinese name per line)
Writes data/extra_raw.json    (same schema as people_raw.json)
       merges new QIDs into data/occ + data/place_cache.json + data/positions.json

Name resolution goes through Wikidata labels/aliases in any Chinese variant, so
simplified and traditional spellings both land on the same item.
"""
import json
import os
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_people import sparql, qid  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, 'data')
NAMES = os.path.join(DATA, 'extra_names.txt')
OUT = os.path.join(DATA, 'extra_raw.json')

LANGS = ['zh', 'zh-hans', 'zh-cn', 'zh-sg', 'zh-my', 'zh-hant', 'zh-tw', 'zh-hk']

# 简体字形与 Wikidata 标签对不上的几位，直接给 QID
MANUAL_QID = {
    '钱钟书': 'Q559750',
    '茅以升': 'Q6753608',
    '徐复观': 'Q3571061',
    '席慕蓉': 'Q4251261',
}

# 直接拿带语言标签的字面量去匹配索引，比 FILTER(STR(?l)=?n) 快几个数量级
RESOLVE_LABEL = """
SELECT ?p ?n ?sl WHERE {
  VALUES ?n { %s }
  ?p rdfs:label ?n .
  ?p wdt:P31 wd:Q5 .
  OPTIONAL { ?p wikibase:sitelinks ?sl }
}
"""

RESOLVE_ALIAS = """
SELECT ?p ?n ?sl WHERE {
  VALUES ?n { %s }
  ?p skos:altLabel ?n .
  ?p wdt:P31 wd:Q5 .
  OPTIONAL { ?p wikibase:sitelinks ?sl }
}
"""

DETAILS = """
SELECT ?p ?zh ?zl ?en ?birth ?bprec ?death ?dprec ?pob ?pobLabel ?gender ?cntry ?codLabel ?occ ?sl WHERE {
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
  OPTIONAL { ?p wikibase:sitelinks ?sl }
}
"""

POSITIONS = """
SELECT ?p ?posLabel WHERE {
  VALUES ?p { %s }
  ?p wdt:P39 ?pos .
  ?pos rdfs:label ?posLabel FILTER(lang(?posLabel) IN ("zh-hans","zh-cn","zh"))
}
"""

PLACES = """
SELECT ?pob ?ancLabel WHERE {
  VALUES ?pob { %s }
  ?pob wdt:P131+ ?anc .
  ?anc rdfs:label ?ancLabel FILTER(lang(?ancLabel) IN ("zh-hans","zh-cn","zh"))
}
"""

LANG_RANK = {'zh-hans': 0, 'zh-cn': 1, 'zh-my': 2, 'zh-sg': 3, 'zh': 4}
PROVINCES = [
    '北京', '天津', '河北', '山西', '内蒙古', '辽宁', '吉林', '黑龙江', '上海', '江苏',
    '浙江', '安徽', '福建', '江西', '山东', '河南', '湖北', '湖南', '广东', '广西',
    '海南', '重庆', '四川', '贵州', '云南', '西藏', '陕西', '甘肃', '青海', '宁夏',
    '新疆', '香港', '澳门', '台湾',
]
ALIAS = {'內蒙古': '内蒙古', '黑龍江': '黑龙江', '陝西': '陕西', '遼寧': '辽宁',
         '廣東': '广东', '廣西': '广西', '貴州': '贵州', '雲南': '云南',
         '江蘇': '江苏', '安徽': '安徽', '福建': '福建', '江西': '江西',
         '山東': '山东', '河南': '河南', '河北': '河北', '山西': '山西',
         '甘肅': '甘肃', '青海': '青海', '吉林': '吉林', '臺灣': '台湾',
         '澳門': '澳门', '陝': '陕西'}
STRIP = ['特别行政区', '特別行政區', '维吾尔自治区', '壯族自治區', '壮族自治区',
         '回族自治区', '自治区', '自治區', '省', '市']


def normalise(label):
    if not label:
        return None
    t = label.split('（')[0].split('(')[0].strip()
    t = t.replace('中華人民共和國', '').replace('中华人民共和国', '').strip()
    for suf in STRIP:
        if t.endswith(suf) and len(t) > len(suf):
            t = t[:-len(suf)]
            break
    for p in PROVINCES:
        if t == p or t.startswith(p):
            return p
    for k, v in ALIAS.items():
        if t.startswith(k):
            return v
    return None


def load(path, default):
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    return default


def resolve(names):
    """同名条目取跨语言条目最多的一条，避免"杨杰"落到明代那位身上。"""
    best = {}

    def take(res):
        for r in res['results']['bindings']:
            name = r['n']['value']
            q = qid(r['p']['value'])
            sl = int(r['sl']['value']) if 'sl' in r else 0
            if name not in best or sl > best[name][1]:
                best[name] = (q, sl)

    for start in range(0, len(names), 60):
        chunk = [n for n in names[start:start + 60]]
        vals = ' '.join('"%s"@%s' % (n, l) for n in chunk for l in LANGS)
        take(sparql(RESOLVE_LABEL % vals, timeout=240))
        left = [n for n in chunk if n not in best]
        if left:
            vals = ' '.join('"%s"@%s' % (n, l) for n in left for l in LANGS)
            take(sparql(RESOLVE_ALIAS % vals, timeout=240))
        print(f'  resolve {start + len(chunk):>4}/{len(names)}  hit {len(best)}', flush=True)
        time.sleep(0.6)
    return {k: v[0] for k, v in best.items()}


def main():
    names = []
    for line in open(NAMES, encoding='utf-8'):
        line = line.split('#')[0].strip()
        if line:
            names.extend(line.split())
    names = list(dict.fromkeys(names))
    print('names', len(names))

    found = resolve(names)
    unresolved = [n for n in names if n not in found]
    print('resolved', len(found), 'unresolved', len(unresolved))
    if unresolved:
        print('UNRESOLVED:', ' '.join(unresolved))

    known_q = {p['qid'] for p in load(os.path.join(DATA, 'people_raw.json'), [])}
    for name, q in MANUAL_QID.items():
        found.setdefault(name, q)
    old = {r['qid']: r for r in load(OUT, [])}
    targets = []
    for name, q in found.items():
        if q in known_q or q in old:
            continue
        targets.append((name, q))
    print('to fetch', len(targets), '(already in pool: %d)' % (len(found) - len(targets)))

    recs = {}
    for name, q in targets:
        recs[q] = dict(qid=q, sl=0, birth_raw=None, death_raw=None, zh=name,
                       zh_lang='zh-hans', en=None, pob=None, pob_label=None,
                       gender=None, countries=set(), cod=set(), occ=set(),
                       bprec=None, dprec=None, requested=name)

    order = [q for _, q in targets]
    for start in range(0, len(order), 50):
        chunk = order[start:start + 50]
        res = sparql(DETAILS % ' '.join('wd:' + q for q in chunk), timeout=240)
        for r in res['results']['bindings']:
            rec = recs[qid(r['p']['value'])]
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
            if 'sl' in r:
                rec['sl'] = int(r['sl']['value'])
        print(f'  details {start + len(chunk):>4}/{len(order)}', flush=True)
        time.sleep(0.6)

    # 名字以人工名单为准（简体），标签只在名单缺字时兜底
    for name, q in MANUAL_QID.items():
        if q in old and name not in {r['zh'] for r in old.values()}:
            old[q]['zh'] = name
    recs.update({q: r for q, r in old.items() if q not in recs})
    out = []
    for q, rec in recs.items():
        if rec.get('requested'):
            rec['zh'] = rec['requested']
        rec['countries'] = sorted(rec['countries'])
        rec['occ'] = sorted(rec['occ'])
        rec['cod'] = sorted(rec['cod'])
        rec.pop('requested', None)
        out.append(rec)
    out.sort(key=lambda r: -r['sl'])
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # ---- positions ----
    pos_path = os.path.join(DATA, 'positions.json')
    positions = load(pos_path, {})
    todo = [q for q in recs if q not in positions]
    for start in range(0, len(todo), 50):
        chunk = todo[start:start + 50]
        res = sparql(POSITIONS % ' '.join('wd:' + q for q in chunk), timeout=240)
        for r in res['results']['bindings']:
            positions.setdefault(qid(r['p']['value']), []).append(r['posLabel']['value'])
        time.sleep(0.6)
    json.dump(positions, open(pos_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

    # ---- birthplace provinces ----
    cache_path = os.path.join(DATA, 'place_cache.json')
    cache = load(cache_path, {})
    pobs = sorted({r['pob'] for r in out if r.get('pob') and r['pob'] not in cache})
    for start in range(0, len(pobs), 40):
        chunk = pobs[start:start + 40]
        try:
            res = sparql(PLACES % ' '.join('wd:' + c for c in chunk), timeout=180)
        except Exception as exc:  # noqa: BLE001
            print('  place batch failed', exc, file=sys.stderr)
            continue
        got = {c: None for c in chunk}
        for r in res['results']['bindings']:
            c = qid(r['pob']['value'])
            prov = normalise(r['ancLabel']['value'])
            if prov and got.get(c) is None:
                got[c] = prov
        cache.update(got)
        time.sleep(0.6)
    json.dump(cache, open(cache_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

    occ_count = Counter()
    for r in out:
        for o in r['occ']:
            occ_count[o] += 1
    occ_path = os.path.join(DATA, 'occupations.json')
    occ_map = load(occ_path, {})
    missing = [o for o in occ_count if o not in occ_map]
    labels = {}
    for start in range(0, len(missing), 150):
        chunk = missing[start:start + 150]
        q = ('SELECT ?o ?l WHERE { VALUES ?o { %s } ?o rdfs:label ?l '
             'FILTER(lang(?l) = "zh-hans" || lang(?l) = "zh-cn" || lang(?l) = "zh") }')
        res = sparql(q % ' '.join('wd:' + o for o in chunk), timeout=180)
        for r in res['results']['bindings']:
            labels.setdefault(qid(r['o']['value']), r['l']['value'])
        time.sleep(0.6)
    for o in missing:
        occ_map[o] = {'label': labels.get(o), 'count': occ_count[o]}
    json.dump(occ_map, open(occ_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    print('saved', len(out), '->', OUT)
    print('new occupations', len(missing), 'places resolved',
          sum(1 for v in cache.values() if v), '/', len(cache))


if __name__ == '__main__':
    main()
