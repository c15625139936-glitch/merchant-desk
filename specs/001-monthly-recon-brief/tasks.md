# Tasks: 月度对账简报生成器

**Input**: Design documents from `/specs/001-monthly-recon-brief/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: 本次显式要求测试任务，且宪法原则 XII 要求四种情形；按用户补充另加第 5 例（重复 order_id 去重）。

**Organization**: 任务按用户故事分组；每项标注 FR 编号；按依赖顺序排列，`[P]` 表示可并行。

## Format: `[ID] [P?] [Story?] [FR?] Description`

- **[P]**: 可并行（不同文件、无未完成依赖）
- **[Story]**: US1–US4，仅用户故事阶段使用
- **[FR]**: 对应的功能需求编号，可多个
- 所有验证阶段的简报输出路径统一为 `out/brief-ch05.md`；`out/brief.md` 是第四章历史产物，不得覆盖

## Path Conventions

- 单项目：业务脚本 `src/recon_v1.py`，测试 `tests/test_brief.py`，产物 `out/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: 锁定口径来源，建立测试骨架

- [x] T001 [P] [FR-008] 核对 `spec-numbers.md` v1.1 与 `plan.md` 决策，确认口径常量唯一来源；只读，无文件改动
- [x] T002 [P] [FR-013] 创建 `tests/test_brief.py` 骨架，写入四个用例占位：正常汇总、退款剔除、脏行跳过、源缺失

**Checkpoint**: 口径来源唯一，测试骨架就位。T001 与 T002 文件不同，可并行。

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 口径修复与基础设施，全部完成后用户故事才能开始。本阶段任务均改 `src/recon_v1.py`，彼此依赖，不可并行。

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T003 [FR-001] [FR-010] 在 `src/recon_v1.py` 顶部集中口径常量区：数据源 `data/orders.csv`、闭区间 `[2026-11-01 00:00:00, 2026-11-30 23:59:59]`、`VALID_STATUS`、`MONEY`；引用 `data-model.md` 的 `订单.shop_id`、`订单.order_time`、`订单.status`
- [x] T004 [FR-008] [FR-012] 在 `src/recon_v1.py` 修正行级清洗：非法状态、非法时间、`qty <= 0`、`unit_price` 为空/非正均记 warning 后跳过；引用 `data-model.md` 的 `订单.qty`、`订单.unit_price`、`订单.order_time`、`订单.status`
- [x] T005 [FR-008] 在 `src/recon_v1.py` 实现 `order_id` 去重：同一标识取 `order_time` 最新行，时间相同取靠后行；引用 `data-model.md` 的 `订单.order_id`
- [x] T006 [FR-012] 在 `src/recon_v1.py` 保持并验证源文件缺失返回退出码 2、不产出简报文件
- [x] T007 [FR-006] [FR-011] 在 `src/recon_v1.py` 确保金额全程 `Decimal`、累加保留未舍入精度、仅写出时量化到分；排序键按未舍入 GMV 取值（口径第 9 条字面要求，当前数据下结果与舍入后相同）；引用 `data-model.md` 的 `订单.amount`、`店铺汇总.gmv`、`店铺汇总.avg_order_value`
- [x] T008 [FR-013] 在 `src/recon_v1.py` 按第二参数扩展名分流：`.md` 生成简报（验证输出 `out/brief-ch05.md`），`.csv` 保持原汇总表

**Checkpoint**: 运行 `python3 src/recon_v1.py data/orders.csv out/_check.csv && diff out/recon_v1.csv out/_check.csv`，diff 无输出。

---

## Phase 3: User Story 1 - 核对月度整体业绩 (Priority: P1) 🎯 MVP

**Goal**: 简报顶部给出总 GMV、总单量、退款单量三项数字。

**Independent Test**: 仅比对这三项与 `out/recon_v1.csv` 样例，一致即通过。

### Tests for User Story 1

- [x] T009 [US1] [FR-013] 在 `tests/test_brief.py` 写"正常汇总"用例，断言三项指标与 `out/recon_v1.csv` 逐项一致

### Implementation for User Story 1

