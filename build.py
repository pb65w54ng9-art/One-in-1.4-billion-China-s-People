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
OUT = os.path.join(HERE, 'build', 'app_dbg.html' if os.environ.get('CN_DEBUG') else 'app.html')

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


# ---------------------------------------------------------------------------
# v2 追加的补丁块（普通字符串，不做 f-string 转义，直接拼在 build_patch 之后）
# ---------------------------------------------------------------------------

# 一、抽卡兜底：优先在该包标注的档位里找，找不到才退回基础包
PACK_JS = r"""
/* ---- v2：过滤包兜底先按标注档位找，不再直接掉回基础包 ---- */
function cnFallbackCard(kind){
  const f=kind.filter||{};
  const tiers=(kind.weights||[]).map((w,i)=>w>0?i:-1).filter(i=>i>=0).reverse();
  for(const tier of tiers){
    const pool=HISTORICAL_TIERS[tier];
    if(!pool||!pool.length)continue;
    for(let n=0;n<800;n++){
      const [,e]=pool[Math.floor(Math.random()*pool.length)];
      const p=snapshot(e.identity,e.start+Math.floor(Math.random()*Math.max(1,e.span)));
      if(p.tier!==tier)continue;
      if(f.from!==undefined&&((f.from!==null&&p.birth<f.from)||(f.to!==null&&p.birth>=f.to)))continue;
      if(f.countries&&!f.countries.includes(p.nation))continue;
      if(f.female!==undefined&&p.female!==f.female)continue;
      if(f.age&&(p.age<f.age[0]||p.age>f.age[1]))continue;
      if(f.test&&!f.test(p))continue;
      return p;
    }
  }
  return null;
}

/* ---- v2：重建历史卡池 ----
   HISTORICAL_TIERS 在补丁之前就按旧的 famousMerit 算完了，
   而 CN_MERIT 是补丁里才生效的，两边档位对不上（名人包会因此吐 SR）。 */
for(const pool of HISTORICAL_TIERS)pool.length=0;
for(const [id] of HISTORICAL_ROWS){
  if(retiredHistoricalIds.has(id))continue;
  const identity=identityOf(id);
  if(!identity)continue;
  const ages=historicalAgeBoundaries(identity);
  for(let i=1;i<ages.length;i++){
    const start=ages[i-1],span=ages[i]-start;
    const {tier,score}=snapshot(identity,start);
    HISTORICAL_TIERS[tier].push([span/(identity.maxAge+1),{identity,start,span,score}]);
  }
}
HISTORICAL_TIER_MASS.length=0;
for(const pool of HISTORICAL_TIERS)HISTORICAL_TIER_MASS.push(pool.reduce((s,[w])=>s+w,0));
/* 名录里没有 R 档（历史人物最低 SR），名人包的档位行不该显示 R */
if(PACK_KINDS.famous&&PACK_KINDS.famous.famous)PACK_KINDS.famous.famous.regularTiers=[2,3];

/* ---- v2：按标称档位兜底 ----
   底层 drawDramaticPack / drawFiltered 抽不到目标档位时会一路降档、最后塞一张 N；
   REGIONAL_RESERVES 是母版世界人口的旧分桶，换了中国身份后档位会漂。
   这里统一兜一层：按标称权重先掷档位，结果不是该档就换一张同档位的卡。
   换卡仍走原包的过滤器（时代 / 性别 / 年龄 / 人物特质），所以主题包不会串味。 */
const cnDrawFromPack=drawFromPack;
const CN_RESERVE_KEYS=REGIONAL_RESERVES.map(tier=>tier.flatMap(levels=>levels.flat()));
function cnPersonFits(p,kind){
  const f=kind&&kind.filter;
  if(!f)return true;
  if(f.from!==undefined&&((f.from!==null&&p.birth<f.from)||(f.to!==null&&p.birth>=f.to)))return false;
  /* 数据已全为中国籍，国家过滤恒真（母版这里比的是原始国家码，换数据后对不上） */
  if(f.female!==undefined&&p.female!==f.female)return false;
  if(f.age&&(p.age<f.age[0]||p.age>f.age[1]))return false;
  if(f.test&&!f.test(p))return false;
  return true;
}
function cnAgesFor(identity,kind){
  const f=kind&&kind.filter;
  return f&&f.age?filterAges(f,identity,false):[Math.floor(Math.random()*(identity.maxAge+1))];
}
function cnPickTier(tier,kind){
  const owned=new Set(save.keys);
  const keys=CN_RESERVE_KEYS[tier]||[];
  for(let n=0;n<Math.min(2400,keys.length*2);n++){
    const p=loadPerson(keys[Math.floor(Math.random()*keys.length)]);
    if(!p||p.tier!==tier||owned.has(personKey(p))||!cnPersonFits(p,kind))continue;
    return p;
  }
  if(tier>=2){
    const pool=HISTORICAL_TIERS[tier]||[];
    for(let n=0;n<1500&&pool.length;n++){
      const [,e]=pool[Math.floor(Math.random()*pool.length)];
      const p=snapshot(e.identity,e.start+Math.floor(Math.random()*Math.max(1,e.span)));
      if(p.tier===tier&&!owned.has(personKey(p))&&cnPersonFits(p,kind))return p;
    }
  }
  for(let n=0;n<6000;n++){
    const identity=identityOf(1+Math.floor(Math.random()*TOTAL));
    if(identity.historical)continue;
    for(const age of cnAgesFor(identity,kind)){
      const p=snapshot(identity,age);
      if(p.tier===tier&&!owned.has(personKey(p))&&cnPersonFits(p,kind))return p;
    }
  }
  return null;
}
let cnLastWant=-1,cnLastMiss=0;
drawFromPack=function(key,state=save.drama,lv=save.level.lv){
  const kind=packKind(key);
  cnLastWant=-1;
  const got=cnDrawFromPack(key,state,lv);
  if(kind.famous||!kind.weights||!got||!got.person)return got;
  /* 和底层同一套档位权重（含保底加成），保证标称概率就是实际概率 */
  const want=rollCardTier(urPityWeights(pityWeights(kind.weights),lv));
  cnLastWant=want;
  if(got.person.tier===want)return got;
  const p=cnPickTier(want,kind)||cnPickTier(got.person.tier,kind);
  if(!p||p.tier!==want)cnLastMiss++;
  return p?{person:availableWish(p,new Set(save.wishHistory)),queue:got.queue}:got;
};

/* ---- v2：货架白名单 + 新权重（普通 40 / 蓝 32 / 紫 20 / 金 8） ---- */
/* 蓝档原本只有「中国精选包 / 稀有包」两种，32% 会刷成两种包轮播；
   给五个时代包各配一个蓝档精选孪生包，图样复用同一套时代徽记（蓝箔 + 同款图标）。 */
for(const [base,name] of [['ancient','上古精选包'],['antiquity','先秦精选包'],['medieval','唐宋精选包'],['earlymodern','明清精选包'],['modern','近现代精选包']]){
  PACK_KINDS[base+'Rare']={name,groups:null,weights:[0,500,100,10,1],lon:null,sky:'rare',filter:PACK_KINDS[base].filter,shelf:'blue'};
}
const CN_SHELF={
  normal:['ancient','antiquity','medieval','earlymodern','modern','cn',
          'kid','youth','elder','women','men','genius','beauty','lucky','strong','happy','warrior'],
  blue:['cnRare','rare','ancientRare','antiquityRare','medievalRare','earlymodernRare','modernRare'],
  purple:['superRare','mega','past','namesake','famous'],
  gold:['gold','goldFamous'],
};
const CN_SHELF_KEYS=new Set(Object.values(CN_SHELF).flat());
const CN_SHELF_W=[[40,'normal'],[32,'blue'],[20,'purple'],[8,'gold']];
rollShelf=function(){
  const offers=[],used=new Set();
  for(let i=0;i<6;i++){
    const cat=weighted(CN_SHELF_W,Math.random);
    const pool=CN_SHELF[cat]||CN_SHELF.normal;
    const unused=pool.filter(k=>!used.has(k));
    const list=unused.length?unused:pool;
    const kind=list[Math.floor(Math.random()*list.length)];
    used.add(kind);
    offers.push(kind+':'+(cat==='normal'?(Math.random()<.5?3:5):cat==='blue'?3:kind==='mega'?10:1));
  }
  return offers;
};
/* 老存档里的外国包：补丁跑在开局那次 restock 之后，这里补一次重掷 */
if(save.market&&Array.isArray(save.market.offers)){
  const bad=save.market.offers.length!==6||save.market.offers.some(k=>!CN_SHELF_KEYS.has(String(k).split(':')[0]));
  if(bad){restock(save.market);save.market.slot=slotKey(Date.now());storeSave();try{updateMarketDot();}catch(e){}}
}
"""

