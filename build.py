#!/usr/bin/env python3
"""Build 《十四亿分之一》 from the parent single-file game.

Reads : source/original.html, build/original_data.json, data/people.json,
        data/fame_head.json, data/original_places.json
Writes: build/app.html

Everything the player can see is expressed in the 14 亿 scale; the engine keeps its
original rank space so rarity probabilities stay bit-identical to the parent game.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
from jsblocks import find_literal, replace_literal  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'source', 'original.html')
OUT = os.path.join(HERE, 'build', 'app.html')

ANCIENT_PLACE_FIX = {
    '慧能': '广东省', '蒙恬': '山东省', '耶律楚材': '北京市', '班昭': '陕西省',
    '玄烨': '北京市', '孟子': '山东省', '弘历': '北京市', '张道陵': '江苏省',
    '周敦颐': '湖南省', '荀子': '山西省', '祖冲之': '河北省', '刘备': '河北省',
    '沈括': '浙江省', '墨子': '山东省', '孙权': '浙江省', '宗喀巴': '青海省',
    '鸠摩罗什': '新疆维吾尔自治区', '戚继光': '山东省', '孙武': '山东省',
    '曹植': '安徽省', '吴起': '河南省', '和珅': '北京市', '李牧': '河北省',
    '赵匡胤': '河北省', '忽必烈': '海外',
    # 母版未给籍贯的先秦至近代人物
    '屈原': '湖北省', '白起': '陕西省', '廉颇': '河北省', '田单': '山东省',
    '李广': '甘肃省', '张骞': '陕西省', '华佗': '安徽省', '陆逊': '江苏省',
    '寇谦之': '北京市', '鲍照': '江苏省', '李靖': '陕西省', '薛仁贵': '山西省',
    '姚崇': '河南省', '郭子仪': '陕西省', '柳公权': '陕西省', '李煜': '江苏省',
    '毕昇': '湖北省', '柳永': '福建省', '邵雍': '河南省', '程颐': '河南省',
    '韩世忠': '陕西省', '王重阳': '陕西省', '李冶': '河北省', '关汉卿': '北京市',
    '马致远': '北京市', '于谦': '浙江省', '李贽': '福建省', '徐霞客': '江苏省',
    '李渔': '浙江省', '洪昇': '浙江省', '孔尚任': '山东省', '龚自珍': '浙江省',
    '虚云': '福建省', '黄飞鸿': '广东省', '蒋介石': '浙江省',
}

PROVINCES = [
    '北京市', '天津市', '河北省', '山西省', '内蒙古自治区', '辽宁省', '吉林省',
    '黑龙江省', '上海市', '江苏省', '浙江省', '安徽省', '福建省', '江西省',
    '山东省', '河南省', '湖北省', '湖南省', '广东省', '广西壮族自治区', '海南省',
    '重庆市', '四川省', '贵州省', '云南省', '西藏自治区', '陕西省', '甘肃省',
    '青海省', '宁夏回族自治区', '新疆维吾尔自治区', '香港特别行政区',
    '澳门特别行政区', '台湾省',
]
PROV_FULL = {}
for _p in PROVINCES:
    PROV_FULL[_p] = _p
    PROV_FULL[_p.replace('省', '').replace('市', '').replace('特别行政区', '')
              .replace('维吾尔自治区', '').replace('壮族自治区', '')
              .replace('回族自治区', '').replace('自治区', '')] = _p

DROP_PACKS = [
    'africa', 'asia', 'europe', 'americas', 'oceania',
    'jp', 'jpRare', 'kr', 'krRare', 'in', 'inRare', 'pk', 'pkRare', 'vn', 'vnRare',
    'th', 'thRare', 'ph', 'phRare', 'id', 'idRare', 'tr', 'trRare', 'ir', 'irRare',
    'ar', 'arRare', 'eg', 'egRare', 'ng', 'ngRare', 'et', 'etRare', 'ke', 'keRare',
    'gb', 'gbRare', 'fr', 'frRare', 'de', 'deRare', 'it', 'itRare', 'es', 'esRare',
    'gr', 'grRare', 'ru', 'ruRare', 'us', 'usRare', 'mx', 'mxRare', 'br', 'brRare',
    'pe', 'peRare', 'au', 'auRare',
    # 名人包的三个外国分区包
    'europeFamous', 'asiaFamous', 'americasFamous',
]


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


# 母版对 id 做了可逆混淆：数据字面量里存的是"公开 id"，运行时按表区别处理
#   HISTORICAL_ROWS_ALL   —— 载入后 r[0]=__u(r[0])      → 字面量写公开 id
#   HISTORICAL_FAME_ORDER_ALL —— 字面量后接 .map(__u)    → 字面量写公开 id
#   RETIRED_HISTORICAL_IDS    —— 不转换，直接进 Set      → 字面量必须写内部 id
def publicize(x):
    """公开 id -> 内部 id（__u 是自逆的，反向亦然）。"""
    hi, lo = divmod(x, 4294967296)
    return (hi ^ 21) * 4294967296 + ((lo ^ 0x5A3C96E1) & 0xFFFFFFFF)



def to_row(p, death_day=True):
    by, bm, bd = p['birth']
    month = bm or 7
    birth_month = by * 12 + (month - 1)
    row = [
        p['id'], p['name'], p['category'], p['role'],
        birth_month, bm or 0, bd or 0,
        None, 0, p['place'], '东亚', 'CN',
        1 if p['female'] else 0, 0, p['qid'],
        [], p.get('en') or '',
        None, p.get('happiness'),
        0, 1,
    ]
    if p.get('death'):
        dy, dm, dd = p['death']
        row[7] = dy * 12 + ((dm or 7) - 1)
        row[8] = dm or 0
        row[19] = dd or 0
    return row


def main():
    html = open(SRC, encoding='utf-8').read()
    orig = load_json(os.path.join(HERE, 'build', 'original_data.json'))
    people = load_json(os.path.join(HERE, 'data', 'people.json'))
    head = load_json(os.path.join(HERE, 'data', 'fame_head.json'))
    orig_places = load_json(os.path.join(HERE, 'data', 'original_places.json'))

    # ---- original rows: fix Chinese placeholders to provinces -------------------
    rows = [list(r) for r in orig['rows']]
    for r in rows:
        if r[11] in ('CN', 'TW', 'HK', 'MO'):
            if r[14] in orig_places:
                r[9] = PROV_FULL.get(orig_places[r[14]], orig_places[r[14]])
            elif r[1] in ANCIENT_PLACE_FIX:
                r[9] = ANCIENT_PLACE_FIX[r[1]]

    for r in rows:
        if r[1] in ANCIENT_PLACE_FIX and r[9] in ('中国', '海外') and r[1] != '忽必烈':
            r[9] = ANCIENT_PLACE_FIX[r[1]]
    new_rows = [to_row(p) for p in people]
    all_rows = rows + new_rows
    codes = list(orig['occCodes']) + [p['code'] for p in people]
    assert len(all_rows) == len(codes), (len(all_rows), len(codes))

    # ---- retire everyone who is not Chinese -----------------------------------
    # 内部 id = u(公开 id)；CHIANG_ID / BUFFETT_ID 是直接 push 的原始 id，不参与混淆。
    cn_public = [r[0] for r in rows if r[11] in ('CN', 'TW', 'HK', 'MO')] + [p['id'] for p in people]
    cn_internal = {publicize(i) for i in cn_public} | {88202537867}
    drop_public = [r[0] for r in rows if r[11] not in ('CN', 'TW', 'HK', 'MO')]
    retired = set(orig['retired'])
    retired |= {publicize(x) for x in orig['retired']}      # 两种形态都收，宁可多收
    for i in drop_public:
        retired.add(i)            # 公开形态
        retired.add(publicize(i))  # 内部形态：真正生效的那一份
    retired.add(100000000001)     # 巴菲特是母版直推的外国人，一并退场
    retired -= cn_internal        # 绝不误伤中国人

    # ---- fame order ------------------------------------------------------------
    id_of = {p['name']: p['id'] for p in people}
    cn_orig = {r[1]: r[0] for r in rows if r[11] in ('CN', 'TW', 'HK', 'MO')}
    lookup = dict(cn_orig)
    lookup.update(id_of)
    head_ids, used = [], set()
    for name in head:
        i = lookup.get(name)
        if i and i not in used:
            head_ids.append(i)
            used.add(i)
    rest_cn = [r[0] for r in rows if r[11] in ('CN', 'TW', 'HK', 'MO') and r[0] not in used]
    rest_new = [p['id'] for p in sorted(people, key=lambda x: -x['sitelinks'])
                if p['id'] not in used]
    foreign = [r[0] for r in rows if r[11] not in ('CN', 'TW', 'HK', 'MO')]
    order = head_ids + rest_new + rest_cn + foreign
    assert len(order) == len(all_rows), (len(order), len(all_rows))

    # ---- merit re-banded by fame position -------------------------------------
    # famousMerit() 收到的是内部 id，所以表也必须按内部 id 建键。
    merit_of = {}
    for rank, pid in enumerate(order):
        m = 4 if rank < 45 else 3 if rank < 480 else 2
        merit_of[publicize(pid)] = m
        merit_of[pid] = m  # 直推的 CHIANG/BUFFETT 用原始 id

    # ---- patch: data literals --------------------------------------------------
    html = replace_literal(html, 'const HISTORICAL_ROWS_ALL',
                           json.dumps(all_rows, ensure_ascii=False, separators=(',', ':')))
    html = replace_literal(html, 'const HISTORICAL_OCCUPATION_CODES_ALL',
                           json.dumps(codes, separators=(',', ':')))
    html = replace_literal(html, 'const RETIRED_HISTORICAL_IDS',
                           json.dumps(sorted(set(retired)), separators=(',', ':')))
    html = replace_literal(html, 'const HISTORICAL_FAME_ORDER_ALL',
                           json.dumps(order, separators=(',', ':')))

    # ---- patch: single-line behaviours -----------------------------------------
    edits = [
        ('const HISTORICAL_ROWS=HISTORICAL_ROWS_ALL.filter(row=>row[7]!==null);',
         'const HISTORICAL_ROWS=HISTORICAL_ROWS_ALL.filter(row=>row[7]!==null||row[20]===1);'),
        ("for(const [id] of HISTORICAL_ROWS){\n  const identity=identityOf(id)",
         "for(const [id] of HISTORICAL_ROWS){\n  if(retiredHistoricalIds.has(id))continue;\n  const identity=identityOf(id)"),
        ("  return talents.map(([name,rank,fromAge]) => ({",
         "  return (talents||[]).map(([name,rank,fromAge]) => ({"),
        ("      .sort((a,b)=>a.rank-b.rank);\n  return {id,name,birth,month,birthMonth,maxAge,life,region,place,female:!!female,profile,historical};",
         "      .sort((a,b)=>a.rank-b.rank);\n"
         "  if(!historical.tags.length&&historical.attributeTags)historical.tags=historical.attributeTags.slice(0,7);\n"
         "  return {id,name,birth,month,birthMonth,maxAge,life,region,place,female:!!female,profile,historical};"),
        ("const STORE='human-archive-pixel-2';", "const STORE='cn14-archive-1';"),
        ('<title>1 in 100 Billion</title>', '<title>十四亿分之一 · 中国人物志</title>'),
        ('<h1 id="gameTitle"><span class="number">1 in&nbsp;</span>100 Billion</h1>',
         '<h1 id="gameTitle"><span class="number">十四亿</span>分之一</h1>'),
        ('<p class="tagline" id="gameTagline">Draw one of every human who ever lived!</p>',
         '<p class="tagline" id="gameTagline">从十四亿中国人里，抽一个他／她</p>'),
        ('全人类排名${rarity.rank}', '全国排名${rarity.rank}'),
        ("heading.firstElementChild.textContent=tr('1000亿');",
         "heading.firstElementChild.textContent=tr('十四亿');"),
        ("byId('gameTagline').textContent=tr('从地球历史上的所有人类中抽一个！');",
         "byId('gameTagline').textContent=tr('从十四亿中国人里，抽一个他／她');"),
        ("document.title=tr('1000亿分之一');", "document.title=tr('十四亿分之一 · 中国人物志');"),
        ('4,"中国","东亚","CN",0,0,"Q16574"', '4,"浙江省","东亚","CN",0,0,"Q16574"'),
        ("const pool=HISTORICAL_ROWS.filter(row=>f.countries?",
         "const pool=HISTORICAL_ROWS.filter(row=>!retiredHistoricalIds.has(row[0])&&f.countries?"),
        ("    const {identity,start,span}=pool[(offset+n)%pool.length][1];",
         "    const {identity,start,span}=pool[(offset+n)%pool.length][1];\n"
         "    if(retiredHistoricalIds.has(identity.id))continue;"),
        ('<meta name="description" content="Open card packs and discover people from across human history.">',
         '<meta name="description" content="从十四亿中国人里，抽一个他／她。">'),
    ]
    for old, new in edits:
        if old not in html:
            raise SystemExit('anchor missing: ' + old[:70])
        html = html.replace(old, new, 1)

    # GTM
    html = re.sub(r'<!-- Google Tag Manager -->.*?<!-- End Google Tag Manager -->\n?',
                  '', html, flags=re.S)

    # ---- stats for trophy tuning ----------------------------------------------
    import collections
    active = [r for r in all_rows if r[11] in ('CN', 'TW', 'HK', 'MO')]
    places = collections.Counter(r[9] for r in active)
    roles = {r[3] for r in active}
    eras = [0] * 5
    tr = [-1000, 500, 1500, 1900]
    for r in active:
        y = r[4] // 12
        eras[sum(1 for t in tr if y >= t)] += 1
    now = sum(1 for r in active if r[4] // 12 >= 1950)
    old = sum(1 for r in active if r[4] // 12 < -5000)
    stats = dict(places=len(places), place_max=max(places.values()), roles=len(roles),
                 era_min=min(eras), now=now, old=old, head=len(head_ids),
                 total=len(all_rows), new=len(new_rows))

    html = inject(html, build_patch(stats, merit_of))
    if os.environ.get('CN_DEBUG'):
        hook = '''
/* 测试钩子：仅 --debug 构建存在 */
window.__cn={TOTAL,RARITIES,identityOf,snapshot,drawPerson,loadPerson,CN_MERIT,historicalById,baseIdentityOf,HR:HISTORICAL_ROWS,famousMerit,cardX,tierForX,SCORE_A,SCORE_Q,
  drawFromPack,drawFamousPack,PACK_KINDS,retiredHistoricalIds,
  rows:HISTORICAL_ROWS_ALL.length,active:HISTORICAL_ROWS.length,
  famous:()=>{const p=drawPerson();return {name:p.name,role:p.role,place:p.nation,tier:p.tier,age:p.age,score:p.score};},
  byName:n=>{const r=HISTORICAL_ROWS.find(x=>x[1]===n);if(!r)return null;const it=identityOf(r[0]);const p=snapshot(it,Math.min(it.maxAge,30*12));
    return {name:p.name,role:p.role,year:p.year,age:p.age,life:p.life,tier:p.tier,score:p.score,
      attrs:p.attributes.map(a=>[a.name,a.score,a.tier]),tags:p.tags.map(t=>[ABILITIES[t.i].name,t.tier]),wish:p.wish};},
  tierOf:n=>{const r=HISTORICAL_ROWS.find(x=>x[1]===n);if(!r)return null;const it=identityOf(r[0]);return snapshot(it,Math.min(it.maxAge,30*12)).tier;},
  all:()=>HISTORICAL_ROWS.map(r=>r[1])};
'''
        html = inject(html, hook)
    open(OUT, 'w', encoding='utf-8').write(html)

    print('rows', len(all_rows), 'new', len(new_rows), 'retired', len(retired))
    print('head', len(head_ids), 'order', len(order))
    print('trophies', stats)
    print('place spread', places.most_common(5))
    print('wrote', OUT, os.path.getsize(OUT) // 1024, 'KB')


def inject(html, code):
    anchor = 'document.body.dataset.screen??=screen;'
    i = html.find(anchor)
    if i < 0:
        raise SystemExit('injection anchor missing')
    return html[:i] + code + '\n' + html[i:]


def build_patch(stats, merit_of):
    merit_js = json.dumps({str(k): v for k, v in merit_of.items()}, separators=(',', ':'))
    return f"""
