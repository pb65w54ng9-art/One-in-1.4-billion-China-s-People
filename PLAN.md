# v3 执行计划：一键连开 + SSR+ 小传

> 起点：`E:\AI产出\十四亿分之一-v2`（v2 已交付）
> 产物：`E:\AI产出\十四亿分之一-v3`（独立目录，v2 原样保留）
> 原则：仍然只往母版末尾注入补丁，引擎、稀有度阈值、卡面版式一行不改；**不新增存档字段**，v2 存档可直接续玩。

---

## 0. 你已确认的四个口径

| 项 | 结论 |
| --- | --- |
| 连开门槛 | **不足 10 个按实际数量开**（≥2 即可，按钮显示「连开 ×N」） |
| 简介位置 | **牌面内嵌折叠条**（默认 2 行，点一下就地展开） |
| 文案覆盖 | **481 位 SSR+ 全部手写一句话**（UR 46 + SSR 435） |
| 结果呈现 | **一屏汇总墙 + 可点开单卡**（点开即带小传的详情页） |

---

## 1. 调研结论（计划的事实依据）

### 1.1 开包链路

```
pouch.click → autoTear() → finishPack() → renderPerson(person,'home',true)
                ↑ 预抽       ↑ 结算          ↑ 逐张翻（revealQueue）
createPending()  ── 提前抽好当前这一包 ──→ save.pending{cards,queue,pack,rest}
```

- 包库存：`save.packs[key]`（值 = 该包种个数），`BASE_START = 10`，市场每次领取 +1，齐心可 +5，基础包每 5 分钟 +5。
- `finishPack()` 做的事（连开必须原样复刻）：`collectCard` × N、`save.draws++`、`pityAfterPack(people)`、`addCharge(tiers)`、`trophyOnPack(packKey, people)`、`save.packs[packKey]--`。
- 单包张数：`packCards(key)` → 普通 3/5、蓝 3、超大稀有 10、其余 1。

### 1.2 卡面

`renderPerson(p, source, animate)` 用模板字符串拼 `card.innerHTML`，插入位置明确：
`.origin`（籍贯/生卒/性别/身份）→ `.life` → 寿命条 → `.wish` → 雷达 → 天赋。
小传插在 `.origin` 之后、`.life` 之前，是信息动线上最自然的位置。

### 1.3 人物对象

`person` 字段：`id,name,birth,month,maxAge,life,place,female,historical,nation,era,age,role,wish,attributes,tags,score,tier,art`。
- `person.historical?.qid` 可取到 QID（源码里就在用 `historical.qid`）。
- **重名确实存在**（如「王皓」两位），所以小传必须按 **qid** 索引，不能按姓名。

### 1.4 简介数据来源（关键约束）

- `zh.wikipedia.org` 在当前网络下**被代理拦截**（urllib / WebFetch 都 502），无法批量抓维基摘要。
- `www.wikidata.org` **可用**，`wbgetentities` 能取中文 `descriptions`（如「中华人民共和国国务院总理」「春秋时期齐国政治家」），批量 50 个/请求。
- 项目内已有 `data/positions.json`（1 279 人的历任职务，来自 P39）、`data/people.json`（含 `occ_labels`、`merit`、`sitelinks`）。

**结论**：小传 = 我手写的一句话（481 条）+ 维基数据中文描述/职衔做交叉校验与兜底，全程离线内联进 HTML，运行时不联网。

### 1.5 现成资产

`build.py` 的三段补丁（`PACK_JS` / `ART_JS` / `CRAFT_JS`）、`tools/` 下的审计与截图脚本、v2 的 `notes/` 与打包 spec，全部直接复用。

---

## 2. 改动一：一键连开

### 2.1 规则

- **连开 = 同一种包连开 `n = min(10, 库存)` 个**，`n ≥ 2` 才可点。
- 产出 = `n × packCards(kind)` 张（基础包 3 张 → 最多 30 张；超大稀有包 10 张 → 最多 100 张）。
- 结算口径与单包**完全一致**：每张都走 `collectCard`（去重、愿望、剧情队列），每包都推进一次保底与等级充能。
- 概率不变：连开只是把 `drawFromPack` 调 n 次，不引入新权重。

