# Python 编码规则

依据 `src/recon_v1.py` 的现有风格制定。每条规则均为可判定规则。

## 金额计算

- 必须用 `decimal.Decimal` 表示和计算金额,禁止使用 `float` 或内置 `round()`。(依据: `src/recon_v1.py:8`)
- 必须把精度单位定义为 `MONEY = Decimal("0.01")`,量化必须调用 `quantize(MONEY, ROUND_HALF_UP)`,禁止在业务代码中另行硬编码量化精度。(依据: `src/recon_v1.py:12,71,76`)
- 中间计算必须保留 `Decimal` 原始精度(`amount = unit * qty`、`gmv` 累加),禁止在聚合过程中量化;只允许在写输出时量化。(依据: `src/recon_v1.py:55,64,76`)
- 分母为 0 时均价必须取 `Decimal("0.00")`,禁止直接做除法。(依据: `src/recon_v1.py:71`)
- 金额解析必须封装为独立函数,对输入 `strip()` 后用 `except Exception` 捕获并返回 `None`,禁止让解析失败抛出异常。(依据: `src/recon_v1.py:22-26`)
- 排序键中涉及金额的字符串必须先 `Decimal(...)` 转换再比较,禁止按字符串字典序比较金额。(依据: `src/recon_v1.py:81`)

## 日志

- 必须用 `logging.getLogger("recon")` 创建 logger,禁止用 `print()` 输出运行信息。(依据: `src/recon_v1.py:15`)
- 必须用 `logging.basicConfig(level=logging.INFO, format="[%(name)s] %(message)s")` 初始化日志,禁止改用其他 format 或级别。(依据: `src/recon_v1.py:19`)
- 日志消息必须用中文并以 `" - "` 作分隔;跳过类消息必须以 `"跳过第 %d 行 - "` 开头并后接具体原因。(依据: `src/recon_v1.py:35,40,47,88,93,102`)
- 日志消息中的动态值必须用 `%d`/`%s`/`%r` 占位符加位置参数传入,禁止在日志消息中使用 f-string;输出给用户的字符串使用 f-string;仍禁止字符串 `+` 拼接。(依据: `src/recon_v1.py:35,93,102`)
- 状态非法、时间格式非法、数量或单价非法的行必须 `logger.warning` 后 `continue`,禁止静默跳过;日期窗口外的行必须静默跳过,禁止打日志。(依据: `src/recon_v1.py:34-48,42-43`)

## 异常与退出码

- 参数不足或源文件不存在必须 `logger.error` 后 `return 2`,禁止抛出异常或返回其他非零码。(依据: `src/recon_v1.py:87-94`)
- 正常完成必须 `return 0`,入口必须用 `sys.exit(main(sys.argv))` 传递退出码。(依据: `src/recon_v1.py:103,107`)
- 单行数据错误必须用哨兵值或 `continue` 在行级消化,禁止让单行非法数据终止整个程序。(依据: `src/recon_v1.py:25-26,39-41,46-48`)
- 数量解析必须写作 `int(row.get("qty") or 0)`,空值回退为 0,禁止直接 `int(row["qty"])`。(依据: `src/recon_v1.py:45`)

## 类型注解

- 文件首行之后必须写 `from __future__ import annotations`,禁止省略。(依据: `src/recon_v1.py:2`)
- 每个函数必须同时标注全部参数与返回值类型,禁止出现无注解的函数定义。(依据: `src/recon_v1.py:18,22,29,61,85`)
- 容器类型必须使用 PEP 585 内置泛型 `list[...]`/`dict[...]`,联合类型必须使用 `X | Y`,禁止使用 `typing.List`/`typing.Dict`/`Optional`/`Union`。(依据: `src/recon_v1.py:22,29,61,85`)
- 空容器变量必须用行内注解声明类型(如 `rows: list[dict] = []`),禁止裸赋值 `rows = []`。(依据: `src/recon_v1.py:30,62,69`)
- 多字段结构化数据(如行数据)优先使用 `TypedDict` 标注,简单返回类型使用 `dataclass`,不再强制要求标注为裸 `dict`。(依据: `src/recon_v1.py:30,49-57`)

## 注释

- 模块开头必须写一行中文 docstring,形如 `"""对账脚本 vN：...。"""`,禁止省略。(依据: `src/recon_v1.py:1`)
- 仅模块级 docstring 必需,函数级 docstring 可选(允许编写);仍禁止添加 `#` 行内注释与 TODO/FIXME 标记。(依据: `src/recon_v1.py:1`)
- 业务规则必须通过常量名(如 `VALID_STATUS`)和日志文本表达,禁止用注释替代。(依据: `src/recon_v1.py:13,35`)

## 数据文件只读

- 禁止以写模式(`"w"`、`"a"`)打开 `data/` 下的任何文件,禁止对其调用 `unlink`、`rename` 或 `replace`。
- 输出路径必须由 CLI 第二个参数指定且位于 `out/`,禁止把结果写回源文件。(依据: `src/recon_v1.py:90-101`)
- 读取源文件必须使用 `path.open(encoding="utf-8-sig", newline="")`,禁止使用系统默认编码。(依据: `src/recon_v1.py:31`)
- 写出目标文件必须使用 `dst.open("w", encoding="utf-8", newline="")`,写前必须调用 `dst.parent.mkdir(parents=True, exist_ok=True)`。(依据: `src/recon_v1.py:97-98`)