# 二、卡包图样：清掉外国、补中国图样、重绘三个时代徽记
ART_JS = r"""
/* ---- v2：卡包图样只留中国 ---- */
for(const k of CN_DROP){delete PACK_ART[k];delete NATION_ICONS[k];}

/* 基础包：摊开的书轴 */
PACK_ART.base=['#8f1d20','#ffd84a','#b0121a','#ffe9a6','disc'];
NATION_ICONS.base=(x,c,a,T)=>{
  x.save();
  x.fillStyle='rgba(255,244,214,.94)';
  x.beginPath();x.roundRect(-20,-15,40,30,2.4);x.fill();
  x.strokeStyle='rgba(120,60,40,.35)';x.lineWidth=1;
  for(const dx of [-9,0,9]){x.beginPath();x.moveTo(dx,-8.5);x.lineTo(dx,8.5);x.stroke();}
  x.fillStyle=c;
  x.beginPath();x.roundRect(-27,-21,54,7,3.44);x.fill();
  x.beginPath();x.roundRect(-27,14,54,7,3.44);x.fill();
  x.fillStyle=a;
  for(const sx of [-1,1])for(const sy of [-1,1]){x.beginPath();x.arc(sx*28.6,sy*17.5,3.1,0,TAU);x.fill();}
  x.restore();
};

/* 稀有包：玉璧 */
PACK_ART.rare=['#1d3f8f','#dbe8ff','#122a63','#9ec8ff','disc'];
NATION_ICONS.rare=(x,c,a,T)=>{
  x.save();
  x.strokeStyle=c;x.lineCap='round';
  x.lineWidth=5.4;x.beginPath();x.arc(0,0,21,0,TAU);x.stroke();
  x.lineWidth=1.1;x.beginPath();x.arc(0,0,26.5,0,TAU);x.stroke();
  x.lineWidth=1.1;x.beginPath();x.arc(0,0,15.2,0,TAU);x.stroke();
  x.lineWidth=1.3;
  for(let i=0;i<12;i++){const q=i*TAU/12;x.beginPath();x.arc(Math.cos(q)*24,Math.sin(q)*24,1.3,0,TAU);x.stroke();}
  x.fillStyle='rgba(8,16,48,.86)';x.fillRect(-5.6,-5.6,11.2,11.2);
  x.strokeStyle=c;x.lineWidth=1.5;x.strokeRect(-7.2,-7.2,14.4,14.4);
  x.restore();
};

/* 时代包徽记：先秦两汉→青铜鼎，唐宋元→楼阁塔，明清近代→福船 */
const cnEraIcon=paintEraIcon;
paintEraIcon=function(ctx,era,c){
  if(era!=='antiquity'&&era!=='medieval'&&era!=='earlymodern')return cnEraIcon(ctx,era,c);
  const cx=52,cy=62;
  const glow=ctx.createRadialGradient(cx,cy,4,cx,cy,40);
  glow.addColorStop(0,rgba(c,.3));glow.addColorStop(1,rgba(c,0));
  ctx.fillStyle=glow;ctx.fillRect(0,18,104,90);
  ctx.fillStyle=c;ctx.strokeStyle=c;ctx.lineJoin='round';ctx.lineCap='round';
  if(era==='antiquity'){             /* 青铜鼎 */
    ctx.fillRect(cx-26.6,cy-25,4.4,9);ctx.fillRect(cx+22.2,cy-25,4.4,9);
    ctx.beginPath();ctx.roundRect(cx-29,cy-26,9,3.2,1.4);ctx.fill();
    ctx.beginPath();ctx.roundRect(cx+20,cy-26,9,3.2,1.4);ctx.fill();
    ctx.beginPath();ctx.roundRect(cx-25,cy-15,50,5.6,1.6);ctx.fill();
    ctx.beginPath();ctx.moveTo(cx-22,cy-9);ctx.lineTo(cx+22,cy-9);
    ctx.quadraticCurveTo(cx+25,cy+6,cx+17,cy+11);ctx.lineTo(cx-17,cy+11);
    ctx.quadraticCurveTo(cx-25,cy+6,cx-22,cy-9);ctx.closePath();ctx.fill();
    for(const [x0,x1] of [[cx-14,cx-19],[cx-2.4,cx-2.4],[cx+14,cx+19]]){
      ctx.beginPath();ctx.moveTo(x0,cy+10);ctx.lineTo(x1,cy+30);ctx.lineTo(x1+5,cy+30);
      ctx.lineTo(x0+5.2,cy+10);ctx.closePath();ctx.fill();
    }
    ctx.fillStyle='rgba(0,0,0,.26)';
    for(let i=0;i<4;i++){ctx.fillRect(cx-17+i*9,cy-5,5.4,1.9);ctx.fillRect(cx-13.6+i*9,cy-1.4,1.9,3.2);}
  }else if(era==='medieval'){        /* 楼阁塔 */
    const eave=(y,w)=>{ctx.beginPath();ctx.moveTo(cx-w,y);
      ctx.quadraticCurveTo(cx-w*.42,y-4.6,cx,y-8.4);
      ctx.quadraticCurveTo(cx+w*.42,y-4.6,cx+w,y);
      ctx.lineTo(cx+w*.62,y+4.2);ctx.lineTo(cx-w*.62,y+4.2);ctx.closePath();ctx.fill();};
    ctx.fillRect(cx-15,cy+15,30,4.6);
    ctx.fillRect(cx-10,cy+3,20,12);eave(cy+3,23);
    ctx.fillRect(cx-7.4,cy-9,14.8,12);eave(cy-9,18.6);
    ctx.fillRect(cx-5,cy-20,10,11);eave(cy-20,14.4);
    ctx.fillRect(cx-1.3,cy-34,2.6,14);
    ctx.beginPath();ctx.arc(cx,cy-36,2.2,0,TAU);ctx.fill();
    ctx.fillStyle='rgba(0,0,0,.4)';
    ctx.beginPath();ctx.moveTo(cx-3.2,cy+15);ctx.lineTo(cx-3.2,cy+8);
    ctx.arc(cx,cy+8,3.2,Math.PI,0);ctx.lineTo(cx+3.2,cy+15);ctx.closePath();ctx.fill();
  }else{                             /* 福船 */
    ctx.beginPath();ctx.moveTo(cx-33,cy+9);ctx.quadraticCurveTo(cx-30,cy+21,cx-18,cy+23);
    ctx.lineTo(cx+18,cy+23);ctx.quadraticCurveTo(cx+30,cy+21,cx+33,cy+7);
    ctx.lineTo(cx+24,cy+13);ctx.lineTo(cx-24,cy+13);ctx.closePath();ctx.fill();
    ctx.fillRect(cx-27,cy+1,6,9);ctx.fillRect(cx+22,cy+3,5,7);
    ctx.fillRect(cx-1.6,cy-34,3.2,46);
    ctx.beginPath();ctx.moveTo(cx+4,cy-31);ctx.quadraticCurveTo(cx+26,cy-26,cx+25,cy-7);
    ctx.lineTo(cx+4,cy-7);ctx.closePath();ctx.fill();
    ctx.fillStyle='rgba(0,0,0,.28)';
    for(let i=0;i<5;i++){const y=cy-27.6+i*4.3;ctx.fillRect(cx+4.6,y,20.4-i*.55,1.5);}
    ctx.fillRect(cx-1.6,cy-34,3.2,5);
  }
};

/* 黄金包：王冠 → 金元宝 */
const cnJewel=paintJewel;
paintJewel=function(ctx,name){
  if(name!=='gold')return cnJewel(ctx,name);
  const cx=52,cy=62,dark='#3a2206',rim='#ffe9a0';
  ctx.save();ctx.shadowColor='rgba(0,0,0,.45)';ctx.shadowBlur=6;ctx.shadowOffsetY=2;
  const d=ctx.createRadialGradient(cx-8,cy-10,2,cx,cy,30);
  d.addColorStop(0,shade(dark,.25));d.addColorStop(1,dark);
  ctx.fillStyle=d;ctx.beginPath();ctx.arc(cx,cy,29,0,TAU);ctx.fill();ctx.restore();
  ctx.strokeStyle=rim;ctx.lineWidth=1.6;ctx.beginPath();ctx.arc(cx,cy,29,0,TAU);ctx.stroke();
  ctx.lineWidth=.4;ctx.beginPath();ctx.arc(cx,cy,25.6,0,TAU);ctx.stroke();
  const g=ctx.createLinearGradient(0,cy-14,0,cy+15);
  g.addColorStop(0,'#fff6c4');g.addColorStop(.45,'#f7cb56');g.addColorStop(1,'#c4831a');
  ctx.fillStyle=g;
  ctx.beginPath();
  ctx.moveTo(cx-22,cy-5);
  ctx.quadraticCurveTo(cx-21,cy+8,cx-11,cy+11);
  ctx.lineTo(cx+11,cy+11);
  ctx.quadraticCurveTo(cx+21,cy+8,cx+22,cy-5);
  ctx.quadraticCurveTo(cx+14,cy-1,cx+9,cy-5);
  ctx.quadraticCurveTo(cx+5,cy-10,cx+5.5,cy-13);
  ctx.lineTo(cx-5.5,cy-13);
  ctx.quadraticCurveTo(cx-5,cy-10,cx-9,cy-5);
  ctx.quadraticCurveTo(cx-14,cy-1,cx-22,cy-5);
  ctx.closePath();ctx.fill();
  ctx.strokeStyle='rgba(110,64,8,.42)';ctx.lineWidth=.9;ctx.stroke();
  ctx.strokeStyle='rgba(255,255,255,.72)';ctx.lineWidth=1.4;ctx.lineCap='round';
  ctx.beginPath();ctx.moveTo(cx-13,cy+8.6);ctx.quadraticCurveTo(cx,cy+11.4,cx+13,cy+8.6);ctx.stroke();
  ctx.strokeStyle='rgba(255,255,255,.45)';ctx.lineWidth=1;
  ctx.beginPath();ctx.moveTo(cx-6.5,cy-11.4);ctx.lineTo(cx+6.5,cy-11.4);ctx.stroke();
};

/* 前世回忆包底纹：青海波 → 祥云纹（三个云头一组，错行排布） */
const cnPattern=paintPattern;
paintPattern=function(ctx,w,h,kind){
  if(kind!=='past')return cnPattern(ctx,w,h,kind);
  let g=ctx.createLinearGradient(0,0,0,h);
  g.addColorStop(0,'#16324f');g.addColorStop(.55,'#1d4b5e');g.addColorStop(1,'#0c1c30');
  ctx.fillStyle=g;ctx.fillRect(0,0,w,h);
  ctx.lineWidth=.62;ctx.lineCap='round';ctx.lineJoin='round';
  const cloud=(x,y,s)=>{
    ctx.beginPath();
    ctx.arc(x-4*s,y,3.1*s,Math.PI*1.04,Math.PI*1.96);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(x,y-1.5*s,4.2*s,Math.PI*1.06,Math.PI*1.94);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(x+4.2*s,y,3.3*s,Math.PI*1.04,Math.PI*1.96);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(x-7.1*s,y+0.2*s);ctx.lineTo(x+7.5*s,y+0.2*s);
    ctx.stroke();
  };
  for(let row=0,y=10;y<h+18;row++,y+=17)for(let x=(row%2?-11:0);x<w+22;x+=22){
    ctx.strokeStyle='rgba(158,232,238,.16)';
    cloud(x,y,1);
    ctx.strokeStyle='rgba(198,246,250,.09)';
    cloud(x+3,y+8,.72);
  }
  const fog=ctx.createRadialGradient(52,64,4,52,64,48);
  fog.addColorStop(0,'rgba(190,240,250,.32)');fog.addColorStop(1,'rgba(190,240,250,0)');
  ctx.fillStyle=fog;ctx.fillRect(0,0,w,h);
};
"""