### 2.2 入口

- 主页卡包正下方（`×N` 计数旁边）加 `#batchButton`：`连开 ×N`，`N = min(10, 库存)`。
- 库存 < 2 → 按钮不渲染（不是灰显，避免占位）。
- 包种是 `past`（前世回忆）或 `namesake`（同名之缘）→ 不渲染（这两个包依赖玩家输入姓名，天然不能连开）。
- 托盘里的其它包种不加入口（保持底栏与托盘干净）；切到某个包种后，按钮自动跟着 `save.currentPack` 变。

### 2.3 结算函数 `cnBatchOpen(n)`

```
1. if (pending || save.pending) parkPending()      // 半个包先寄存，避免状态互相覆盖
2. const packKey = save.currentPack, kind = packKind(packKey)
3. for i in 1..n:
     const first = drawFromPack(packKey)            // 第一张
     其余 packCards-1 张走 drawFromPack（沿用 drawPackRest 的等价逻辑，但不写 pending）
     collectCard(每张) + advancePackPity(每张)
4. save.draws += n
5. pityAfterPack(全部卡)  // 一次，按最高档位
6. addCharge(全部档位, {fast:true})
7. trophyOnPack(packKey, 全部卡)
8. save.packs[packKey] -= n；若归零 → currentPack = ownedPacks()[0] ?? 'base:1'
9. storeSave()；切到 #batchView
```

- **快速结算**：母版的 `addCharge` 是逐格排队动画，50 张卡会把等级条堵死十几秒。这里传入 `fast` 分支——数值直接落位、格子直接染色，只留一次 `sfx('levelUp')`。
- **异常安全**：整个结算包在 `try/finally` 里，`save.packs` 的扣减放在抽卡成功之后；中途抛错则把已抽到的卡照常入库、不扣没抽的包。

### 2.4 结果墙 `#batchView`

新增一个 section（与 `#craftView` 同级，纸色主题、圆角卡片、金线分隔，复用现有 CSS 变量）：

```
┌───────────────────────────────┐
│ 连开 · 基础包 ×10              │
│ 共 30 张 · 新收 12 张 · 最高 UR │
├───────────────────────────────┤
│ [卡][卡][卡][卡][卡]           │  ← 按档位降序，同档按分数降序
│ [卡][卡][卡][卡][卡]           │     稀有卡置顶，一眼看到最好的
│ ...                           │
├───────────────────────────────┤
│        [ 收下，回主页 ]        │
└───────────────────────────────┘
```

- 每格：`binder-card` 同款框（档位描边）+ 小头像 canvas（96×50）+ 姓名 + 档位徽记。
- **懒渲染**：`IntersectionObserver` 只给进入视口的格子画 canvas，100 张也不卡。
- 点任意一格 → `renderPerson(p,'batch')`，复用现有详情页（含新加的小传），返回键回结果墙。
- 顶部汇总：`连开 n 包 / 共 M 张 / 新收 K 张 / 最高档位`（新收 = 这批里 `save.keys` 之前没有的）。
- 过场：0.45 秒「一叠卡弹开」的 CSS 动画（`stage` 复用 `pack3d` 的阴影与光效），可点击跳过。

### 2.5 边界

| 情况 | 处理 |
| --- | --- |
| 库存 0 / 1 | 不渲染按钮 |
| 连开时 `save.pending` 里有半个包 | 先 `parkPending()` 存进 `save.parked`，回主页可继续 |
| 连开抽到重复卡 | `collectCard` 天然去重，`keys` 不重复；结果墙仍显示（标注「已有」） |
| 连开触发升级/奖杯 | 快速结算 + 一次性横幅，不逐条排队 |
| 连开中切页/刷新 | 结算在同步代码里完成并 `storeSave()`，不含异步等待 |

---

## 3. 改动二：SSR+ 小传

### 3.1 数据文件 `data/bios.json`