## 放宽说明

- 条款一(函数 docstring)
  - 原条款: 禁止编写函数级 docstring,禁止添加 `#` 行内注释,禁止 TODO/FIXME 标记。(依据: `src/recon_v1.py` 全文仅第 1 行有 docstring)
  - 放宽后条款: 仅模块级 docstring 必需,函数级 docstring 可选(允许编写);仍禁止添加 `#` 行内注释与 TODO/FIXME 标记。
  - 放宽理由: 函数级 docstring 能说明非显然的意图、参数与返回值约束,提升可读性;强制禁止过于严苛,故改为可选,同时保留模块级必需以维持文件整体说明。

- 条款二(TypedDict / dataclass)
  - 原条款: 行数据必须标注为裸 `dict`,禁止引入 `TypedDict` 或 `dataclass` 描述行结构。(依据: `src/recon_v1.py:30,49-57`)
  - 放宽后条款: 多字段结构化数据(如行数据)优先使用 `TypedDict` 标注,简单返回类型使用 `dataclass`,不再强制要求标注为裸 `dict`。
  - 放宽理由: 结构化标注可提供字段级类型检查与编辑器补全,减少键名拼写错误;按数据复杂度选择 `TypedDict` 或 `dataclass`,比一律用裸 `dict` 更贴合实际需要。

- 条款三(f-string)
  - 原条款: 动态值必须用 `%d`/`%s`/`%r` 占位符加位置参数传入,禁止使用 f-string 或字符串 `+` 拼接。(依据: `src/recon_v1.py:35,93,102`)
  - 放宽后条款: 日志消息中的动态值必须用 `%d`/`%s`/`%r` 占位符加位置参数传入,禁止在日志消息中使用 f-string;输出给用户的字符串使用 f-string;仍禁止字符串 `+` 拼接。
  - 放宽理由: 日志消息走日志系统延迟格式化与级别过滤,占位符写法更高效且便于结构化处理;输出给用户的字符串用 f-string 更直观易读,二者场景不同,不应一刀切。

## 7. 测试与变异实验

- 任何变异（故意改坏代码以验证测试有效性）前后，必须清字节码缓存：`find . -name "__pycache__" -type d -prune -exec rm -rf {} +`；恢复源码必须用 `git checkout -- <文件>`，不得依赖临时副本。
  依据：第 5 章变异实验中 `/tmp` 副本被上一轮污染且 `src/__pycache__` 复用旧字节码，导致源码已恢复但 4 个测试持续报错，多耗 3 轮定位。

- 禁止修改或删除测试断言来达成绿灯；测试失败必须定位原因，不得改测试迁就实现。（依据：第 5 章"任务台账是计划、不能被改写成结果"，同一原则适用于断言）

## 8. 结论与引用

- 任何结论必须能追溯到本轮命令的真实输出行；禁止"已检查""应该没问题"式无输出结论。
- 禁止把任务描述里的前提（如"当前有 4 个测试失败"）复述为自己的发现；结论里每个数字都要指回自己命令输出的某一行。
- 引用出处必须可核：静态文档互相引用用锚点（引用原文那一句，不写行号，行号会随编辑漂移）；诊断时引用当下文件给"文件名:行号"。禁止写成"某文档某章"。（依据：第 6 章 B、A 两组连续两次把 rules/python.md 第 7 组错引为"CODEBUDDY.md 第 7 章"）

## 9. 外部工具接入

- 接入任何外部工具前，必须先做「握手 + 一次真实调用」两段验证；只到握手不算通。（依据：`evidence/ch07.md`「握手阶段不碰库文件」——`mcp-server-sqlite@0.0.2` 是懒打开，"看文件有没有创建"这个判据在握手阶段必然为空）
- 健康检查返回 ✓ 不等于数据正确；必须拿一个已知答案做一次真实调用对值。（依据：`evidence/ch07.md`「健康检查只验进程与握手，不验连的是不是对的文件」——`mcp get` 显示 ✓ 与 `lsof` 显示错文件同时成立）
- 改动 MCP 或工具配置后，必须查当日日志的 `cbc-kw=MCP`；没有日志证据不算生效。（依据：`evidence/ch07.md`「-32001: Request timed out」与「mcpServers=[] (count=0)」两行定案，握手失败会整条从注册表摘除，症状只剩"工具不存在"）
- 判断成败只用退出码，且链式命令或管道的最后一段必须就是被判断的那个命令；需要看退出码时禁止接管道，输出重定向到 `/dev/null` 或先捕获再判断。（依据：本章 `timeout 25 npx … ; echo "EXIT=$?"` 终端报 `command not found: timeout` 而日志记 `exitCode=0`；同晚 `python3 … | tail -6; echo "EXIT=$?"` 亦打印 `EXIT=0`，而脚本真实退出码为 1）
- 清理信任白名单时必须删掉"已不存在的名字"。（依据：`evidence/ch07.md`「白名单是名字集合，不是指纹集合」——`decoy` 已从 `.mcp.json` 删除而名字仍留在 `enabledMcpjsonServers`，同名即可免检加载）
