# Quickstart: 月度对账简报生成器

本文件是验证指南，不含实现代码。实现细节见 `plan.md`，数据结构见 `data-model.md`，命令契约见 `contracts/cli.md`。

## 前置条件

- 仓库根目录执行，Python 3.15.2。
- 只读源文件：`data/orders.csv`。
- 无第三方依赖、无构建步骤。

## 1. 生成简报

```bash
python3 src/recon_v1.py data/orders.csv out/brief.md
cat out/brief.md
```

预期：输出含数据源文件名与口径版本、三项整体指标、头部店铺及客单价、各店明细；所有金额两位小数。

## 2. 口径基线不被破坏

```bash
python3 src/recon_v1.py data/orders.csv out/_check.csv
diff out/recon_v1.csv out/_check.csv
```

预期：diff 无输出。验证完后删除 `out/_check.csv`。

## 3. 四种测试情形

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

预期：4 个用例全部 OK，分别覆盖正常汇总、退款剔除、脏行跳过、源缺失。

## 4. 失败语义

```bash
python3 src/recon_v1.py data/NOT_EXIST.csv out/x.md
echo $?
```

预期：退出码 `2`，且 `out/x.md` 不存在。

## 5. 合规扫描

```bash
grep -nE '\bprint\s*\(' src/recon_v1.py tests/test_brief.py
grep -nE '^\s*(import|from) ' src/recon_v1.py tests/test_brief.py
git diff -- data/
```

预期：`print` 无输出；import 仅标准库；`data/` 无改动。
