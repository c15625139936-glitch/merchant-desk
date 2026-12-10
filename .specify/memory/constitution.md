# merchant-desk Constitution

商家订单对账助手的开发宪法。服务于跨境电商卖家的月度 GMV 核对。
下列每条原则均为可判定规则：均可通过代码检查或测试验证。

## Core Principles

### I. 唯一权威数据源

data/orders.csv 是 2026-11 月唯一权威数据源。orders_edge.csv 为脏样本、
orders_v2.csv 为 12 月数据，任何统计不得并入。

**判定**：结果表与简报中的每个数字，必须能由仅以 data/orders.csv 为输入的脚本重跑复现
（对照原则 VIII）；orders_edge.csv、orders_v2.csv 中的任何订单均不得出现在统计结果中。

### II. 口径唯一出处

统计口径的唯一出处是 spec-numbers.md，代码中不得重复硬编码口径常量。

**判定**：代码中的任何口径常量必须可追溯到 spec-numbers.md 的具体条款，
不得出现与之冲突或重复定义的字面量；口径变更只改 spec-numbers.md，不改代码中的口径副本。

### III. 退款剔除

refunded 状态订单不计入 GMV 与单量，只计入退款单量。

**判定**：对含 refunded 行的输入，脚本输出的 order_count 与 gmv 不含该行贡献，
refund_count 含该行；由原则 XII 的"退款剔除"情形覆盖。

### IV. 时间窗闭区间

时间窗为闭区间 [2026-11-01 00:00:00, 2026-11-30 23:59:59]。

**判定**：order_time 等于两个端点的行计入统计，早于 2026-11-01 00:00:00
或晚于 2026-11-30 23:59:59 的行不计入；边界值由单测覆盖。

### V. 金额用 Decimal

一切金额使用 decimal.Decimal，禁止 float。

**判定**：代码中不得出现浮点数金额运算或 float(...) 金额转换；
金额变量与解析结果的类型为 Decimal。

### VI. 舍入时机

中间计算不做 quantize，仅在输出时 ROUND_HALF_UP 保留两位。

**判定**：quantize 只出现在写输出路径；gmv 累加与排序键使用未舍入的 Decimal 值；
单测使用"逐行舍入后相加会改变结果"的样本验证聚合后再舍入。

### VII. 客单价基准

客单价用未舍入的 GMV 计算后再舍入。

**判定**：avg_order_value = (未舍入 GMV / 单量) 后 ROUND_HALF_UP 保留两位；
单量为 0 时输出 0.00；单测覆盖"以舍入后 GMV 参与除法会得不同结果"的样本。

### VIII. 数字可复算

任何出现在报告里的数字必须能由脚本重跑得出，不允许手工填数。

**判定**：报告中的每个数字都能通过以 data/orders.csv 为输入重跑脚本并逐项比对得到；
报告中不存在无法由脚本输出推导的手写数值。

### IX. 输出标注

每份输出必须标注数据源文件名与口径版本号。

**判定**：输出文件（结果表与简报）含数据源文件名 data/orders.csv
与口径版本号（以 spec-numbers.md 标题版本为准，当前 v1.1）；缺失任一标注即不合规。

### X. 失败语义

源文件不存在时退出码为 2。脏行记 warning 后跳过，不得静默丢弃。

**判定**：源文件路径不存在时脚本 exit code 为 2；每个非法行产生一条 warning 日志
且该行不进入统计；不存在"跳过但未记录"的行。

### XI. 日志规范

禁止 print 输出，统一 getLogger("recon")，中文日志，消息用 " - " 分隔。

**判定**：代码中不得出现 print(；logger 由 logging.getLogger("recon") 创建；
所有日志消息为中文且含 " - " 分隔符。

### XII. 测试覆盖

tests/ 下每个脚本至少覆盖四种情形：正常汇总、退款剔除、脏行跳过、源文件缺失。

**判定**：tests/ 下每个测试脚本均包含对应四种情形的用例；缺任一情形即不合规。

### XIII. 标准库限定

不引入第三方依赖（pandas、numpy 等），只用标准库。

**判定**：依赖清单中无第三方依赖声明；代码中无 pandas、numpy 等非标准库 import。

### XIV. 数据只读

不修改 data/ 下任何文件。

**判定**：任何代码路径不得以写模式打开 data/ 下文件，不得对其调用 unlink、
rename 或 replace；版本控制中 data/ 文件内容不因脚本运行而改变。

### XV. 豁免披露

违反以上任一条的实现，必须在提交说明里显式写豁免理由。

**判定**：每次提交的说明中，凡偏离 I–XIV 任一原则的改动，
均写明所违反的原则编号与理由；未写明的偏离视为不合规。

## 技术边界（Technical Boundaries）

项目形态：Python 3.15（本地实测 3.15.2）单脚本对账工具，无构建系统、仅标准库。
口径文件：spec-numbers.md，当前版本 v1.1（2026-12-10）；任何口径解释以该文件为准。
权威数据：data/orders.csv（2026-11）；orders_edge.csv 与 orders_v2.csv
仅作脏行容错样本，不并入统计。
输出位置：out/ 目录；UTF-8 无 BOM、\n 换行；表头顺序见 spec-numbers.md §1。

## 合规审查（Compliance Review）

提交前对照 I–XV 逐条核对；每条均可用 grep、单测或重跑数字验证。
结果表与简报的数字必须与脚本重跑一致（原则 VIII）。
提交说明必须披露任何豁免（原则 XV）。
Python 实现细节遵循 .codebuddy/rules/python.md。

## Governance

本宪法优先于其他开发实践；与之冲突的规范以本宪法为准。
修正程序：修改需更新本文件、Sync Impact Report 与版本号；
口径类修改须同步 spec-numbers.md 版本。
版本策略遵循语义化版本：MAJOR 为原则删除或重定义，MINOR 为新增原则或实质扩展，
PATCH 为澄清、措辞或日期修订。
每次提交或 PR 必须验证 I–XV 全部原则；复杂度与豁免须在提交说明中写明理由。
运行时开发指导见 .codebuddy/rules/python.md。

**Version**: 1.0.1 | **Ratified**: 2026-12-10 | **Last Amended**: 2026-12-10
