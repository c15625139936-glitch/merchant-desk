# CODEBUDDY.md

本文件是本仓库的地图：这是什么项目、怎么跑、文件在哪。它不承载业务口径，也不承载编码规则——口径的唯一权威是 spec-numbers.md，编码红线在 .codebuddy/rules/python.md，多步流程在 .codebuddy/skills/。三处若冲突，以更专门的那份为准，本文件让位。

## 项目概述

按店铺汇总订单的 CSV 对账工具。主线是单一脚本 src/recon_v1.py（210 行），已按 Speckit 规格化：规格件在 specs/001-monthly-recon-brief/，工程原则在 .specify/memory/constitution.md（15 条），口径冻结在 spec-numbers.md（v1.1 十条）。

## 常用命令

    python3 -m unittest discover -s tests -v          # 回归测试，14 个用例
    python3 src/recon_v1.py data/orders.csv out/brief-ch05.md
    python3 src/recon_v1.py data/orders.csv out/recon.csv
    git tag --list

环境：Python 3.15.2（实测）。main() 按第二个参数的后缀分流：.md 输出六区块简报，.csv 输出对账表。参数不足或源文件不存在时退出码为 2。

## 文件地图

- src/recon_v1.py —— 唯一实现。模块常量 WINDOW_START / WINDOW_END / CALIBER_VERSION；load_rows 返回 (rows, skips)；summarize 用未舍入 GMV 排序。
- tests/test_brief.py —— 14 个用例，全部为完整字符串断言。
- data/ —— orders.csv（11 月干净样例，24 行）、orders_v2.csv（12 月数据，含重复 order_id 与非法时间）、orders_edge.csv（异常行，仅供容错检验，任何行不得并入口径）。
- out/ —— brief-ch05.md 是当前验证产物；recon_v1.csv 是第 4 章历史产物（CRLF），保留不动。
- evidence/ —— ch03.md、ch04.md、ch05.md、ch06.md，逐章实验记录。
- specs/001-monthly-recon-brief/ —— spec.md、plan.md、tasks.md、data-model.md、research.md、contracts/cli.md、quickstart.md。

## 常驻来源的分工

- .codebuddy/rules/python.md —— 编码红线，8 组 32 条，每轮无条件生效。
- .codebuddy/skills/recon-verify/SKILL.md —— 回归验证流程（先取证后清理），按需加载。
- .codebuddy/commands/ —— 9 个 speckit.* 命令。
- .specify/ —— 宪法、模板与 speckit 脚本。

## 维护约定

- tests/、evidence/ 已存在且是有效产物。任何"它们为空""没有测试框架""没有可运行的测试命令"的说法都是过期信息。
- 业务口径只写在 spec-numbers.md，本文件不复述。
- 本文件每章封口时校对一次。它一旦失真，会以陈述句的形式污染每一轮上下文。
- SQL 通道依赖启动目录：必须在仓库根启动 CodeBuddy。mcp-server-sqlite@0.0.2 实测忽略 --db 与 SQLITE_DB_PATH，只在当前目录新建 database.db；换目录启动会得到一个空库，症状是工具正常但所有查询返回 []。
