# Data Model: 月度对账简报生成器

## 实体

### 订单（输入行）

| 字段 | 含义 | 校验规则 |
|------|------|----------|
| `order_id` | 订单唯一标识 | 重复时取 `order_time` 最新行；时间相同取文件中靠后行（口径文档第 4 条） |
| `shop_id` | 店铺标识 | 非空；决定该行归属哪家店铺 |
| `order_time` | 下单时间 | 必须按 `%Y-%m-%d %H:%M:%S` 解析；落在 `[2026-11-01 00:00:00, 2026-11-30 23:59:59]` 闭区间内（口径文档第 2 条） |
| `status` | 订单状态 | 仅 `paid`/`shipped`/`completed`/`refunded`；其余按脏行跳过 |
| `qty` | 数量 | 必须为正整数；`<= 0` 按脏行跳过 |
| `unit_price` | 单价 | 必须可解析为 `Decimal` 且为正；为空、非法或非正按脏行跳过 |
| `amount` | 行金额（派生） | `unit_price * qty`，保留 `Decimal` 原始精度，不在行级量化 |

### 店铺汇总

| 字段 | 含义 | 规则 |
|------|------|------|
| `shop_id` | 店铺标识 | 时间范围内所有合法订单涉及的店铺，与状态筛选无关（口径文档第 8 条） |
| `order_count` | 单量 | 不含 `refunded` 订单（口径文档第 5 条） |
| `gmv` | 店铺 GMV | 只累加 `paid`/`shipped`/`completed` 的 `amount`；中间不量化 |
| `avg_order_value` | 客单价 | 未舍入 GMV / 单量；单量为 0 时输出 `0.00`（口径文档第 7 条） |
| `refund_count` | 退款单量 | 只统计 `refunded` 订单 |

### 月度统计结果

| 字段 | 含义 | 规则 |
|------|------|------|
| `total_gmv` | 总 GMV | 各店未舍入 GMV 之和，写出时量化到分 |
| `total_orders` | 总单量 | 各店单量之和 |
| `total_refunds` | 退款单量 | 各店退款单量之和 |
| `skipped_rows` | 跳过行数 | 统计跳过的非法行数量（spec-numbers.md 第 3 条） |
| `skip_reasons` | 原因分类计数 | 按跳过原因分类计数（spec-numbers.md 第 3 条） |
| `top_shop` | 头部店铺 | 按未舍入 GMV 降序、GMV 相同按 `shop_id` 字符串升序取第一（口径文档第 9 条） |
| `shops` | 各店明细 | 按上述同一排序规则排列 |

### 简报

| 字段 | 含义 | 规则 |
|------|------|------|
| `source_name` | 数据源文件名 | 取自脚本第一个位置参数，写入简报头部（宪法原则 IX） |
| `caliber_version` | 口径版本 | 取 `spec-numbers.md` 标题版本 `v1.1`（宪法原则 IX） |
| `body` | Markdown 正文 | 含整体指标、头部店铺及客单价、各店明细；金额两位小数、四舍五入到分（FR-011） |

## 关系

- 一条订单属于一家店铺；一家店铺可有多条订单。
- 月度统计结果由多条店铺汇总聚合而成。
- 简报由月度统计结果加上来源与口径标注渲染而成。

## 状态流转

订单状态只有输入值，不做状态机流转；`refunded` 是终态语义，只影响 `refund_count`。

## 不变量

- 每笔合法订单至多贡献一次单量与一次 GMV（去重后）。
- `refunded` 订单对 GMV 与单量的贡献恒为 0。
- 所有金额写出时均为两位小数。
- 简报中不存在手工填写的数字。

## 校验规则出处

依据列按下列口径标注：`spec-numbers.md 第 N 条` 表示口径文档明文；`防御性加固，无口径依据` 表示口径文档未明文规定；输出标注类字段依据宪法原则，单独注明，不计入口径依据。

| 字段 | 校验规则 | 依据 |
|------|----------|------|
| `订单.order_id` | 重复时取 `order_time` 最新行；时间相同取靠后行 | spec-numbers.md 第 4 条 |
| `订单.shop_id` | 非空 | 防御性加固，无口径依据 |
| `订单.order_time` | 按 `%Y-%m-%d %H:%M:%S` 解析；落在 `[2026-11-01 00:00:00, 2026-11-30 23:59:59]` 闭区间 | 闭区间：spec-numbers.md 第 2 条；非法日期跳过：spec-numbers.md 第 3 条；具体格式：防御性加固，无口径依据 |
| `订单.status` | 仅 `paid`/`shipped`/`completed`/`refunded`，其余按脏行跳过 | 未知状态跳过：spec-numbers.md 第 3 条；退款语义：spec-numbers.md 第 5 条；可计入 GMV 的三种状态：spec-numbers.md 第 6 条 |
| `订单.qty` | 必须为正整数；`<= 0` 按脏行跳过 | `qty > 0`：spec-numbers.md 第 3 条；「必须为整数」：防御性加固，无口径依据 |
| `订单.unit_price` | 必须可解析为 `Decimal` 且为正；为空、非法或非正按脏行跳过 | 「为空或为负跳过」：spec-numbers.md 第 3 条；「可解析为 `Decimal`」「必须为正（>0，含排除 0）」：防御性加固，无口径依据 |
| `订单.amount` | `unit_price * qty`，保留 `Decimal` 原始精度，不在行级量化 | spec-numbers.md 第 6 条 |
| `店铺汇总.shop_id` | 时间范围内所有合法订单涉及的店铺，与状态筛选无关 | spec-numbers.md 第 8 条 |
| `店铺汇总.order_count` | 不含 `refunded` 订单 | spec-numbers.md 第 5 条 |
| `店铺汇总.gmv` | 只累加 `paid`/`shipped`/`completed` 的 `amount`；中间不量化 | spec-numbers.md 第 6 条 |
| `店铺汇总.avg_order_value` | 未舍入 GMV / 单量；单量为 0 时输出 `0.00` | spec-numbers.md 第 7 条 |
| `店铺汇总.refund_count` | 只统计 `refunded` 订单 | spec-numbers.md 第 5 条 |
| `月度统计结果.total_gmv` | 各店未舍入 GMV 之和，写出时量化到分 | spec-numbers.md 第 6 条 |
| `月度统计结果.total_orders` | 各店单量之和 | spec-numbers.md 第 5 条（单量不计退款） |
| `月度统计结果.total_refunds` | 各店退款单量之和 | spec-numbers.md 第 5 条 |
| `月度统计结果.skipped_rows` | 统计跳过的非法行数量 | spec-numbers.md 第 3 条 |
| `月度统计结果.skip_reasons` | 按跳过原因分类计数 | spec-numbers.md 第 3 条 |
| `月度统计结果.top_shop` | 未舍入 GMV 降序、GMV 相同按 `shop_id` 升序取第一 | spec-numbers.md 第 9 条 |
| `月度统计结果.shops` | 同一排序规则 | spec-numbers.md 第 9 条 |
| `简报.source_name` | 取自脚本第一个位置参数，写入简报头部 | 宪法原则 IX（非口径文档条款） |
| `简报.caliber_version` | 取 `spec-numbers.md` 标题版本 `v1.1` | 宪法原则 IX（非口径文档条款） |
| `简报.body` | 含整体指标、头部店铺及客单价、各店明细；金额两位小数、四舍五入到分 | FR-005、FR-011；金额规则见 spec-numbers.md 第 6 条 |