```json
{
  "Q16628": {"line": "春秋时期政治家，辅佐齐桓公改革内政、尊王攘夷，使齐国成为春秋首霸。", "src": "hand"},
  "...":   {"line": "……", "src": "hand|auto"}
}
```

- 键是 **QID**（不是姓名，重名必须区分）。
- `line`：20–45 字一句话，写"他是谁、做了什么、为什么值得记住"，不写生卒年（牌面已有）、不用"他/她"开头。
- 覆盖：**481 条全部手写**（UR 46 先写，SSR 435 分 7 批），`src` 全为 `hand`；仅当某人实在无公认事迹时才落 `auto`（用维基描述拼装），并在 review 表里标出来。

**撰写流程**

1. `tools/bios_export.py`：从 `people.json` + `positions.json` + 维基数据描述，导出 `data/bios_todo.csv`（qid/姓名/朝代/籍贯/身份/职衔/描述/是否 UR），按名气位次排序。
2. 分批撰写，每批 60–70 条，直接写进 `data/bios.json`（不覆盖已有条目）。
3. `tools/bios_check.py` 自动校验：
   - 覆盖率必须是 481/481；
   - 长度 15–60 字；
   - **朝代词冲突**：文案里出现「唐」而 `era` 是清代 → 报错；
   - **籍贯冲突**：出现「湖南」而 `place` 是湖北省 → 报错；
   - 同一句被复用给两个人 → 报错；
   - 出现生卒年数字 → 提示（牌面已有，避免写错年份）。
4. 产出 `notes/bios-review.csv`（qid/姓名/朝代/籍贯/身份/文案），供你逐条复核；我再抽 30 条人工核对。

### 3.2 构建注入

- `build.py` 读 `data/bios.json`，序列化成 `const CN_BIOS={...}`，与 `PACK_JS` 一起注入（约 481 × 90 字 ≈ 45 KB，压缩后可忽略）。
- 运行时取用：`cnBioOf(p) = CN_BIOS[p.historical?.qid] || null`。
- 兜底：`p.tier>=3` 但不是历史人物（普通人也有极小概率升到 SSR）→ 用模板「`{era}{place}人，{role}`」生成一句，保证界面不缺内容。

### 3.3 牌面 UI

插在 `renderPerson()` 的 `.origin` 之后：

```html
<section class="cn-bio" data-bio>
  <div class="cn-bio-head"><b>小传</b><button class="cn-bio-toggle">展开</button></div>
  <p class="cn-bio-text">春秋时期政治家，辅佐齐桓公改革内政、尊王攘夷……</p>
</section>
```

- 默认 `-webkit-line-clamp: 2`，展开后显示全文（`aria-expanded` + 高度过渡 0.2s）。
- 只在 `tier>=3` 时出现；`source==='binder'` 的详情页也出现，图鉴网格不出。
- 样式复用卡面变量：纸色底、1px 内描边、`font-size: clamp(...)`；UR/SSR 用各自档位色做左侧 2px 竖条，与卡框呼应。
- 与 `fitCardText()` 的兼容：小传容器固定最大高度（折叠 2 行 / 展开 6 行），不参与整体缩放计算，避免把雷达图挤变形。

### 3.4 存档

无新增字段，纯展示。v2 存档可直接载入。

---

## 4. 验证清单

| 项 | 方法 | 通过标准 |
| --- | --- | --- |
| 连开结算 | `tools/batch_test.js`：造 10 / 5 / 1 个包三态，各点一次 | 三态分别开出 10/5 个包的量；`packs` 扣减正确；`keys` 去重；等级与奖杯只结算一次 |
| 连开概率不变 | 连开前后各 1 000 次单包抽样（`audit_packs.js`） | 档位分布差值 ≤ 3σ |
| 结果墙 | 截图 + 点开第 1 张、最后 1 张、UR 卡 | 排序正确（UR 在最前）、详情页可返回、100 张不卡顿（首屏 < 1.5s） |
| 小传覆盖 | `bios_check.py` | 481/481，冲突 0 |
| 小传渲染 | 抽 UR/SSR/普通卡各 5 张截图 | 折叠 2 行、展开 4–6 行、不遮挡雷达与天赋 |
| 存档兼容 | 用 v2 存档（含 300+ 卡、`merged`）直接载入 | 无报错、图鉴/奖杯/齐心数据完整 |
| 回归 | `audit_packs.js` / `audit_shelf.js` / `craft_test.js` / `smoke_v2.js` / `open_pack.js` | 全部通过，`pageerror` 为 0 |