/* ================= 中国版补丁：《十四亿分之一》 ================= */
/* 只改"人"和"文案"，数值引擎原样保留；对外统一按 14 亿口径说话。 */
const CN_SCALE=1_400_000_000/TOTAL;
const CN_PROVINCES=['北京市','天津市','河北省','山西省','内蒙古自治区','辽宁省','吉林省','黑龙江省','上海市','江苏省','浙江省','安徽省','福建省','江西省','山东省','河南省','湖北省','湖南省','广东省','广西壮族自治区','海南省','重庆市','四川省','贵州省','云南省','西藏自治区','陕西省','甘肃省','青海省','宁夏回族自治区','新疆维吾尔自治区','香港特别行政区','澳门特别行政区','台湾省'];
for(const p of CN_PROVINCES)PLACE_NATIONS[p]=[['CN',1]];
PLACE_NATIONS['海外']=[['CN',1]];

/* 历史人物按名气位置重排稀缺度，让"最该稀有"的人最稀有 */
const CN_MERIT={merit_js};
famousMerit=function(id){{
  if(CN_MERIT[id]!==undefined)return CN_MERIT[id];
  return id===CHIANG_ID||id===BUFFETT_ID?4:3;
}};

/* 普通人只出中国人，籍贯落到省 */
baseIdentityOf=function(id){{
  const row=historicalById.get(id);
  if(row)return historicalIdentity(row);
  const rng=randomFor(id,0x243f6a88);
  const i=BIRTH_PERIODS.findIndex(period=>id<=period.last);
  const epoch=BIRTH_PERIODS[i].epoch;
  const underFive=epoch[5],young=epoch[6],adultMean=epoch[7];
  const birthMonth=monthOfBirth(id,i);
  const birth=Math.floor(birthMonth/12),month=birthMonth-birth*12;
  const place=CN_PROVINCES[Math.floor(rng()*CN_PROVINCES.length)];
  const profile={{key:birth<500?'chinaEarly':birth<1949?'chinaImperial':'chinaModern',place}};
  const female=rng()<.491;
  const name=profileName(profile,female,birth,rng,id);
  const roll=rng();
  let life;
  if(roll<underFive)life=1+Math.floor(59*rng()**2);
  else if(roll<underFive+young)life=60+Math.floor(120*rng()*(.8+.2*rng()));
  else life=clamp(Math.round(12*gompertzAge(adultMean+(female?1.8:-1.8),Math.max(1e-12,rng()))),180,122*12);
  const maxAge=Math.min(life-1,PRESENT_MONTH-birthMonth);
  return {{id,name,birth,month,birthMonth,maxAge,life,region:'东亚',place,profile:profile.key,female,birthPeriod:i}};
}};