- [x] T010 [US1] [FR-002] [FR-009] 在 `src/recon_v1.py` 实现三项整体指标聚合，`refunded` 只进退款单量；引用 `data-model.md` 的 `店铺汇总.order_count`、`店铺汇总.refund_count`、`月度统计结果.total_gmv`、`月度统计结果.total_orders`、`月度统计结果.total_refunds`
- [x] T011 [US1] [FR-005] 在 `src/recon_v1.py` 实现 Markdown 渲染骨架（标题 + 三项指标区块），验证输出到 `out/brief-ch05.md`
- [x] T012 [US1] [FR-007] 在 `src/recon_v1.py` 简报头部写入数据源文件名与口径版本 `v1.1`；引用 `data-model.md` 的 `简报.source_name`、`简报.caliber_version`

**Checkpoint**: `python3 src/recon_v1.py data/orders.csv out/brief-ch05.md && cat out/brief-ch05.md`，三项数字与来源标注齐全。

---

## Phase 4: User Story 2 - 识别头部店铺与客单价 (Priority: P2)

**Goal**: 简报明确标出 GMV 最高的店铺及其客单价。

**Independent Test**: 仅含一家店铺的数据上，该店即为头部店铺，检查其识别与客单价即可。

### Tests for User Story 2

- [x] T013 [US2] [FR-013] 在 `tests/test_brief.py` 写头部店铺用例：单店数据 + 两家 GMV 并列数据，断言头部唯一且客单价正确

### Implementation for User Story 2

- [x] T014 [US2] [FR-003] 在 `src/recon_v1.py` 实现头部店铺识别与客单价输出，按未舍入 GMV 降序、`shop_id` 升序取第一；引用 `data-model.md` 的 `月度统计结果.top_shop`、`店铺汇总.avg_order_value`

**Checkpoint**: `out/brief-ch05.md` 中头部店铺唯一可辨，客单价为两位小数。

---

## Phase 5: User Story 3 - 逐店核对明细 (Priority: P2)

**Goal**: 统计范围内每家店铺都有明细条目，含零 GMV 店铺。

**Independent Test**: 单店数据上该店明细条目完整呈现即可。

### Tests for User Story 3

- [x] T015 [US3] [FR-013] 在 `tests/test_brief.py` 写“脏行跳过”用例：复制 `data/orders_edge.csv` 到临时目录作为输入，断言非法行产生 warning 且不进入任何数字；另构造一条 `unit_price=-9.90` 的临时样本（现有三份数据均无负单价，edge 样本实为负数量与空单价且已被拦截），断言该行被跳过且不贡献 GMV；不修改 `data/`。

### Implementation for User Story 3

- [x] T016 [US3] [FR-004] 在 `src/recon_v1.py` 实现各店明细区块，零 GMV 店铺仍保留；引用 `data-model.md` 的 `店铺汇总.shop_id`、`店铺汇总.order_count`、`店铺汇总.refund_count`、`店铺汇总.gmv`、`店铺汇总.avg_order_value`、`月度统计结果.shops`
- [ ] T023 [US3] [FR-014] 在 `src/recon_v1.py` 中统计跳过的非法行数与原因分类，并在简报中输出「跳过行数」区块；跳过数为 0 时输出「本次无跳过行」。

**Checkpoint**: `out/brief-ch05.md` 明细行数等于店铺数，且无脏行贡献。

---

## Phase 6: User Story 4 - 直接用于向上汇报 (Priority: P3)

**Goal**: 简报自包含，接收方仅凭文档即可复算全部数字。

**Independent Test**: 把 `out/brief-ch05.md` 作为唯一材料交给未参与生成的阅读者，能复述核心数字与统计范围即通过。

### Tests for User Story 4

- [x] T017 [US4] [FR-008] [FR-013] 在 `tests/test_brief.py` 新增第 5 个用例：从 `data/orders_v2.csv` 取重复的 `SO202612008` 两行（状态 `refunded`/`paid`、单价均 `59.00`），将 `order_time` 分别改为 `2026-11-10 09:30:11` 与 `2026-11-12 09:30:11` 后写入临时输入（原 12 月日期在统计窗外，不改写会空过）；断言去重后仅保留 `paid` 行，即 `order_count=1`、`gmv=59.00`、`refund_count=0`（`refund_count=0` 是区分去重前/后的关键断言）；临时输入放 `out/` 或系统临时目录，不修改 `data/`

- [x] T018 [US4] [FR-013] 在 `tests/test_brief.py` 补"源缺失"用例：传入不存在的源路径，断言退出码 2 且不产出简报文件

### Implementation for User Story 4

