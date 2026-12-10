# Research: 月度对账简报生成器

## R1: 脚本落点与复用策略

- **Decision**: 改造 `src/recon_v1.py` 为唯一入口；借鉴 `src/export.py` 的渲染与 CLI 做法；不新建业务脚本。
- **Rationale**: `recon_v1.py` 已掌握行级清洗与按店汇总，且保留未舍入金额，是唯一能满足 FR-006（数字可复算）的入口。`export.py`、`export_v2.py`、`export_toggle.py` 都读取已汇总的 CSV，拿不到源文件名，也不含头部店铺与各店明细，无法满足 FR-003、FR-004、FR-007。
- **Alternatives considered**: 新建 `src/brief.py`（重复实现清洗逻辑，违反“避免重复造新脚本”）；改造 `export.py` 读取汇总 CSV（来源标注与头部店铺无法从汇总表可靠得出）；同时改造两个脚本（超出“单脚本”约束）。

## R2: 口径缺口修复范围

- **Decision**: 实施两类改动 + 一项字面一致性调整：`order_id` 去重（取 `order_time` 最新行，相同则取靠后行）、单价非正防御性校验（需构造样本）、排序键改用未舍入 GMV（字面一致，当前数据下结果不变）。
- **Rationale**: 实测当前脚本对 `data/orders.csv` 的输出与 `out/recon_v1.csv` 逐字节一致，说明基线正确；但现有三份样本均无法触发这些缺口：`orders_v2.csv` 的重复 `SO202612008` 在 2026-11 窗口外，会被时间过滤先跳过；`orders_edge.csv` 的重复 `SO202611905` 有一行空状态被脏行跳过；三份样本 `unit_price` 最大小数位均为 2、无负单价（edge 的负数量与空单价已被现有代码拦截）。排序键虽来自已量化字符串，但 `unit_price` 两位小数 × 整数 `qty` 的累加结果至多两位小数，`quantize` 为恒等变换；实测 `orders.csv` 六店未舍入与已舍入排序完全一致。
- **Alternatives considered**: 保留不去重（违反口径第 4 条，需补构造样本验证）；不补单价非正校验（仅剩防御性风险，现有样本无负单价）；排序用已舍入值（字面与口径第 9 条不符，但本数据格式下结果相同，可不改）。

## R3: 测试方式

- **Decision**: 用标准库 `unittest`，在 `tests/test_brief.py` 写四个独立用例；脏行样本复制到临时目录后使用。
- **Rationale**: 用户明确禁止第三方依赖（含测试框架）；`spec-numbers.md` §0 规定 `orders_edge.csv` 的用途仅限检验容错逻辑，因此可复制使用但不得并入统计，也不得修改原文件。
- **Alternatives considered**: 引入 pytest（违反原则 XIII）；直接在 `data/` 下造样本（违反原则 XIV）；只做人工比对（不满足原则 XII）。

## R4: 输出模式

- **Decision**: 第二个位置参数按扩展名决定输出：`.md` 生成 Markdown 简报，`.csv` 保持原汇总表。
- **Rationale**: 不破坏 `out/recon_v1.csv` 样例与既有调用方式，也不需要新增第三个参数或配置文件。
- **Alternatives considered**: 直接把 `recon_v1.py` 的输出改为 Markdown（破坏既有产物）；新增模式参数（增加调用复杂度且无实际收益）。

## R5: 简报内容来源

- **Decision**: 简报直接由原始订单 CSV 计算得出，不经过中间汇总 CSV。
- **Rationale**: FR-007 要求标注数据源文件名，FR-008 要求每个数字可由脚本重跑得出；中间汇总 CSV 会丢失源文件名，且引入第二次解析与第二次舍入风险。
- **Alternatives considered**: 沿用 `export.py` 的“读汇总 CSV”链路（无法可靠满足 FR-007，且多一次舍入）。