# 三、齐心（合成玩法）
CRAFT_JS = r"""
/* ================= v2：齐心 ================= */
const CN_TCOLOR=['#9aa6ba','#2f7bff','#8b4dff','#ff9412','#ff3d7f'];
const CN_RECIPES=[
  {id:'c1',type:'card',tier:1,cost:[[0,10]]},
  {id:'c2',type:'card',tier:2,cost:[[1,8]]},
  {id:'c3',type:'card',tier:3,cost:[[2,8]]},
  {id:'c4',type:'card',tier:4,cost:[[3,10]]},
  {id:'p1',type:'pack',pack:'base:5',cost:[[0,12]]},
  {id:'p2',type:'pack',pack:'cn:3',cost:[[0,20]]},
  {id:'p3',type:'pack',pack:'cnRare:1',cost:[[1,10]]},
  {id:'p4',type:'pack',pack:'superRare:1',cost:[[1,18]]},
  {id:'p5',type:'pack',pack:'famous:1',cost:[[2,12]]},
  {id:'p6',type:'pack',pack:'goldFamous:1',cost:[[3,8]]},
];

/* load() 用固定字段白名单重建 save，新字段只能自己从 localStorage 读回 */
save.merged=(()=>{
  try{const raw=JSON.parse(localStorage.getItem(STORE))||{};return Array.isArray(raw.merged)?raw.merged.filter(validKey).slice(-4000):[];}
  catch(e){return [];}
})();

const cnTierKeys=()=>{
  const fav=new Set(save.favorites),m=[[],[],[],[],[]];
  for(const key of save.keys){if(fav.has(key))continue;const t=keyTier(key);if(t>=0&&t<5)m[t].push(key);}
  return m;
};
const cnBalance=()=>cnTierKeys().map(list=>list.length);

function cnSpend(cost){
  const m=cnTierKeys();
  for(const [t,n] of cost)if(m[t].length<n)return false;
  const drop=new Set();
  for(const [t,n] of cost){
    const pick=m[t].map(key=>({key,score:loadPerson(key).score||0})).sort((a,b)=>a.score-b.score).slice(0,n);
    for(const it of pick)drop.add(it.key);
  }
  save.keys=save.keys.filter(k=>!drop.has(k));
  save.merged=(save.merged||[]).concat([...drop]).slice(-4000);
  storeSave();
  return true;
}

function cnNewCard(tier){
  const owned=new Set(save.keys);
  if(tier<=1){
    for(let n=0;n<6000;n++){
      const identity=identityOf(1+Math.floor(Math.random()*TOTAL));
      if(identity.historical)continue;
      const p=snapshot(identity,Math.floor(Math.random()*(identity.maxAge+1)));
      if(p.tier===tier&&!owned.has(personKey(p))){save.keys.push(personKey(p));return p;}
    }
    return null;
  }
  const pool=HISTORICAL_TIERS[tier]||[];
  for(let n=0;n<900&&pool.length;n++){
    const [,e]=pool[Math.floor(Math.random()*pool.length)];
    const p=snapshot(e.identity,e.start+Math.floor(Math.random()*Math.max(1,e.span)));
    if(p.tier===tier&&!owned.has(personKey(p))){save.keys.push(personKey(p));return p;}
  }
  return null;
}

function cnRowHTML(r){
  const cost=r.cost.map(([t,n])=>`<span class="craft-cost"><i style="background:${CN_TCOLOR[t]}"></i>${RARITIES[t].key} × ${n}</span>`).join('');
  let gain;
  if(r.type==='card'){
    gain=`<span class="craft-gain"><b style="color:${CN_TCOLOR[r.tier]}">${RARITIES[r.tier].key}</b>&nbsp;卡 × 1</span>`;
  }else{
    const key=r.pack;
    gain=`<span class="craft-gain"><canvas data-craft-pack="${key}" aria-hidden="true"></canvas>${safe(packKind(key).name)}<small>× ${packCards(key)}</small></span>`;
  }
  return `<div class="craft-row">${cost}<span class="craft-arrow">→</span>${gain}<button type="button" class="craft-go" id="craft-${r.id}" data-craft="${r.id}">合成</button></div>`;
}

let craftBuilt=false;
function buildCraft(){
  byId('craftCards').innerHTML=CN_RECIPES.filter(r=>r.type==='card').map(cnRowHTML).join('');
  byId('craftPacks').innerHTML=CN_RECIPES.filter(r=>r.type==='pack').map(cnRowHTML).join('');
  for(const cv of document.querySelectorAll('#craftPacks canvas[data-craft-pack]'))mountMiniPack(cv,cv.dataset.craftPack,.5,-.05);
  craftBuilt=true;
}

function renderCraft(){
  if(!craftBuilt)buildCraft();
  const bal=cnBalance(),total=bal.reduce((a,b)=>a+b,0);
  byId('craftCount').textContent=total?'可用 '+total+' 张':'';
  byId('craftPool').innerHTML=total
    ?bal.map((n,t)=>`<span class="craft-chip"><i style="background:${CN_TCOLOR[t]}"></i>${RARITIES[t].key} ${n}</span>`).join('')
    :'';
  const empty=!save.keys.length;
  if(empty)byId('craftPool').innerHTML='<span class="craft-none">还没有卡。先去开一包，再回来合 —— 下面的配方会一直列在这里。</span>';
  for(const r of CN_RECIPES){
    const btn=byId('craft-'+r.id);
    if(!btn)continue;
    const need=r.cost.reduce((s,[t,n])=>s+Math.max(0,n-(bal[t]||0)),0);
    btn.disabled=need>0;
    btn.textContent=need>0?('还差 '+need+' 张'):'合成';
  }
}

function cnShowCard(p,cost){
  const paid=cost.map(([t,n])=>`${n} 张 ${RARITIES[t].key}`).join(' ＋ ');
  openDialog('合成成功',`<p class="gift-lead">${paid}，换来了这一张。</p>
    <div class="craft-result"><article class="binder-card rarity-frame ${RARITIES[p.tier].key}">
      <span class="thumb"><canvas width="336" height="176" aria-hidden="true"></canvas></span>
      <span class="binder-meta"><strong>${safe(nameOf(p))}</strong><small>${safe(p.place)} · ${Math.floor(p.age/12)||p.age}${p.age>=12?'岁':'个月'}</small></span>
      <div class="portrait-meta binder-portrait-meta">${serial(p)}${cardGrade(p,personKey(p))}</div>
    </article>${p.tier>=3?`<p class="craft-bio"><b>小传</b>${safe(cnBioLine(p))}</p>`:''}</div>
    <div class="share-actions"><button type="button" class="claim" data-goto="binder">去图鉴看看</button></div>`);
  const cv=byId('dialogBody').querySelector('canvas');
  if(cv)portrait(cv,p);
}

/* ---- 页面与入口 ---- */
const CN_CRAFT_CSS=`
.craft h2{margin:4px 0 12px;font-size:26px;letter-spacing:.14em;display:flex;align-items:center;gap:12px}
.craft h2:after{content:"";flex:1;height:1px;background:linear-gradient(90deg,#b98e4c,#b98e4c00)}
.craft-count{font-size:11px;font-weight:750;letter-spacing:.08em;color:#96672c;white-space:nowrap}
.craft-lead{margin:0 0 14px;font-size:12.5px;line-height:1.65;color:#7d7282;letter-spacing:.01em}
.craft-pool{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 4px}
.craft-chip{display:inline-flex;align-items:center;gap:5px;padding:3px 9px;border-radius:999px;background:#fffdf6;
  box-shadow:inset 0 0 0 1px #ded2ba;font-size:11px;font-weight:750;letter-spacing:.06em;color:#221b25}
.craft-chip i{width:7px;height:7px;border-radius:50%;display:block}
.craft-h{display:flex;align-items:center;gap:10px;margin:20px 0 10px;font-size:13.5px;font-weight:750;letter-spacing:.18em;color:#221b25;text-indent:.18em}
.craft-h:after{content:"";flex:1;height:1px;background:linear-gradient(90deg,#b98e4c66,#b98e4c00)}
.craft-list{display:flex;flex-direction:column;gap:8px}
.craft-list.craft-hide{display:none}
.craft-row{display:flex;align-items:center;gap:8px;padding:9px 11px;border-radius:14px;
  background:linear-gradient(180deg,#fffdf7,#f7f0e3);box-shadow:inset 0 0 0 1px #e2d6c0,inset 0 1px 0 #fff,0 2px 6px -4px #6b5a4466}
.craft-cost{display:inline-flex;align-items:center;gap:5px;flex:none;font-size:12px;font-weight:750;letter-spacing:.04em;color:#221b25}
.craft-cost i{width:7px;height:7px;border-radius:50%;display:block}
.craft-arrow{flex:none;font-size:11px;color:#96672c;opacity:.75}
.craft-gain{flex:1;display:inline-flex;align-items:center;gap:7px;min-width:0;font-size:12px;font-weight:750;color:#221b25}
.craft-gain canvas{width:20px;height:28px;flex:none;filter:drop-shadow(0 2px 2px #2a1a3a44)}
.craft-gain small{font-size:10.5px;font-weight:750;color:#96672c}
.craft-go{flex:none;min-width:64px;height:27px;padding:0 8px;border:0;border-radius:14px;font-size:11px;font-weight:750;letter-spacing:.06em;
  color:#f6efdf;background:linear-gradient(180deg,#3a3152,#1f1933);box-shadow:inset 0 1px 0 #ffffff2e,0 2px 6px -3px #1c1630aa;cursor:pointer}
.craft-go:disabled{background:#221b2510;color:#a99fae;box-shadow:inset 0 0 0 1px #e2d6c0;letter-spacing:0;cursor:default}
.craft-none{display:block;padding:22px 4px;text-align:center;font-size:12.5px;line-height:1.7;color:#7d7282}
.craft-result{display:flex;flex-direction:column;align-items:center;gap:8px;padding:2px 0 10px}
.craft-result .binder-card{width:196px}
.craft-bio{margin:0;max-width:260px;font-size:11.5px;line-height:1.55;color:#4a3f52;text-align:center}
.craft-bio b{display:block;font-size:9.5px;letter-spacing:.16em;color:#96672c;margin-bottom:2px}
`;
{
  const st=document.createElement('style');st.id='craftStyle';st.textContent=CN_CRAFT_CSS;document.head.appendChild(st);
}
const craftSection=document.createElement('section');
craftSection.className='market craft';craftSection.id='craftView';craftSection.hidden=true;
craftSection.setAttribute('aria-labelledby','craftTitle');
craftSection.innerHTML=`<h2 id="craftTitle">齐心<span class="craft-count" id="craftCount"></span></h2>
  <p class="craft-lead">众人拾柴。把手里多余的卡投进炉里，换一张更难得的，或者换一整包。收藏（♥）里的卡不会被拿去。</p>
  <div class="craft-pool" id="craftPool"></div>
  <h3 class="craft-h">合成人物</h3>
  <div class="craft-list" id="craftCards"></div>
  <h3 class="craft-h">合成卡包</h3>
  <div class="craft-list" id="craftPacks"></div>`;
document.querySelector('#frame > main').appendChild(craftSection);
views.craft=craftSection;

const craftButton=document.createElement('button');
craftButton.type='button';craftButton.className='entry';craftButton.id='craftButton';
craftButton.innerHTML=`<span class="entry-icon"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4.4c1.9 2.9 4.7 4.5 4.7 7.9a4.7 4.7 0 0 1-9.4 0c0-3.4 2.8-5 4.7-7.9Z"/><path d="M5 19.2 19 15.4M5 15.4 19 19.2"/></svg></span><span>齐心</span>`;
byId('marketButton').before(craftButton);
/* 底部栏从 4 格变 5 格：先就地改一次列数，后面 renderDock 再按可见按钮数算 */
{
  const dock=document.querySelector('.home-entries');
  if(dock)dock.style.gridTemplateColumns='repeat('+[...dock.children].filter(b=>!b.hidden).length+',1fr)';
}
tabIds.craft='craftButton';
craftButton.addEventListener('click',()=>{
  if(opening||chestBusy)return;
  sfx('nav');renderCraft();show('craft');
});

/* 底部栏列数写死了 3+市场，改成按可见按钮数 */
const cnRenderDock=renderDock;
renderDock=function(){
  cnRenderDock();
  const nav=document.querySelector('.home-entries');
  if(nav)nav.style.gridTemplateColumns='repeat('+[...nav.children].filter(b=>!b.hidden).length+',1fr)';
};

/* ---- 操作 ---- */
craftSection.addEventListener('click',event=>{
  const btn=event.target.closest('[data-craft]');
  if(!btn||btn.disabled)return;
  const r=CN_RECIPES.find(x=>x.id===btn.dataset.craft);
  if(!r)return;
  if(r.type==='card'){
    if(!cnSpend(r.cost))return;
    const p=cnNewCard(r.tier);
    storeSave();renderCraft();
    if(!p){openDialog('炉火未旺','<p class="gift-lead">这一档暂时没能炼出新的卡，材料已退回你的图鉴。</p>');return;}
    sfx('levelUp');cnShowCard(p,r.cost);
  }else{
    if(!cnSpend(r.cost))return;
    const key=r.pack,n=packCards(key);
    save.packs[key]=(save.packs[key]||0)+n;
    if(!save.packs[save.currentPack])save.currentPack=key;
    storeSave();renderCraft();sfx('claim');
    try{syncCurrentPack();renderTray();}catch(e){}
    openDialog('已入包库',`<p class="gift-lead">${safe(packKind(key).name)} × ${n} 已经放进主页的卡包栏。</p>
      <div class="share-actions"><button type="button" class="claim" data-goto="home">去开包</button></div>`);
  }
});
dialog.addEventListener('click',event=>{
  const go=event.target.closest('[data-goto]');
  if(!go)return;
  dialog.close();
  show(go.dataset.goto);
});

/* 献出的卡仍计入奖杯：临时把 merged 缝进 save.keys 再算一次 */
const cnTrophyStats=trophyStats;
trophyStats=function(){
  const keys=save.keys,extra=save.merged||[];
  if(!extra.length)return cnTrophyStats();
  save.keys=keys.concat(extra);
  try{return cnTrophyStats();}finally{save.keys=keys;}
};
"""

