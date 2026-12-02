#!/usr/bin/env python3
"""Stage 1c: resolve each birthplace to one of the 34 province-level divisions.

Uses the P131 (located in administrative unit) chain from Wikidata, then matches any
ancestor label against a normalised province table. Result cached in data/place_cache.json
so the step is re-runnable without hitting the endpoint again.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_people import sparql, qid  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, 'data', 'people_raw.json')
CACHE = os.path.join(HERE, 'data', 'place_cache.json')

PROVINCES = [
    '北京', '天津', '河北', '山西', '内蒙古', '辽宁', '吉林', '黑龙江', '上海', '江苏',
    '浙江', '安徽', '福建', '江西', '山东', '河南', '湖北', '湖南', '广东', '广西',
    '海南', '重庆', '四川', '贵州', '云南', '西藏', '陕西', '甘肃', '青海', '宁夏',
    '新疆', '香港', '澳门', '台湾',
]
FULL = {
    '北京': '北京市', '天津': '天津市', '上海': '上海市', '重庆': '重庆市',
    '内蒙古': '内蒙古自治区', '广西': '广西壮族自治区', '西藏': '西藏自治区',
    '宁夏': '宁夏回族自治区', '新疆': '新疆维吾尔自治区',
    '香港': '香港特别行政区', '澳门': '澳门特别行政区', '台湾': '台湾省',
}
for p in PROVINCES:
    FULL.setdefault(p, p + '省' if p not in FULL else FULL[p])

STRIP = ['特别行政区', '维吾尔自治区', '壮族自治区', '回族自治区', '自治区', '省', '市']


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
    # a few conventional aliases
    alias = {'內蒙古': '内蒙古', '黑龍江': '黑龙江', '陝西': '陕西', '遼寧': '辽宁',
             '廣東': '广东', '廣西': '广西', '貴州': '贵州', '雲南': '云南',
             '湖南': '湖南', '湖北': '湖北', '四川': '四川', '浙江': '浙江',
             '江蘇': '江苏', '安徽': '安徽', '福建': '福建', '江西': '江西',
             '山東': '山东', '河南': '河南', '河北': '河北', '山西': '山西',
             '甘肅': '甘肃', '青海': '青海', '吉林': '吉林', '臺灣': '台湾',
             '香港': '香港', '澳門': '澳门'}
    for k, v in alias.items():
        if t.startswith(k):
            return v
    return None


QUERY = """
SELECT ?pob ?ancLabel WHERE {
  VALUES ?pob { %s }
  ?pob wdt:P131+ ?anc .
  ?anc rdfs:label ?ancLabel FILTER(lang(?ancLabel) IN ("zh-hans","zh-cn","zh"))
}
"""


def main():
    people = json.load(open(SRC, encoding='utf-8'))
    cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    todo = sorted({p['pob'] for p in people if p.get('pob') and p['pob'] not in cache})
    print(f'distinct birthplaces: {len(todo)} to resolve')
    for start in range(0, len(todo), 40):
        chunk = todo[start:start + 40]
        try:
            res = sparql(QUERY % ' '.join('wd:' + q for q in chunk), timeout=180)
        except Exception as exc:  # noqa: BLE001
            print('  batch failed', exc, file=sys.stderr)
            continue
        found = {c: None for c in chunk}
        for r in res['results']['bindings']:
            c = qid(r['pob']['value'])
            prov = normalise(r['ancLabel']['value'])
            if prov and found.get(c) is None:
                found[c] = prov
        cache.update(found)
        print(f'  {start + len(chunk):>5}/{len(todo)}  resolved '
              f'{sum(1 for v in cache.values() if v)}', flush=True)
        time.sleep(0.8)
    json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    ok = sum(1 for v in cache.values() if v)
    print(f'resolved {ok}/{len(cache)}')


if __name__ == '__main__':
    main()
