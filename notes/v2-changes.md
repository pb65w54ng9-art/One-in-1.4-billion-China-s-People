# v2 改动说明

四项改动的实现位置、规则与验证方式。概率相关的实测数据在 `notes/regression.md` 第 7 节。

构建：`python build.py`（正式）/ `CN_DEBUG=1 python build.py`（带 `window.__cn` 测试钩子，输出 `build/app_dbg.html`）。
补丁注入点仍是母版末尾的 `document.body.dataset.screen??=screen;` 之前，母版引擎一行未改。

---

## 一、卡包图样：删掉外国图样，按原风格重画

### 问题

卡包封面走 `packLook()` 判定图样族：`famous → symbol → PACK_ART[base]('nation') → ERA_ART[base]('era') → JEWEL_PACKS('jewel') → globe`。
`PACK_ART.base` / `PACK_ART.rare` 根本不存在，所以基础包与稀有包一路落到最后的 `globe`——**画的是地球仪**；
时代包则是神庙、城堡、帆船。再加上货架里还残留着已经删掉的外国国别包（`restock()` 在补丁之前就跑完了），
于是出现"名字叫基础包、封面是外国国徽"的错位。

### 做法

1. **删图样**：`CN_DROP` 里的国别包，`delete PACK_ART[k]` 与 `delete NATION_ICONS[k]` 一并清掉（`const` 对象只能删键，不能重新赋值）。
2. **白名单出包**：重写 `rollShelf()`，只从 `CN_SHELF` 出包，从源头杜绝"没有图样的包被摆上货架"。
3. **重画**，全部沿用母版的 `disc` 画法与配色槽位（双色箔 + 高光 + 暗边）：

| 卡包 | 新图样 | 画法 |
| --- | --- | --- |
| 基础包 `base` | 摊开的书轴 | 上下两根轴 + 中间纸面 + 竖排墨线 |
| 稀有包 `rare` | 玉璧 | 双环 + 中心方孔（`arc` + `fillRect`） |
| 中国精选包 `cnRare` | 朱印 | 圆印 + 篆意方块，压在蓝箔上 |
| 上古～近现代 | 鼎 / 楼阁塔 / 福船 / 天际线 | 包装 `paintEraIcon`，按 `kind` 分派，其余转发原函数 |
| 黄金包 `gold` | 金元宝 | 弧形碗体 + 顶口线 + 高光弧 |
| 前世回忆包 `past` | 祥云纹底 + 沙漏 | 包装 `paintPattern`，青海波换成三云头错行排布 |
| 名人包 / 黄金名人包 | 剪影胸像 | 沿用母版 `symbol`，不涉国别 |

封面墙对照图：`build/v2-packfaces.png`（`node tools/packfaces.js` 生成，32 种包一次画完）。
实测：32 种包 `nation` 全为中国，货架 3 600 个包位里白名单外卡包 0 个。

---

## 二、货架刷新：普通 40 / 蓝 32 / 紫 20 / 金 8

母版 `rollShelf()` 写的档位是固定的，且候选来自全体 `PACK_KINDS`。v2 直接重写：

```js
const CN_SHELF={
  normal:['ancient','antiquity','medieval','earlymodern','modern','cn',
          'kid','youth','elder','women','men','genius','beauty','lucky','strong','happy','warrior'],
  blue:['cnRare','rare','ancientRare','antiquityRare','medievalRare','earlymodernRare','modernRare'],
  purple:['superRare','mega','past','namesake','famous'],
  gold:['gold','goldFamous'],
};
const CN_SHELF_W=[[40,'normal'],[32,'blue'],[20,'purple'],[8,'gold']];
```

- 每次 6 格，格内张数沿用母版公式（普通 3 或 5 张、蓝 3 张、超大稀有 10 张、其余 1 张）。
- 同一次刷新内按 `used` 去重，先在同档白名单里挑没出现过的，挑完才允许重复。
- **蓝档新增 5 个时代精选孪生包**（`ancientRare` … `modernRare`，权重 `[0,500,100,10,1]`，复用同一时代包
  的 `filter` 与同款徽记）。原本蓝档只有"中国精选包 / 稀有包"两种，32% 的蓝位会变成两款包轮播。
- 老存档迁移：`restock()` 在补丁之前跑完，可能把已删除的国别包写进 `save.market.offers`。补丁启动时检查一遍，
  命中白名单外的一律重掷。

实测（`node tools/audit_shelf.js`，600 次 × 6 格）：普通 39.2% / 蓝 34.2% / 紫 19.4% / 金 7.3%，31 种在售包全部出现。

---

## 三、「齐心」：合成玩法

### 规则

