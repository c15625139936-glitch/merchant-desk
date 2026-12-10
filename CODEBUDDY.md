# CODEBUDDY.md

This file provides guidance to CodeBuddy Code when working with code in this repository.

## 项目概述

按店铺汇总订单的 CSV 对账工具,核心是一个独立 Python 脚本。仓库目前只有一份脚本、三份输入样例数据和一份输出样例;`tests/`、`evidence/`、`recon/`、`skills/` 目录为空,没有构建系统、依赖清单(`requirements.txt`/`pyproject.toml`)或测试框架。

## 常用命令

运行对账脚本(需 Python 3.10+,使用了 `X | Y` 类型语法与 `from __future__ import annotations`):

```bash
python src/recon_v1.py <输入.csv> <输出.csv>
# 示例
python src/recon_v1.py data/orders.csv out/recon_v1.csv
```

脚本的 `main()` 只接受两个位置参数:源 CSV 与目标 CSV;参数不足或源文件不存在时退出码为 2。没有可运行的测试命令;如需验证行为,直接对样例数据运行脚本并比对 `out/recon_v1.csv`。

## 架构与数据处理流程

`src/recon_v1.py` 是唯一实现文件,流程分为三段:

1. `load_rows(path, start, end)` — 用 `utf-8-sig` 读取 CSV,按行校验状态、时间格式、日期窗口、数量与单价,非法行记 WARNING 并跳过,返回标准化后的行字典(含 `amount = unit_price * qty`)。
2. `summarize(rows)` — 按 `shop_id` 聚合,产出每家店的 `order_count`、`gmv`、`avg_order_value`、`refund_count`。
3. `main(argv)` — CLI 入口,设置日志、调用上述两段、写回带 `HEADER` 的 CSV(自动创建输出目录)。

关键业务规则(改动前留意):

- 合法状态仅 `paid`、`shipped`、`completed`、`refunded`,其余状态的行被丢弃。
- `refunded` 行计入 `refund_count`,但不计入 `order_count` 与 `gmv`。
- 金额用 `Decimal` 计算,统一 `quantize(Decimal("0.01"), ROUND_HALF_UP)`。
- 统计日期窗口在 `main()` 中硬编码为 `2026-11-01 00:00:00` ~ `2026-11-30 23:59:59`;对其他周期对账需修改此处。
- 输出按 GMV 降序、`shop_id` 升序排序。

## 数据文件

- `data/orders.csv` — 2026 年 11 月干净样例,共 24 条订单,对应当前输出 `out/recon_v1.csv`。
- `data/orders_v2.csv` — 2026 年 12 月数据,含重复 `order_id`(`SO202612008`)和格式非法的时间(`2026/13/05 ...`),用于检验清洗逻辑。
- `data/orders_edge.csv` — 专门构造的异常行(非法时间/状态/负数数量/空单价/空状态),用于检验跳过逻辑。
- `out/recon_v1.csv` — 脚本对 `data/orders.csv` 的期望输出样例。