# 四、SSR+ 小传（牌面折叠条）
#    文案在构建期从 data/bios.json 内联进来，运行时不联网；键是 QID，
#    缺 QID 的四位母版人物用 "n:姓名" 作键。
BIO_JS_TPL = r"""
/* ================= v3：SSR+ 小传 ================= */
const CN_BIOS=__BIOS__;
function cnBioLine(p){
  if(!p||p.tier<3)return '';
  const q=p.historical&&p.historical.qid;
  const hit=q?CN_BIOS[q]:null;
  if(hit)return hit;
  /* 普通人极小概率升到 SSR：用结构化事实兜一句，界面不留空 */
  const era=p.era||'',place=p.place||'',role=p.role||'';
  return (era?era:'')+(place?place+'人':'')+(role?'，'+role:'')+'。';
}
function cnAttachBio(p){
  if(!p||p.tier<3)return;
  const line=cnBioLine(p);
  if(!line)return;
  const content=card&&card.querySelector('.record-content');
  const origin=content&&content.querySelector('.origin');
  if(!origin)return;
  const sec=document.createElement('section');
  sec.className='cn-bio';
  sec.dataset.tier=String(p.tier);
  sec.setAttribute('aria-label','人物小传');
  /* v3.1：去掉展开按钮，直接显示全文（全库最长 42 字，实测 2 行） */
  sec.innerHTML='<div class="cn-bio-head"><b>小传</b><i class="cn-bio-grade"></i></div><p class="cn-bio-text"></p>';
  sec.querySelector('.cn-bio-text').textContent=line;
  sec.querySelector('.cn-bio-grade').textContent=RARITIES[p.tier].key;
  origin.insertAdjacentElement('afterend',sec);
  /* 重新算一次卡面字号，免得把天赋挤出去 */
  try{fitCardText();}catch(e){}
}
const cnRenderPerson=renderPerson;
renderPerson=function(p,source,animate){
  cnRenderPerson(p,source,animate);
  try{cnAttachBio(p);}catch(e){console.warn('bio attach interrupted',e);}
};

const CN_BIO_CSS=`
.cn-bio{margin:1cqi 0 0;padding:1cqi 2cqi 1cqi;border-radius:2cqi;background:#221b2508;
  box-shadow:inset 0 0 0 1px #221b2514,inset 2.5px 0 0 #b9aec4}
.cn-bio[data-tier="3"]{box-shadow:inset 0 0 0 1px #221b2514,inset 2.5px 0 0 #ff9412}
.cn-bio[data-tier="4"]{box-shadow:inset 0 0 0 1px #221b2514,inset 2.5px 0 0 #ff3d7f}
.cn-bio-head{display:flex;align-items:center;justify-content:space-between;gap:8px}
.cn-bio-head b{font-size:clamp(7.4px,2.85cqi,9.5px);letter-spacing:.16em;color:#96672c;font-weight:750;line-height:1.15}
.cn-bio-grade{font-style:normal;font-size:clamp(7.4px,2.8cqi,9.5px);font-weight:750;letter-spacing:.08em;color:#8a7d92;line-height:1.15}
.cn-bio[data-tier="3"] .cn-bio-grade{color:#c26a00}
.cn-bio[data-tier="4"] .cn-bio-grade{color:#e0007a}
.cn-bio-text{margin:.35cqi 0 0;font-size:clamp(8.6px,3.25cqi,10.8px);line-height:1.42;color:#4a3f52;
  display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden}
`;
{
  const st=document.createElement('style');st.id='bioStyle';st.textContent=CN_BIO_CSS;document.head.appendChild(st);
}
"""


