# Implementation Plan: 月度对账简报生成器

**Branch**: `001-monthly-recon-brief` | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-monthly-recon-brief/spec.md`

## Summary

在现有单脚本 `src/recon_v1.py` 上扩展：以 `data/orders.csv` 为唯一输入，复用其行级清洗与按店汇总逻辑，落实两处实现修正（`order_id` 去重、非法价格防御性校验），并让排序键使用未舍入 GMV 以与口径第 9 条字面一致（当前两位小数单价 × 整数数量下 quantize 为恒等变换，不改变排序结果），并借鉴 `src/export.py` 的 Markdown 渲染与 CLI 做法，直接产出含总 GMV、总单量、退款单量、头部店铺及其客单价、各店明细的 Markdown 简报，并标注数据源与口径版本。不新建脚本、不引入依赖、不写 `data/`。本特性主要工作量在简报渲染、各店明细与来源标注（US1–US4）；Phase 2 的口径修正仅含一项真实实现改动（`order_id` 去重），不应表述为全特性的核心。

## Technical Context

**Language/Version**: Python 3.15（本地实测 3.15.2）

**Primary Dependencies**: 仅标准库（`csv`、`logging`、`sys`、`datetime`、`decimal`、`pathlib`、`unittest`）

**Storage**: 源文件 `data/orders.csv` 只读；产物写到 `out/`（默认 `out/brief.md`）

**Testing**: 标准库 `unittest`，无第三方测试框架

**Target Platform**: 本地单机命令行，非交互

**Project Type**: CLI 单脚本，无构建系统

**Performance Goals**: 不设量化指标——单月约 24 行、6 家店，无并发与实时性要求（见 spec.md 的 Assumptions）

**Constraints**: 仅标准库；单脚本入口；不写 `data/`；日志走 `recon` logger；失败语义遵循宪法原则 X

**Scale/Scope**: 单月订单约 24 行；一次生成一份简报；不做跨月合并

## Constitution Check

*GATE: Phase 0 前已通过；Phase 1 设计后复核仍通过。*

| 原则 | 对应手段 |
|------|----------|
| I 唯一权威数据源 | 统计只从 `data/orders.csv` 读取；`orders_edge.csv`、`orders_v2.csv` 仅作测试样本，不并入统计 |
| II 口径唯一出处 | 口径常量集中在脚本顶部单一常量区，渲染层与测试层不另立副本，口径变更只改这一处 |
| III 退款剔除 | 汇总时 `refunded` 只累加退款单量，不累加单量与 GMV |
| IV 时间窗闭区间 | 过滤使用 `[2026-11-01 00:00:00, 2026-11-30 23:59:59]` 闭区间，边界时刻计入 |
| V 金额用 Decimal | 金额解析与累加全程 `Decimal`，禁止 `float` |
| VI 舍入时机 | 累加与排序保留原始精度，仅在写出简报时量化到分 |
| VII 客单价基准 | 客单价 = 未舍入 GMV / 单量，单量为 0 时输出 `0.00`，最后才舍入 |
| VIII 数字可复算 | 简报每个数字由同一次脚本运行从源数据算出，禁止手工填数 |
| IX 输出标注 | 简报头部标注数据源文件名与口径版本 `v1.1` |
| X 失败语义 | 源文件缺失返回退出码 2；脏行记 warning 后跳过，不静默丢弃 |
| XI 日志规范 | `getLogger("recon")`，中文日志，`" - "` 分隔，无 `print` |
| XII 测试覆盖 | 标准库 `unittest` 覆盖正常汇总、退款剔除、脏行跳过、源缺失四情形 |
| XIII 标准库限定 | 仅 `csv`/`logging`/`sys`/`datetime`/`decimal`/`pathlib`/`unittest` |
| XIV 数据只读 | 源文件以 `utf-8-sig` 只读打开，输出只写 `out/` |
| XV 豁免披露 | 本计划未申请任何原则豁免；提交说明按规范填写 |

## Project Structure

### Documentation (this feature)

```text
specs/001-monthly-recon-brief/
├── plan.md              # 本文件
├── research.md          # Phase 0 产出
├── data-model.md        # Phase 1 产出
├── quickstart.md        # Phase 1 产出
├── contracts/
│   └── cli.md           # Phase 1 产出：CLI 契约
├── checklists/
│   └── requirements.md  # 规格质量清单（已存在）
└── spec.md              # 功能规格（已存在）
```

### Source Code (repository root)

```text
src/
├── recon_v1.py      # 改造：唯一入口，清洗 + 汇总 + 渲染简报
├── export.py        # 保留：渲染与 CLI 做法来源，本特性不调用
├── export_v2.py     # 保留：历史版本
└── export_toggle.py # 保留：历史版本
tests/
└── test_brief.py    # 新建：标准库 unittest 四情形
out/                 # 运行时产物目录（简报写这里）
```

**Structure Decision**: 不新建业务脚本，只在 `src/recon_v1.py` 上扩展；`export.py` 等三个脚本保留为历史参考；测试单独放 `tests/`，不属于业务脚本，因此不违反“单脚本”约束。

## Key Decisions

1. **脚本落点与关系**：改造 `src/recon_v1.py`，不新建业务脚本。它与现有脚本的关系是“以自身为主体改造 + 借鉴 `src/export.py` 的渲染与 CLI 做法”。理由：`recon_v1.py` 已承担清洗与按店汇总，是唯一掌握未舍入金额与退款语义的入口；`export.py` 系列只读取已汇总的 CSV，拿不到源文件名，也不含头部店铺与各店明细，无法满足 FR-003、FR-004、FR-007、FR-008。新建 `src/brief.py` 会重复实现清洗逻辑，违反“避免重复造新脚本”。
2. **输出模式**：第二个位置参数按扩展名决定——`.md` 生成 Markdown 简报，`.csv` 保持原汇总表。理由：不破坏 `out/recon_v1.csv` 样例与既有调用方式，也不需要新增第三个参数。
3. **order_id 去重是唯一真实实现缺口**：实测 `src/recon_v1.py` 对干净数据输出与 `out/recon_v1.csv` 完全一致；`data/orders_v2.csv` 中重复的 `SO202612008` 两行均在 2026-11 窗外，会被时间过滤先跳过，当前三份样本均无法暴露该缺口，必须以构造样本验证。口径第 4 条要求同一 `order_id` 取 `order_time` 最新行，当前代码未实现。
4. **单价非正是防御性加固**：现有三份样本均无负单价，`data/orders_edge.csv` 的负数量与空单价已被现有代码拦截；补 `unit_price` 非正校验不解决任何现有样本暴露的问题，需构造 `unit_price=-9.90` 样本验证。
5. **排序键与口径第 9 条仅字面一致**：排序键改用未舍入 GMV 仅为字面要求——`unit_price` 为两位小数、`qty` 为整数，累加结果天然至多两位小数，`quantize` 不改变数值，实测三份样本排序完全一致。以上三项不可等同为“不满足宪法原则 II”。
6. **测试放置**：`tests/test_brief.py`，标准库 `unittest`；脏行样本从 `data/orders_edge.csv` 复制到临时目录后使用，不修改 `data/`。理由：口径文档 §0 明确该文件仅用于检验容错逻辑。

## Verification Plan

### 测试方案（宪法原则 XII）

用 `unittest` 写四个独立用例，每个用例自带最小输入，互不依赖：

1. **正常汇总**：以 `data/orders.csv` 为输入，断言简报中总 GMV、总单量、退款单量与 `out/recon_v1.csv` 样例逐项一致，头部店铺为样例中 GMV 最高者，各店明细行数与店铺数一致。
2. **退款剔除**：构造含一条 `refunded` 与一条 `paid` 的最小输入，断言退款订单只进退款单量，不进 GMV 与总单量。
3. **脏行跳过**：以复制出的脏样本为输入，断言非法状态、非法时间、非正数量、非法单价各行均被跳过，日志出现 warning，且这些行不贡献任何数字。
4. **源缺失**：传入不存在的源路径，断言返回码为 2 且不产出简报文件。

### 验证命令（按阶段）

| 阶段 | 命令 | 通过标准 |
|------|------|----------|
| 环境确认 | `python3 --version` | 输出 `Python 3.15.2` |
| 依赖扫描 | `grep -nE '^\s*(import\|from) ' src/recon_v1.py tests/test_brief.py` | 仅出现标准库模块 |
| 口径基线 | `python3 src/recon_v1.py data/orders.csv out/_check.csv && diff out/recon_v1.csv out/_check.csv` | diff 无输出 |
| 简报生成 | `python3 src/recon_v1.py data/orders.csv out/brief.md && cat out/brief.md` | 含三项汇总、头部店铺及客单价、各店明细、数据源与口径版本 |
| 单元测试 | `python3 -m unittest discover -s tests -p 'test_*.py' -v` | 4 个用例全部 OK |
| 缺失退出码 | `python3 src/recon_v1.py data/NOT_EXIST.csv out/x.md; echo $?` | 输出 `2` |
| 日志合规 | `grep -nE '\bprint\s*\(' src/recon_v1.py tests/test_brief.py` | 无输出 |
| 数据只读 | `git diff -- data/` | 无输出 |

## Complexity Tracking

本计划未申请任何宪法原则豁免，无需复杂度说明。
