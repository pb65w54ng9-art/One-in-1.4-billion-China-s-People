# 母本源码审计笔记

母本：`source/original.html`（7,333,554 字节，md5 `19ed2b2ba72a32fddcdd550f0dfccd1f`）

## 1. 整体形态

- 单个 HTML，4 个 `<script>`；主体是末尾一个 `(()=>{ ... })();` 巨型闭包，约 14,000 行。
- 字体以 base64 内联（Archive 衬线体 + Noto Sans CJK 子集），无外部资源依赖。
- 唯一的对外请求是 Google Tag Manager（`GTM-5GJG6JM5`）——需删除。
- 已内置 17 种语言，`zh`（简体中文）完整；`S2T` 简繁转换表亦在包内。

## 2. 关键数据字面量（源码偏移，构建脚本据此替换）

| 常量 | 起始 | 结束 | 字节 |
|---|---|---|---|
| `HISTORICAL_ROWS_ALL` | 1,855,498 | 2,156,802 | 301,304 |
| `RETIRED_HISTORICAL_IDS` | 2,156,885 | 2,158,544 | 1,659 |
| `HISTORICAL_FAME_ORDER_ALL` | 2,158,651 | 2,182,145 | 23,494 |
| `HISTORICAL_OCCUPATION_CODES_ALL` | 2,183,117 | 2,188,996 | 5,879 |
| `HISTORICAL_PROFILES` | 2,206,112 | 2,246,822 | 40,710 |
| `HISTORICAL_EDITORIAL_TALENTS` | 2,261,145 | 2,688,078 | 426,933 |
| `PACK_KINDS` | 2,977,844 | 2,978,540 | 696（+ 后续追加行） |
| `EPOCHS` | 2,690,001 | 2,691,769 | 768 |
| `BIRTH_ANCHORS` | 2,715,945 | 2,729,917 | 13,972 |
| `REGIONAL_RESERVES` | 3,010,045 | 3,133,988 | 123,943 |
| `TROPHY_TRACKS` | 5,502,804 | 5,508,083 | 5,279 |

## 3. 人物行格式（20 或 21 字段）

```js
[id, 姓名, 类别idx, 头衔, 出生月序, 出生日细节, 出生日,
 死亡月序, 死亡细节, 省/地区, 大区, 国家码, 女性,
 预留, QID, 天赋[[idx,名次,档]], 英文名, 相貌估值, 幸福估值, 死亡日]
```

- 月序 = `年*12 + (月-1)`；已核对蒋介石 `1887*12+9 = 22653`。
- 死亡月序 `null` = 在世（`life=null`，年龄上限钳到 59 岁）。
- `天赋` 留 `[]` → `famousTalents()` 按 7 大类 + 职业自动生成。

## 4. 加载期的关键推导（顺序敏感，必须在替换数据之后）

```js
HISTORICAL_ROWS      = HISTORICAL_ROWS_ALL.filter(row => row[7] !== null);  // 现存者被丢弃
HISTORICAL_OCCUPATIONS = new Map(ROWS_ALL.map((row,i)=>[row[0], NAMES[CODES_ALL[i]]]));  // 严格按索引对齐
HISTORICAL_FAME_ORDER = ORDER_ALL.filter(id => HISTORICAL_ROWS.some(r => r[0]===id));
HISTORICAL_FAME_INDEX = new Map(ORDER.map((id,i)=>[id,i]));
historicalFame        = new Map(ORDER.map((id,i)=>[id, i<900 ? i+1 : 1000+i-900+1]));  // 前 900 名气=至臻
HISTORICAL_TIERS      = 遍历 HISTORICAL_ROWS 逐人逐年龄段做 snapshot()
```

**推论**：
- 追加行必须同步追加同数量的职业码，否则索引错位。
- `HISTORICAL_FAME_ORDER_ALL` 必须**包含全部原有人物 id**，否则 `historicalFame` 缺失 → `HISTORICAL_TIERS` 构建时 `tier` 变 `undefined` 直接抛错。
- 要收录在世者，必须给行加第 21 位标记 `1`，并把过滤条件改为 `row[7]!==null || row[20]===1`。

## 5. 硬编码 ID 引用（不能删行，只能"退休"）

| 标识 | 引用次数 | 说明 |
|---|---|---|
| `CHIANG_ID` (88202537867) | 15 | 蒋介石，专属年龄段/角色/属性/愿望 |
| `BUFFETT_ID` (100000000001) | 12 | 巴菲特，被 `HISTORICAL_PROFILES` / `HISTORICAL_EDITORIAL_TALENTS` / 尾部 i18n 块引用 |
| `ZHANG_QIAN_ID` | 2 | 张骞，愿望修正 |
| `DAVID_RICARDO_ID` | 2 | 大卫·李嘉图，愿望修正 |
| `WU_ZETIAN_ROLES` | 3 | 武则天，专属角色时间线 |
| `LONGEVITY_IDS` | 2 | 长寿特例 |

→ 采用"退休而非删除"：非中国人物全部加入 `RETIRED_HISTORICAL_IDS`，`famousPackPool()` 与 `drawNamedCandidate()` 会自动跳过，但数据仍在，引用不断链。

## 6. 普通人生成链

```
baseIdentityOf(id)
  ├ BIRTH_PERIODS.findIndex(id <= period.last)   // 13 个时代，世界人口史拟合
  ├ monthOfBirth(id, epoch)                      // 用 BIRTH_ANCHORS 插值，依赖 id 落在该时代区间内
  ├ weighted(REGIONAL_WEIGHTS[epoch], REGIONS)   // 抽大区
  ├ culturalProfile(region, year, rng)           // 大区 → 文化档案 + 地名
  └ profileName(profile, female, birth, rng, id) // 姓名池
```

中国化只需替换"大区→档案"这一段，`BIRTH_PERIODS`/`BIRTH_ANCHORS` 完全不动（它们的 id 区间约束仍然成立）。

地名若不在 `PLACE_NATIONS` 中，`nationOf()` 返回 `null` → 卡面国旗/纹章缺失。新增省份需同步注册 `PLACE_NATIONS[省] = [['CN',1]]`。

## 7. 数值体系（不可等比缩放）

- `RARITIES[i].threshold` = 1e9 / 1e7 / 1e5 / 1e3，对应百分位 1% / 0.01% / 0.0001% / 0.000001%。
- `SCORE_A`、`N_SCORE_X[100]` 是按 1000 亿秩空间拟合的 X↔分数映射。
- `BIRTH_ANCHORS`（13×100）、`REGIONAL_RESERVES`（124KB）、`SCORE_HISTOGRAM`、`ATTRIBUTE_QUANTILES` 均与 1000 亿人口史绑定。

**结论**：稀有度是百分位定义，尺度无关。内部秩空间不动，对外换算 14 亿口径即可，概率与原站逐位一致。

## 8. 注入点

闭包尾部：

```js
updateSharedDock(screen);
setLang(detectLang(),false);paintLangButton();
fitTitle();
fitDock();
window.requestIdleCallback?.(prepareCardBackArt);
})();
```

在 `updateSharedDock(screen);` 之前插入覆盖块：此时全部 const/function 已定义、尚未启动，函数声明绑定可重新赋值，对象/数组常量可原地改写。