def bio_js():
    """把小传文案内联进补丁（键为 QID 或 n:姓名）。"""
    path = os.path.join(HERE, 'data', 'bios.json')
    if not os.path.exists(path):
        print('! data/bios.json 不存在，小传将只有结构化兜底')
        return BIO_JS_TPL.replace('__BIOS__', '{}')
    bios = json.load(open(path, encoding='utf-8'))
    payload = json.dumps(bios, ensure_ascii=False, separators=(',', ':'))
    print('bios', len(bios), 'chars', len(payload))
    return BIO_JS_TPL.replace('__BIOS__', payload)


# 五、一键连开
#    同一包种一次开 n=min(10,库存) 个，结算口径与单包完全一致；
#    结果不逐张翻，改成一屏汇总墙（按档位降序，点开看单卡详情与小传）。
BATCH_JS = r"""
/* ================= v3：一键连开 ================= */
const CN_BATCH_CAP=10;
function cnBatchAllowed(){
  const name=String(save.currentPack).split(':')[0];
  return name!=='past'&&name!=='namesake';
}
function cnBatchCount(){
  if(!cnBatchAllowed())return 0;
  const have=Math.max(0,Number(save.packs[save.currentPack])||0);
  return Math.min(CN_BATCH_CAP,have);
}

/* ---- 入口：卡包下方一枚胶囊按钮 ----
   注意：按钮只按"当前包种 + 库存"决定显隐，不看 opening/chestBusy/screen。
   v3 里它把这几个条件也写进了显隐判断，首屏入场动画期间被调一次就藏起来，
   动画结束后没有人再调，于是整屏看不到（v3.1 的 bug 修复点）。 */
const batchWrap=document.createElement('div');
batchWrap.className='batch-wrap';batchWrap.id='batchWrap';batchWrap.hidden=true;
batchWrap.innerHTML='<button type="button" class="batch-btn" id="batchButton"></button>';
stage.insertAdjacentElement('afterend',batchWrap);
const batchButton=batchWrap.querySelector('#batchButton');

function cnBatchLog(reason,data){
  try{
    const log=window.__cn&&window.__cn.batchLog;
    if(!log)return;
    log.push(Object.assign({r:reason,t:Date.now()},data));
    if(log.length>200)log.shift();
  }catch(e){}
}

function cnSyncBatch(reason){
  reason=reason||'manual';
  const allowed=cnBatchAllowed();
  const have=allowed?Math.max(0,Number(save.packs[save.currentPack])||0):0;
  const n=Math.min(CN_BATCH_CAP,have);
  const busy=!!(opening||chestBusy);
  if(!allowed||have<1){batchWrap.hidden=true;cnBatchLog(reason,{n,have,hidden:1,busy});return;}
  batchWrap.hidden=false;
  batchButton.disabled=n<2||busy;
  batchButton.innerHTML=n>=2
    ?'<b>连开 ×'+n+'</b><i>共 '+n*packCards(save.currentPack)+' 张</i>'
    :'<b>连开 ×1</b><i>还需 1 包</i>';
  cnBatchLog(reason,{n,have,hidden:0,busy,disabled:batchButton.disabled});
}

/* 只要库存/当前包变了就同步：读写存档、切包、领包、合成、回主页、窗口尺寸 */
const cnRenderTray=renderTray;
renderTray=function(){cnRenderTray();try{cnSyncBatch('renderTray');}catch(e){}};
const cnSyncCurrentPack=syncCurrentPack;
syncCurrentPack=function(){const r=cnSyncCurrentPack.apply(this,arguments);try{cnSyncBatch('syncCurrentPack');}catch(e){}return r;};
const cnPrepareNext=prepareNext;
prepareNext=function(){const r=cnPrepareNext.apply(this,arguments);try{cnSyncBatch('prepareNext');}catch(e){}return r;};
const cnShow=show;
show=function(target){const r=cnShow.apply(this,arguments);if(target==='home'){try{cnSyncBatch('show-home');}catch(e){}}return r;};
try{
  byId('marketView').addEventListener('click',event=>{
    if(!event.target.closest('[data-claim],[data-free],[data-base]'))return;
    setTimeout(()=>{try{cnSyncBatch('market-claim');}catch(e){}},0);
  });
}catch(e){}
try{
  craftSection.addEventListener('click',event=>{
    if(!event.target.closest('[data-craft]'))return;
    setTimeout(()=>{try{cnSyncBatch('craft');}catch(e){}},0);
  });
}catch(e){}
addEventListener('resize',()=>{try{cnSyncBatch('resize');}catch(e){}});
addEventListener('orientationchange',()=>{try{cnSyncBatch('orientationchange');}catch(e){}});
/* 首屏兜底：入场动画结束时再补两次，和任何"藏了没还"的路径说再见 */
[0,600,1500,3000].forEach(ms=>setTimeout(()=>{try{cnSyncBatch('boot-'+ms);}catch(e){}},ms));

function cnSyncLevel(){
  levelShown.lv=save.level.lv;
  levelShown.charge=save.level.charge;
  levelShown.tints=(save.level.tints||[]).slice(-LEVEL_CELLS);
  renderLevel();
}

/* ---- 结算 ---- */
function cnBatchOpen(n){
  const key=save.currentPack;
  if(!cnBatchAllowed()||n<2||(save.packs[key]||0)<n)return;
  if(pending||save.pending){
    try{parkPending();}catch(e){}
    /* 只有 save.pending 没有内存态（老存档/异常退出）时，它只是预抽结果，
       包数还没扣，直接丢掉不会损失任何东西 */
    if(save.pending)save.pending=null;
  }
  const per=packCards(key),seen=new Set(save.keys),cards=[];
  let done=0;
  try{
    for(let pack=0;pack<n;pack++){
      const progress=packPityProgress(),people=[];
      for(let i=0;i<per;i++){
        const next=drawFromPack(key,save.drama,progress.lv);
        const who=availableWish(next.person,new Set(save.wishHistory));
        collectCard(who,next.queue);
        advancePackPity(progress,who.tier);
        people.push(who);
      }
      try{trophyOnPack(key,people);}catch(e){}
      try{pityAfterPack(people);}catch(e){}
      save.draws++;try{trophyDay();}catch(e){}
      save.packs[key]=(save.packs[key]||0)-1;done++;
      for(const p of people){
        const k=personKey(p);
        cards.push({p,isNew:!seen.has(k)});seen.add(k);
        try{gainExp(p.tier);}catch(e){}
      }
    }
  }finally{
    if((save.packs[key]||0)<=0)delete save.packs[key];
    if(!save.packs[save.currentPack])save.currentPack=ownedPacks()[0]??'base:1';
    try{cnSyncLevel();}catch(e){}
    try{storeSave();counters();syncCurrentPack();renderTray();}catch(e){}
  }
  if(cards.length)cnRenderBatch(key,cards,done);
}

/* ---- 结果墙 ---- */
const batchSection=document.createElement('section');
batchSection.className='batch';batchSection.id='batchView';batchSection.hidden=true;
batchSection.innerHTML=`
  <div class="batch-head"><h2>连开结果</h2><button type="button" class="batch-back" id="batchBack">返回主页</button></div>
  <p class="batch-sum" id="batchSum"></p>
  <div class="batch-grid" id="batchGrid"></div>
  <div class="batch-foot"><button type="button" class="primary" id="batchDone">收下，回主页</button></div>`;
document.querySelector('#frame > main').appendChild(batchSection);
views.batch=batchSection;

let cnBatchIO=null;
function cnBatchObserve(cv,p){
  cv.__p=p;
  if(typeof IntersectionObserver!=='function'){portrait(cv,p);return;}
  if(!cnBatchIO)cnBatchIO=new IntersectionObserver(es=>{
    for(const en of es){
      if(!en.isIntersecting)continue;
      const c=en.target;if(c.__p)try{portrait(c,c.__p);}catch(e){}
      cnBatchIO.unobserve(c);
    }
  },{rootMargin:'160px'});
  cnBatchIO.observe(cv);
}

function cnRenderBatch(key,cards,n){
  const kind=packKind(key);
  byId('batchHeadName')||0;
  batchSection.querySelector('h2').textContent='连开 · '+kind.name;
  const fresh=cards.filter(c=>c.isNew).length;
  const best=Math.max(...cards.map(c=>c.p.tier));
  byId('batchSum').innerHTML='连开 <b>'+n+'</b> 个 · 共 <b>'+cards.length+'</b> 张 · 新收 <b>'+fresh+
    '</b> 张 · 最高 <b class="batch-best '+RARITIES[best].key+'">'+RARITIES[best].key+'</b>';
  const grid=byId('batchGrid');
  grid.innerHTML='';
  cards.sort((a,b)=>b.p.tier-a.p.tier||b.p.score-a.p.score);
  cards.forEach((c,i)=>{
    const el=document.createElement('button');
    el.type='button';
    el.className='batch-card rarity-frame '+RARITIES[c.p.tier].key+(c.isNew?'':' owned');
    el.style.setProperty('--i',String(Math.min(i,24)));
    el.innerHTML='<canvas width="168" height="88" aria-hidden="true"></canvas>'+
      '<span class="batch-meta"><b></b><i>'+RARITIES[c.p.tier].key+(c.isNew?' 新':'')+'</i></span>';
    el.querySelector('.batch-meta b').textContent=nameOf(c.p);
    el.__card=c;
    grid.appendChild(el);
    cnBatchObserve(el.querySelector('canvas'),c.p);
  });
  show('batch');
  try{sfx('burst',best);}catch(e){}
  grid.scrollTop=0;
  batchSection.scrollTop=0;
}

byId('batchGrid').addEventListener('click',event=>{
  const tile=event.target.closest('.batch-card');
  if(!tile||!tile.__card)return;
  try{sfx('nav');}catch(e){}
  renderPerson(tile.__card.p,'batch',false);
  byId('resultBackLabel').textContent='返回连开';
  ctaRow.hidden=true;
});
byId('batchBack').addEventListener('click',()=>{try{sfx('nav');}catch(e){}show('home');cnSyncBatch();});
byId('batchDone').addEventListener('click',()=>{
  try{sfx('nav');}catch(e){}
  try{prepareNext();}catch(e){show('home');}
  setTimeout(()=>{try{cnSyncBatch();checkTrophies();}catch(e){}},60);
});
byId('resultBack').addEventListener('click',event=>{
  if(resultSource!=='batch')return;
  event.stopImmediatePropagation();event.preventDefault();
  show('batch');
},true);

batchButton.addEventListener('click',()=>{
  if(opening||chestBusy||screen!=='home')return;
  const n=cnBatchCount();
  if(n<2)return;
  try{sfx('claim');}catch(e){}
  batchButton.disabled=true;
  try{cnBatchOpen(n);}catch(e){console.warn('batch interrupted',e);}
  batchButton.disabled=false;
});

const CN_BATCH_CSS=`
.batch-wrap{display:flex;justify-content:center;padding:6px 0 2px;flex:none}
.batch-btn{display:inline-flex;align-items:baseline;gap:7px;padding:7px 16px;border:0;border-radius:999px;
  background:linear-gradient(180deg,#fffdf6,#f3ead9);box-shadow:inset 0 0 0 1px #d8c9ad,0 2px 0 #cbb99a,0 8px 14px -10px #2a1c1070;
  font:inherit;font-size:12px;font-weight:750;letter-spacing:.1em;color:#221b25;cursor:pointer}
.batch-btn i{font-style:normal;font-size:10px;font-weight:600;letter-spacing:.04em;color:#8a7d92}
.batch-btn:active{transform:translateY(1px)}
.batch-btn[disabled]{opacity:.5;cursor:default;box-shadow:inset 0 0 0 1px #d8c9ad,0 2px 0 #e3d8c4}
@media (max-height:640px){.batch-wrap{padding:2px 0 0}.batch-btn{padding:5px 12px;font-size:11px}.batch-btn i{font-size:9px}}
.batch{padding:0 16px 26px}
.batch-head{display:flex;align-items:center;gap:12px;margin:8px 0 8px}
.batch-head h2{margin:0;flex:1;font-size:20px;letter-spacing:.1em}
.batch-back{border:0;background:none;font:inherit;font-size:11.5px;color:#7d7282;letter-spacing:.06em;cursor:pointer;text-decoration:underline;text-underline-offset:3px}
.batch-sum{margin:0 0 12px;font-size:12px;line-height:1.6;color:#7d7282;letter-spacing:.01em}
.batch-sum b{font-weight:750;color:#221b25}
.batch-best.UR{color:#e0007a}.batch-best.SSR{color:#c26a00}.batch-best.SR{color:#7a3fe0}
.batch-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:9px}
.batch-card{position:relative;display:flex;flex-direction:column;gap:5px;padding:6px;border:0;border-radius:12px;
  background:#fffdf6;box-shadow:inset 0 0 0 1px #ded2ba,0 2px 0 #e3d8c4;font:inherit;color:#221b25;
  cursor:pointer;text-align:left;animation:tile-in .42s var(--ease) both;animation-delay:calc(var(--i,0)*16ms)}
.batch-card canvas{width:100%;height:auto;display:block;border-radius:7px;background:#e9e3d7}
.batch-meta{display:flex;align-items:center;justify-content:space-between;gap:5px;font-size:11px;line-height:1.2}
.batch-meta b{font-weight:750;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.batch-meta i{font-style:normal;font-weight:750;font-size:9.5px;letter-spacing:.06em;color:#8a7d92;flex:none}
.batch-card.UR{box-shadow:inset 0 0 0 1.6px #ff3d7f,0 2px 0 #e3d8c4,0 8px 16px -12px #ff3d7f}
.batch-card.SSR{box-shadow:inset 0 0 0 1.6px #ff9412,0 2px 0 #e3d8c4}
.batch-card.SR{box-shadow:inset 0 0 0 1.4px #8b4dff,0 2px 0 #e3d8c4}
.batch-card.R{box-shadow:inset 0 0 0 1.2px #2f7bff,0 2px 0 #e3d8c4}
.batch-card.owned{opacity:.66}
.batch-card.UR .batch-meta i{color:#e0007a}
.batch-card.SSR .batch-meta i{color:#c26a00}
.batch-card.SR .batch-meta i{color:#7a3fe0}
.batch-card.R .batch-meta i{color:#2f6fe0}
.batch-foot{display:flex;justify-content:center;margin:20px 0 4px}
`;
{
  const st=document.createElement('style');st.id='batchStyle';st.textContent=CN_BATCH_CSS;document.head.appendChild(st);
}
"""