---

## 5. 交付物

```
E:\AI产出\十四亿分之一-v3\
├── 十四亿分之一-v3.exe      # 单文件，APP_NAME=OneIn1.4B-v3，存档与 v1/v2 互不影响
├── index.html               # 约 8.0 MB（+45 KB 小传）
├── data/bios.json           # 481 条小传（qid 索引）
├── notes/v3-changes.md      # 两项改动的实现说明
├── notes/bios-review.csv    # 小传逐条复核表
├── notes/regression.md      # 追加 v3 段（连开前后概率、连开结算用例）
├── build/*.png              # 连开结果墙、SSR 折叠/展开、UR 详情
└── README.md                # 增补「连开」「小传」两节
```

---

## 6. 风险与对策

| 风险 | 影响 | 对策 |
| --- | --- | --- |
| 100 张卡的 canvas 渲染 | 低端机卡顿 | `IntersectionObserver` 懒渲染 + 小尺寸画布（96×50） |
| 50 张卡的等级充能 | 等级条排队十几秒 | `addCharge(..., {fast:true})` 直接落位 |
| 481 条文案事实错误 | 可信度 | 只写公认事迹；朝代词/籍贯自动校验；CSV 复核 + 30 条抽检 |
| 小传撑爆卡面 | 版面错乱 | 固定折叠高度、不参与 `fitCardText` 缩放；移动端窄屏单独截图验收 |
| 连开绕过撕包仪式感 | 手感 | 0.45s 叠卡弹开过场 + 结果墙稀有卡置顶的"开箱快感" |
| pending/parked 状态冲突 | 卡包丢失 | 连开前先 `parkPending()`，并写进回归用例 |

---

## 7. 分步执行顺序（每步可单独验收）

| 步骤 | 内容 | 验收 |
| --- | --- | --- |
| S0 | 复制 v2 → v3，基线构建 + 冒烟 | v3 能开、截图与 v2 一致 |
| S1 | 导出 481 人清单 + 维基描述 + 职衔 → `bios_todo.csv` | 人数、档位、字段齐全 |
| S2 | 分批撰写 481 条 → `bios.json` | 覆盖率 100% |
| S3 | `bios_check.py` + review CSV + 抽检修正 | 冲突 0 |
| S4 | 注入 `CN_BIOS` + `renderPerson` 折叠条 + CSS | SSR/UR 各 5 张截图通过 |
| S5 | `cnBatchOpen()` 结算 + 入口按钮 + 三态边界 | 10/5/1 三态数据正确 |
| S6 | `#batchView` 结果墙 + 点开详情 + 过场 | 排序、懒渲染、返回链路通过 |
| S7 | 全量回归（概率/存档/齐心/开包） | 全部通过，0 报错 |
| S8 | 打包 exe + README + `notes/v3-changes.md` + 验收截图 | 交付清单齐全 |

> 若 S2 的文案工作量需要分批推进，我会先把 S4–S7 的代码路径用 `auto` 兜底文案跑通，再逐批替换成手写文案——**代码与文案解耦**，任何一批没写完都不影响功能验证。

---

## 8. 需要你知道的两个取舍

1. **连开不做"跨包种十连"**：入口跟随 `save.currentPack`，一次只开一种包。这样"相同卡包"的语义最干净，也不会出现"结果墙里混了三种包"。
2. **小传不写生卒与年份**：牌面已有生卒，重复容易写错；文案只保留"身份 + 成就 + 一句定性"，控制在 45 字内，折叠态刚好两行。