- [x] T019 [US4] [FR-006] [FR-007] 在 `src/recon_v1.py` 确保简报自包含：来源、口径版本与全部数字均由同一次运行得出；引用 `data-model.md` 的 `简报.body`、`简报.source_name`、`简报.caliber_version`

**Checkpoint**: `out/brief-ch05.md` 可独立转发，`out/brief.md` 未被触碰。

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: 全量验证与合规扫描

- [x] T020 [P] [FR-013] 运行 `python3 -m unittest discover -s tests -p 'test_*.py' -v`，5 个用例全部 OK；并运行 `quickstart.md` 全部验证命令，简报输出统一用 `out/brief-ch05.md`
- [x] T021 [P] [FR-008] [FR-007] 更新 `quickstart.md`：把验证输出路径统一为 `out/brief-ch05.md`，注明 `out/brief.md` 为历史产物不得覆盖
- [x] T022 [FR-011] [FR-012] 合规扫描：`print`/`float`/第三方依赖/`data/` 只读/退出码，全部符合宪法原则

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 无依赖；T001、T002 文件不同，可并行
- **Foundational (Phase 2)**: 依赖 Setup；本阶段全部改 `src/recon_v1.py`，严格串行，BLOCKS 所有用户故事
- **User Stories (Phase 3–6)**: 依赖 Foundational；按 P1 → P2 → P2 → P3 顺序推进，每个故事可独立验证
- **Polish (Phase 7)**: 依赖全部用户故事完成

### User Story Dependencies

- **US1 (P1)**: Foundational 后即可开始，不依赖其他故事
- **US2 (P2)**: 依赖 US1 的三项聚合结果，但可独立用单店数据测试
- **US3 (P2)**: 依赖 US1/US2 的汇总结构，但可独立用单店数据测试
- **US4 (P3)**: 依赖前三故事的完整内容

### Within Each User Story

- 测试任务先写，确认失败后再实现（T009→T010/T011/T012 等）
- 先聚合、再渲染、最后标注与集成
- 每个 Checkpoint 可独立停下验证

### Parallel Opportunities

- Phase 1: T001 ∥ T002
- Phase 7: T020 ∥ T021（不同文件）
- 其余任务集中在 `src/recon_v1.py` 或 `tests/test_brief.py`，同文件不可并行；跨故事并行仅在多人分工时成立

---

## Parallel Example: User Story 1

```bash
# Phase 1 可并行：
Task T001: 核对 spec-numbers.md v1.1 与 plan.md 决策（只读）
Task T002: 创建 tests/test_brief.py 骨架

# US1 内部串行：
T009 测试 → T010 聚合 → T011 渲染 → T012 标注
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup
2. Phase 2 Foundational（关键阻塞）
3. Phase 3 US1
4. **STOP and VALIDATE**: 比对 `out/brief-ch05.md` 三项数字
5. 此时已可交付最小可用简报

### Incremental Delivery

1. Setup + Foundational → 口径基线恢复
2. + US1 → 三项指标（MVP）
3. + US2 → 头部店铺与客单价
4. + US3 → 各店明细
5. + US4 → 自包含汇报文档
6. 每步均不破坏前一步产物

---

## FR → 任务覆盖表

| FR | 覆盖任务 |
|----|----------|
| FR-001 | T003 |
| FR-002 | T010 |
| FR-003 | T014 |
| FR-004 | T016 |
| FR-005 | T011 |
| FR-006 | T007, T019 |
| FR-007 | T012, T019, T021 |
| FR-008 | T001, T004, T005, T017, T021 |
| FR-009 | T010 |
| FR-010 | T003 |
| FR-011 | T007, T022 |
| FR-012 | T004, T006, T022 |
| FR-013 | T002, T009, T013, T015, T017, T018, T020 |
| FR-014 | T023 |

**未被任何任务覆盖的 FR**：无。FR-001 至 FR-014 全部覆盖。

> 说明：FR-013 原文要求四种情形；按用户补充新增第 5 例（重复 `order_id` 去重），由 T017 承载，同时归入 FR-008（口径唯一出处）。

---

## Notes

- `[P]` 任务 = 不同文件且无依赖
- `[Story]` 标签用于追溯用户故事
- 所有验证输出路径为 `out/brief-ch05.md`，禁止写 `out/brief.md`
- 每个 Checkpoint 均可独立验证
- 禁止修改 `data/` 下任何文件