/* 卡包：去掉所有外国包，时代包改成中国分代 */
const CN_DROP={json.dumps(DROP_PACKS)};
for(const k of CN_DROP)delete PACK_KINDS[k];
PACK_KINDS.ancient.name='上古包';
PACK_KINDS.antiquity.name='先秦两汉包';
PACK_KINDS.medieval.name='唐宋元包';
PACK_KINDS.earlymodern.name='明清近代包';
PACK_KINDS.modern.name='近现代包';
PACK_KINDS.cn.name='中国包';
PACK_KINDS.cnRare.name='中国精选包';

/* 稀有度口径：分档不变，文案改成 14 亿说法 */
RARITIES[0].rank='常见分布';
RARITIES[1].rank='前百分之一';RARITIES[1].short='前百分之一';
RARITIES[2].rank='前万分之一';RARITIES[2].short='前万分之一';
RARITIES[3].rank='前百万分之一';RARITIES[3].short='前百万分之一';
RARITIES[4].rank='十四亿分之一';RARITIES[4].short='十四亿分之一';

/* 排名显示统一换算到 14 亿 */
placementDetails=function(title,tier,value,placement){{
  const above=Math.round(placement.above*CN_SCALE),total=Math.round(placement.total*CN_SCALE);
  openDialog(title,rankPanel(tier,value,`第 ${{number(Math.min(total,1+above))}} 名 / ${{number(total)}} 人`));
}};