# 六、PC 键盘操作
#    WASD / 方向键做几何空间导航，Enter 确认，Esc 逐层返回，空格撕包/下一张。
#    母版只有 Tab 切 kbd 类，没有任何方向键逻辑，所以这一层是纯新增。
KEYS_JS = r"""
/* ================= v3.1：键盘操作 ================= */
const CN_NAV_SEL='button:not([disabled]),[href],[data-person],[data-claim],[data-free],[data-base],[data-craft],[tabindex="0"]';
const CN_DIR_KEYS={w:'up',a:'left',s:'down',d:'right',W:'up',A:'left',S:'down',D:'right',
  ArrowUp:'up',ArrowLeft:'left',ArrowDown:'down',ArrowRight:'right'};

function cnVisible(el){
  if(!el||el.disabled)return false;
  if(el.closest('[hidden]'))return false;
  const r=el.getBoundingClientRect();
  if(r.width<8||r.height<8)return false;
  const s=getComputedStyle(el);
  return s.visibility!=='hidden'&&s.display!=='none'&&Number(s.opacity)>0.05;
}
function cnCandidates(){
  const dlg=document.getElementById('dialog');
  const scope=(dlg&&dlg.open)?dlg:document;
  /* 收藏心、语言、关于这类小图标不参与 WASD 导航（Tab 仍可到达） */
  return [...scope.querySelectorAll(CN_NAV_SEL)].filter(el=>cnVisible(el)&&!el.closest('.favorite,.binder-favorite,.lang-button,.about-button'));
}
let cnRing=null;
function cnSetRing(el){
  if(cnRing===el)return;
  if(cnRing)cnRing.classList.remove('kb-ring');
  cnRing=el;
  if(el)el.classList.add('kb-ring');
}
function cnFocus(el){
  if(!el)return;
  try{el.focus({preventScroll:true});}catch(e){try{el.focus();}catch(e2){}}
  cnSetRing(el);
  try{el.scrollIntoView({block:'nearest',inline:'nearest'});}catch(e){}
}
function cnBox(el){const r=el.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2};}
function cnCurrent(){
  const a=document.activeElement;
  if(a&&a!==document.body&&a.matches&&a.matches(CN_NAV_SEL)&&cnVisible(a))return a;
  if(cnRing&&cnVisible(cnRing))return cnRing;
  const all=cnCandidates();
  if(!all.length)return null;
  const cx=innerWidth/2,cy=innerHeight/2;
  return all.map(el=>{const c=cnBox(el);return {el,d:(c.x-cx)*(c.x-cx)+(c.y-cy)*(c.y-cy)};})
    .sort((p,q)=>p.d-q.d)[0].el;
}
function cnMove(dir){
  const all=cnCandidates();
  if(!all.length)return;
  const cur=cnCurrent();
  if(!cur){cnFocus(all[0]);return;}
  const c=cnBox(cur);
  const v={up:[0,-1],down:[0,1],left:[-1,0],right:[1,0]}[dir];
  let best=null;
  for(const el of all){
    if(el===cur)continue;
    const p=cnBox(el),dx=p.x-c.x,dy=p.y-c.y;
    const proj=dx*v[0]+dy*v[1];
    if(proj<6)continue;
    const perp=Math.abs(dx*v[1]-dy*v[0]);
    /* 小图标（收藏心、语言、关于）降权，主操作（卡片、主按钮、底栏）加权 */
    const secondary=el.closest('.favorite,.binder-favorite,.lang-button,.about-button,.gift-button');
    const main=el.matches('.binder-open,.primary,.claim,.batch-card,.entry,#pouch,.craft-row button');
    const weight=secondary?2.1:(main?0.82:1);
    const score=(proj+perp*2.2)*weight;
    if(!best||score<best.score)best={el,score};
  }
  if(best)cnFocus(best.el);
}
function cnPrimary(){
  if(typeof screen!=='undefined'&&screen==='home'){
    const pouch=document.getElementById('pouch');
    if(pouch){pouch.click();return true;}
  }
  const view=[...document.querySelectorAll('#frame > main > section')].filter(s=>!s.hidden)[0];
  if(view){
    const b=[...view.querySelectorAll('.primary,.claim')].find(cnVisible);
    if(b){b.click();return true;}
  }
  const dock=[...document.querySelectorAll('.home-entries .entry')].find(cnVisible);
  if(dock){dock.click();return true;}
  return false;
}
function cnBack(){
  const dlg=document.getElementById('dialog');
  if(dlg&&dlg.open){try{dlg.close();}catch(e){}return true;}
  if(typeof screen!=='undefined'&&screen==='result'){
    const back=document.getElementById('resultBack');
    if(back&&back.offsetParent){back.click();return true;}
  }
  if(typeof screen!=='undefined'&&screen!=='home'){
    const home=document.getElementById('homeButton');
    if(home){home.click();return true;}
  }
  return false;
}
function cnTyping(el){
  if(!el)return false;
  const t=el.tagName;
  return t==='INPUT'||t==='TEXTAREA'||t==='SELECT'||el.isContentEditable===true;
}

let cnHintShown=false;
function cnHint(){
  if(cnHintShown)return;
  cnHintShown=true;
  try{if(sessionStorage.getItem('cn-kbd-hint'))return;sessionStorage.setItem('cn-kbd-hint','1');}catch(e){}
  const el=document.createElement('div');
  el.className='cn-hint';el.id='cnHint';
  el.textContent='WASD 移动 · Enter 确认 · Esc 返回 · 空格开包';
  document.body.appendChild(el);
  setTimeout(()=>{el.classList.add('out');setTimeout(()=>el.remove(),400);},2800);
}

document.addEventListener('keydown',event=>{
  if(event.ctrlKey||event.altKey||event.metaKey)return;
  const active=document.activeElement;
  if(cnTyping(active))return;
  const dir=CN_DIR_KEYS[event.key];
  if(dir){
    event.preventDefault();
    document.body.classList.add('kbd');
    cnMove(dir);
    cnHint();
    return;
  }
  if(event.key==='Enter'){
    const cur=active&&active.matches&&active.matches(CN_NAV_SEL)&&cnVisible(active)?active:null;
    if(cur){
      /* 原生 button/a 自己会响应 Enter，这里只补委派元素 */
      if(!/^(BUTTON|A)$/i.test(cur.tagName)){event.preventDefault();cur.click();cnHint();}
      return;
    }
    event.preventDefault();
    cnPrimary();
    cnHint();
    return;
  }
  if(event.key===' '||event.code==='Space'){
    if(active&&/^(BUTTON|A)$/i.test(active.tagName)&&cnVisible(active))return; /* 保留原生空格 */
    event.preventDefault();
    if(typeof screen!=='undefined'&&screen==='home'){
      const pouch=document.getElementById('pouch');
      if(pouch)pouch.click();
    }else if(typeof screen!=='undefined'&&screen==='result'){
      const cta=document.querySelector('.cta-row .primary');
      if(cta&&cta.offsetParent)cta.click();else cnPrimary();
    }else cnPrimary();
    cnHint();
    return;
  }
  if(event.key==='Escape'){
    if(cnBack()){event.preventDefault();cnSetRing(null);}
  }
},false);

/* 关于弹窗补一张键位表 */
const cnShowAbout=showAbout;
showAbout=function(){
  cnShowAbout.apply(this,arguments);
  try{
    const body=byId('dialogBody');
    if(!body||body.querySelector('.cn-keys'))return;
    const sec=document.createElement('div');
    sec.className='cn-keys';
    sec.innerHTML='<h3>键盘操作</h3><dl>'+
      '<div><dt>W A S D / 方向键</dt><dd>在按钮、卡包、报价、卡片之间移动</dd></div>'+
      '<div><dt>Enter</dt><dd>确认当前焦点</dd></div>'+
      '<div><dt>Esc</dt><dd>关弹窗 / 返回上一层</dd></div>'+
      '<div><dt>空格</dt><dd>主页撕包，详情页下一张</dd></div>'+
      '<div><dt>Tab</dt><dd>按浏览器默认顺序切换焦点</dd></div>'+
      '</dl>';
    body.appendChild(sec);
  }catch(e){}
};

/* 鼠标一动就退出键盘模式，免得焦点环留在屏幕上 */
document.addEventListener('pointerdown',()=>{cnSetRing(null);},true);

const CN_KEYS_CSS=`
.kb-ring{outline:2px solid #c9a227!important;outline-offset:3px!important;border-radius:14px;
  box-shadow:0 0 0 6px #c9a2272e!important}
.cn-hint{position:fixed;left:50%;bottom:96px;transform:translateX(-50%);z-index:80;
  padding:9px 15px;border-radius:999px;background:#221b25ee;color:#f6efdf;
  font-size:12px;letter-spacing:.06em;line-height:1;white-space:nowrap;
  box-shadow:0 10px 22px -10px #000a;transition:opacity .35s,transform .35s}
.cn-hint.out{opacity:0;transform:translateX(-50%) translateY(6px)}
.cn-keys{margin:16px 0 2px;padding-top:12px;border-top:1px solid #221b2518}
.cn-keys h3{margin:0 0 8px;font-size:12px;letter-spacing:.14em;color:#96672c}
.cn-keys dl{margin:0;display:grid;gap:6px}
.cn-keys dl>div{display:flex;gap:10px;font-size:11.5px;line-height:1.5;color:#4a3f52}
.cn-keys dt{flex:none;min-width:104px;font-weight:750;color:#221b25;letter-spacing:.02em}
.cn-keys dd{margin:0;color:#7d7282}
`;
{
  const st=document.createElement('style');st.id='keysStyle';st.textContent=CN_KEYS_CSS;document.head.appendChild(st);
}
"""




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
        ("      const pool=HISTORICAL_ROWS.filter(row=>f.countries?f.countries.includes(row[11]):filterAccepts({...f,profiles:null,places:null},identityOf(row[0])));",
         "      const pool=HISTORICAL_ROWS.filter(row=>!retiredHistoricalIds.has(row[0])&&(f.countries?f.countries.includes(row[11]):filterAccepts({...f,profiles:null,places:null},identityOf(row[0]))));"),
        ("  return drawFromPack('base:1',save.drama,lv).person;",
         "  return cnFallbackCard(kind)??drawFromPack('base:1',save.drama,lv).person;"),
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
  save,personKey,packKind,packCards,packTiers,HISTORICAL_TIERS,paintLabel,rollShelf,CN_SHELF,CN_SHELF_W,
  renderPerson,fitCardText,REGIONAL_RESERVES,drawDramaticPack,rollCardTier,requiredDrama,drawTierCandidate,BIRTH_GROUP_WEIGHTS,
  lastWant:()=>cnLastWant,lastMiss:()=>cnLastMiss,renderDock,
  batchShow:list=>cnRenderBatch('famous:1',list.map(([k,t])=>({p:loadPerson(k),isNew:t})),list.length),
  batchLog:[],syncBatch:r=>cnSyncBatch(r||'manual'),
  resetKeys:()=>{save.keys=[];save.favorites=[];save.merged=[];},
  seed:(n=60)=>{const out=[];for(const row of HISTORICAL_ROWS){if(out.length>=n)break;const it=identityOf(row[0]);const p=snapshot(it,Math.max(12,Math.floor(it.maxAge*.62)));const k=personKey(p);if(save.keys.includes(k))continue;save.keys.push(k);out.push([k,p.tier]);}return out;},
  drawOne:k=>{const r=drawFromPack(k,undefined,30);const p=r.person;return {name:p.name,nation:p.nation,tier:p.tier,key:personKey(p)};},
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
""" + PACK_JS + ART_JS + CRAFT_JS + bio_js() + BATCH_JS + KEYS_JS


if __name__ == '__main__':
    main()
