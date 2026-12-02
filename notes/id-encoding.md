# 母版 id 编码约定（关键，改动数据表前必读）

母版对人物 id 做了一层可逆混淆：

```js
const __u=i=>{const h=Math.floor(i/4294967296),l=i%4294967296;
  return (h^21)*4294967296+((l^0x5a3c96e1)>>>0);};
```

`__u` 是**自逆**的（`__u(__u(x)) === x`）。数据字面量里存的是"公开 id"，
运行时部分表会被转成"内部 id"，`famousMerit()`、`drawId()`、`historicalById`
用的是内部 id。

| 数据表 | 字面量之后发生什么 | 字面量应该写 |
| --- | --- | --- |
| `HISTORICAL_ROWS_ALL` | `for(const r of HISTORICAL_ROWS_ALL)r[0]=__u(r[0]);` | **公开 id** |
| `HISTORICAL_FAME_ORDER_ALL` | 数组字面量后直接 `.map(__u)` | **公开 id** |
| `RETIRED_HISTORICAL_IDS` | 无任何转换，直接 `new Set(...)` | **内部 id** |
| `HISTORICAL_OCCUPATION_CODES_ALL` | 无 id，靠下标与 ROWS_ALL 一一对应 | 与行数组同序同长 |

验证方法（在页面里）：

```js
__u(74598159868) // 17252811549 === HISTORICAL_ROWS_ALL[0][0]
__u(136232504431) // 46744181390 === HISTORICAL_FAME_ORDER_ALL[0]
```

## 踩过的坑

1. **凭"id 对不上"误判为 bug**。`historicalById.get(3991713652)` 返回 undefined，
   但 `HISTORICAL_ROWS` 里确实有 3991713652 这个人——只是它的 `row[0]` 已经是
   `__u(3991713652)=93278183829`。查 id 一律用 `__u` 换算后再查。
2. **`famousMerit` 的表键写错**。函数收到的是内部 id，所以 `CN_MERIT` 也必须按
   内部 id 建键，否则整张表失效，所有人退回 merit=3（全是 SSR）。
   表失效不会报错，只会让稀有度分布整体上移——只能靠分布回归测试发现。
3. **退役表写错方向**。`RETIRED_HISTORICAL_IDS` 不做转换，写公开 id 等于全部
   失效，外国人物会照常被抽到。判断是否生效看 `retiredHistoricalIds` 与
   `historicalById` 的交集数：

   ```js
   let n=0; for(const id of retiredHistoricalIds) if(historicalById.has(id)) n++; n
   ```

   本作应为 1809（= 母版库里全部非中国人物）。
4. **`CHIANG_ID` / `BUFFETT_ID` 是原始 id**。这两行是 `HISTORICAL_ROWS.push(...)`
   直接压进去的，不经过 `__u`，所以 `historicalById` 里键是原值。

## 退役 vs 删除

没有删行，而是全部走退役。原因：`HISTORICAL_PROFILES`、`HISTORICAL_EDITORIAL_TALENTS`、
`WU_ZETIAN_ROLES`、`LONGEVITY_IDS` 等表都以 id 硬编码引用，删行会让这些引用变成
悬挂键；而 `HISTORICAL_OCCUPATION_CODES_ALL` 又靠下标对齐，删行必须同步删码。
退役只影响 `drawId()` 与存档校验，是最小切口。
