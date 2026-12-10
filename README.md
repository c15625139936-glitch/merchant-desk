# merchant-desk · 商家订单对账助手

一条主线，十章加固。每章只加一层能力，加完必须留下**实物、日志或退出码**；结论只写证据支持得住的那一半。

这个仓库的用途不是「跑通一个 demo」，而是把 **CodeBuddy 架构师认证**十章的内容压在同一套代码上，做成可复核的实战记录。

## 它在做什么

读 `data/orders.csv`（24 行、7 列、6 家店），按 `spec-numbers.md` v1.1 的十条口径，产出一份月度对账简报：总 GMV、总单量、退款单量、各店 GMV / 单量 / 退款单量 / 客单价。

口径要点：只统计 `data/orders.csv`；`refunded` 不计 GMV 与单量、只计退款单量；原始精度累加后 `ROUND_HALF_UP` 两位；排序按未舍入 GMV 降序、相同则 `shop_id` 升序。

已知正确值：总 GMV **1574.90**、有效单量 **20**、退款 **4**、总行 **24**。

## 怎么跑

```bash
# 1. 生成简报
python3 src/recon_v1.py

# 2. 单元测试（14 项）
python3 -B -m unittest discover -s tests -q

# 3. 两条通道逐行比对（24 项，退出码 0/1）—— 输出不可接管道
python3 scripts/compare_brief.py; echo "EXIT=$?"

# 4. 汇总自洽校验（闸 2b）
python3 scripts/ci/check_totals.py; echo "EXIT=$?"

# 5. 本地流水线（八道闸）
bash scripts/ci/run_pipeline.sh; echo "EXIT=$?"

# 6. 故障注入（三个用例、十一条断言）
bash scripts/ci/fault_injection.sh; echo "EXIT=$?"
```

第 5、6 步需要本机装有 `codebuddy` CLI（闸 3–5 会真实调用一次 headless）。前四步只依赖 Python 3 与标准库。

## 十章与证据

| 章 | 主题 | 证据 | tag |
|---|---|---|---|
| 03 | System Prompt | `evidence/ch03.md`（53 行） | `ch03-ch04-done` |
| 04 | 上下文工程 | `evidence/ch04.md`（58 行） | `ch03-ch04-done` |
| 05 | Speckit · 规格与测试 | `evidence/ch05.md`（234 行） | `ch05-done-v2` |
| 06 | Agent 技能 | `evidence/ch06.md`（152 行） | `ch06-done-v2` |
| 07 | MCP | `evidence/ch07.md`（437 行） | `ch07-done` |
| 08 | Agent SDK | `evidence/ch08.md`（135 行） | `ch08-agent-sdk` |
| 09 | 多 Agent | `evidence/ch09.md`（150 行） | `ch09-agents` |
| 10 | CI/CD | `evidence/ch10.md`（110 行） | `ch10-cicd` |

第 01、02 章（基础与模式配置）没有留下独立 evidence，此处不补写。

## 三个能被复跑的数字

- **24 项**：SQL 通道与 Python 通道逐店逐字段比对，差异 0，退出码 0/1 可被 CI 直接读。
- **81 → 71**：显式注入 MCP 与降级后的工具数差额，可数、不复述。
- **1329 行**：八份 evidence 合计，每份对上一个 tag。

## 这一路抓到的假读数

1. **退出码 0，任务没做完**：`Max turns exceeded` 时退出码仍是 0。只看退出码的流水线对这一整类失败完全瞎。
2. **断言判反**：把「退出码 0」当通过，而用例期望 1；没抓到的记 PASS、真变红的记 FAIL。
3. **「已复原」永远为真**：用 `git diff` 验证一个未被跟踪的产物文件，它恒返回 0。
4. **陈旧字节码**（机制推断，未做成可复现用例）：等长替换让 pyc 指纹 `(mtime 秒级, size)` 双命中。防护：清 `__pycache__` + `python3 -B`。
5. **闸 2 的覆盖盲区**：`compare_brief.py` 只比 6 店 × 4 字段，不看汇总行。于是同一份被改坏的文件，它判 0 差异、`check_totals` 判不一致。为此新增闸 2b。

## 目录

```
src/recon_v1.py            唯一业务入口
tests/test_brief.py        14 项测试
spec-numbers.md            口径 v1.1（十条，权威）
specs/001-monthly-recon-brief/   spec / plan / tasks / data-model / contracts
scripts/compare_brief.py    24 项逐行比对（验收工具）
scripts/ci/                 流水线、闸 2b、故障注入
scripts/ch08-probes/        Agent SDK 四个探针
scripts/ch09-probes/        三版并发实验脚本
evidence/                   八章证据
.codebuddy/                 规则、技能、四个子代理配置
notes/                      并发探针种子文件
out/                        产物（已 gitignore）
```

## 还没做的

- 远端 CI 未接（本地八道闸已成型，未上托管 runner）。
- `--subagent-permission-mode` 未实测；子代理超时（`CODEBUDDY_SUBAGENT_TIMEOUT_MS`）未设。
- 并发上限未测（默认每会话 20，只用了 2 个进程，不外推）。
- Team 模式未真建队；「同时编辑互相覆盖」三版实验 0 次复现，机制只到「现象确证 + 模型自述」。
- 第 01、02 章无独立 evidence。