/* 奖杯门槛按新卡池重算 */
(function(){{
  const tune=(id,steps)=>{{const t=TROPHY_TRACKS.find(x=>x.id===id);if(t)t.steps=steps;}};
  tune('places',[[6,TW],[12,TB],[20,TP],[28,TO],[Math.min(34,{stats['places']}),TX]]);
  tune('home',[[10,TW],[40,TB],[80,TP],[140,TO],[{stats['place_max'] if stats['place_max'] < 400 else 400},TX]]);
  tune('now',[[10,TW],[40,TB],[100,TP],[200,TO],[{max(60, min(400, stats['now']))},TX]]);
  tune('roles',[[12,TW],[25,TB],[40,TP],[55,TO],[{max(60, min(90, stats['roles']))},TX]]);
  tune('kinds',[[2,TW],[4,TB],[6,TP],[9,TO],[14,TX]]);
  const kill=id=>{{const t=TROPHY_TRACKS.find(x=>x.id===id);if(t)t.retired=true;}};
  kill('old');kill('eras');
}})();

/* 属性依据：改成中国版说法 */
HISTORICAL_ATTRIBUTE_BASIS[0]='参考生平寿命、职业对身体的要求与相关专长。';
HISTORICAL_ATTRIBUTE_BASIS[1]='参考其学业根基、职业所在领域与一生功业。';
HISTORICAL_ATTRIBUTE_BASIS[2]='参考生平记载中的际遇、心境与结局。';
HISTORICAL_ATTRIBUTE_BASIS[3]='参考其在中文世界的知名度与本书中的次序。';
HISTORICAL_ATTRIBUTE_BASIS[4]='参考照片、画像与同时代人的描述。';
HISTORICAL_ATTRIBUTE_BASIS[5]='参考所处年代的平均寿命与有记录的重大转折。';

/* 语言锁简体中文：LANG==='zh' 时 tr() 恒等返回原文，词典表不会被读到 */
detectLang=function(){{return 'zh';}};
const langBtn=byId('langButton');if(langBtn)langBtn.hidden=true;
showAbout=function(){{
  openDialog('关于',`<p>《十四亿分之一》取材于公开史料与维基数据，人物生卒、籍贯、身份均为可核查的事实，六项属性由本书按生平自动推定，不是本人自述。</p>
  <p>本作是个人学习用途的改作，不商用、不公开发布；原作《1 in 100 Billion》版权归原作者所有。</p>`);
}};
"""


if __name__ == '__main__':
    main()