- 入口在底部栏第 4 格（市场之前），图标是与整套线性图标同笔宽的双手托举。
- **材料口径：任意卡都能献**，包括某张卡的唯一一张；**收藏（♥）里的卡不参与计数、不会被消耗**。
- 两种产出：**换人物卡**（4 档）、**换整包**（6 档）。配方如下：

| 配方 | 投入 | 产出 |
| --- | --- | --- |
| 炼 · R | N × 10 | R 卡 × 1 |
| 炼 · SR | R × 8 | SR 卡 × 1 |
| 炼 · SSR | SR × 8 | SSR 卡 × 1 |
| 炼 · UR | SSR × 10 | UR 卡 × 1 |
| 包 · 基础 | N × 12 | 基础包（5 张） |
| 包 · 中国 | N × 20 | 中国包（3 张） |
| 包 · 中国精选 | R × 10 | 中国精选包（1 张） |
| 包 · 超稀有 | R × 18 | 超稀有包（1 张） |
| 包 · 名人 | SR × 12 | 名人包（1 张） |
| 包 · 黄金名人 | SSR × 8 | 黄金名人包（1 张） |

设计意图：低档卡（N/R）是抽卡的主要产物，也是最容易堆积的垃圾；合成把它们变成"确定性的上升通道"。
投入产出比按期望值倒推——10 张 N 的期望价值约等于 1 张 R，SSR→UR 最贵（10 张），因为 UR 是全池最稀缺的一档。

### 实现要点

- **存档字段 `save.merged`**：`load()` 用固定字段白名单重建 `save`，新字段不会自动恢复，所以补丁里自己从
  `localStorage` 读回并过一遍 `validKey` 过滤。
- **献卡是"移出 keys、记进 merged"**，不是真删。奖杯统计 `trophyStats()` 实时遍历 `save.keys`，
  直接删卡会让已经拿到的奖杯回退；因此在算奖杯时把 `merged` 临时缝进 `keys` 再算，玩家看到的数字只增不减。
- **产出人物卡**走 `cnNewCard(tier)`：优先从历史池按档位取，取不到再从普通人身份空间里炼；
  炼不出来就退回材料并提示"炉火未旺"，不会白吃卡。
- **产出整包**直接写 `save.packs[key]`，并同步 `save.currentPack`，主页卡包栏立刻能看到。
- **底栏列数**：母版 `renderDock()` 里写死 `repeat(3+市场可见, 1fr)`，多一格会换行。
  包装 `renderDock()`，改成按 `.home-entries` 里可见按钮数算列数；插入按钮时也先就地改一次。
- **视觉**：与游戏内其它页面同一套变量（纸色底、卡片圆角、金线分隔、档位配色 `CN_TCOLOR`），
  样式通过动态注入 `<style>` 追加，不动母版 CSS。

截图：`build/v2-craft.png`（空态）、`build/v2-craft-full.png`（有卡）、`build/v2-craft-result.png`（合成结果弹窗）。

---

## 四、概率审计

32 种包 × 1 200 抽、货架 3 600 个包位、逐包核对"展示档位 / 标称权重 / 实测分布 / 国籍 / 过滤器"。
结论与全表见 `notes/regression.md` 第 7 节，这里只记两处**必须改**的硬伤：

1. **`gold:1` 抽不出 SSR**（实测 0% SSR、53.7% R）。根因：`REGIONAL_RESERVES` 是母版世界人口分的桶，
   换中国数据后档位漂移，`drawDramaticPack` 抽不到目标档位会一路降档。
   修法：`drawFromPack` 外包一层——先按标称权重重掷档位，结果不是这一档就 `cnPickTier()` 同档重取，
   重取仍走该包的过滤器，所以主题包不会串味。
2. **`famous:1` 吐 SR**（实测 84.7% SR / 14.7% SSR）。根因：`HISTORICAL_TIERS` 在补丁注入**之前**就按旧
   `famousMerit` 建完了，补丁里改写的 `CN_MERIT` 没参与分档。
   修法：补丁里清空 `HISTORICAL_TIERS` 与 `HISTORICAL_TIER_MASS`（`const` 数组只能 `length=0` + `push`），
   按 `CN_MERIT` 重建；名人包档位行改为 `[2,3]`（名录里没有 R 档）。

审计脚本（都在 `build/app_dbg.html` 上跑）：

```bash
CN_DEBUG=1 python build.py
N=1200 node tools/audit_packs.js     # 32 种包逐包抽样 → build/audit-table.md
N=600  node tools/audit_shelf.js     # 货架四档占比与白名单 → build/audit-shelf.json
N=800  node tools/probe_tier.js      # 档位漂移诊断：掷出的档位 vs 实际给出的档位
node tools/open_pack.js              # 真机开包（默认 cn:5，五张包走 drawPackRest）
node tools/craft_test.js             # 齐心：塞卡 → 点合成 → 校验存档/弹窗/奖杯
```
