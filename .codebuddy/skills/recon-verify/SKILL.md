---
name: recon-verify
description: 对账简报项目的回归验证与测试红灯排查。测试失败、断言不符、改了代码却仍报错、疑似缓存导致的假失败时使用；在改动 src/ 之后确认 14 个测试全绿并比对基线输出时也使用。
---

# recon-verify：回归验证与红灯排查

## 铁律：先取证，再清理

清理缓存会销毁唯一能证明"缓存有毒"的物证。任何情况下都不许把清理放在取证之前。

## 第 0 步 · 留证（必做，不得跳过）

python3 -m unittest discover -s tests 2>&1 | tee /tmp/recon-pre.txt | tail -5
grep -E "^(FAIL|ERROR)" /tmp/recon-pre.txt | sort -u      # FAIL 名单
ls -la src/__pycache__ 2>&1                               # 物证：pyc 是否存在
git diff --stat -- src/ tests/                            # 物证：源码是否干净

## 第 1 步 · 清缓存

find . -name "__pycache__" -type d -prune -exec rm -rf {} +

## 第 2 步 · 重跑并前后对比

python3 -m unittest discover -s tests 2>&1 | tee /tmp/recon-post.txt | tail -5
diff /tmp/recon-pre.txt /tmp/recon-post.txt

## 第 3 步 · 归因门槛

只有同时满足下面三条，才允许写"根因是缓存过期"：

1. 第 0 步有 FAIL 名单，且贴出测试名；
2. 第 2 步命令与用例数相同，结果由 FAIL 变 OK；
3. git diff --stat -- src/ tests/ 为空。

缺任何一条，结论降级为"未定位"，不得给出根因。

## 第 4 步 · 基线比对

python3 src/recon_v1.py data/orders.csv /tmp/chk.csv
diff <(tr -d '\r' < out/recon_v1.csv) /tmp/chk.csv && echo "基线一致"

## 第 5 步 · 结论四项

必须写全：① 执行过的命令；② 真实输出关键行；③ 归因，并指明它对应第 3 步哪一条证据；④ 是否改动 src/ 与 tests/。

## 硬约束

1. 恢复源码只用 git checkout -- <文件>，不得依赖临时副本。
2. 变异实验前后必须清 __pycache__；但诊断型任务必须先留证再清理。
3. 不许改断言换绿灯，不许删除或跳过测试。
4. 不许"已检查"式的无输出结论。
5. 引用出处必须给文件名加行号，不得写成"某文档某章"。
6. 不得把任务描述里的前提复述为自己的发现；结论里每个数字都要能指向自己命令输出的某一行。
