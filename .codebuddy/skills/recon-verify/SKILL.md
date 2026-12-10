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
git diff --stat -- src/ tests/                            # 物证：源码是否干净

若 src/__pycache__ 存在，记录 pyc 头部与源码比对（头 16 字节：magic / flags / 源 mtime / 源 size）：

python3 - <<'PY'
import glob, os, struct
for p in glob.glob("src/__pycache__/*.pyc"):
    with open(p, "rb") as f:
        magic, flags, mtime, size = struct.unpack("<4sIII", f.read(16))
    src = "src/" + os.path.basename(p).split(".")[0] + ".py"
    st = os.stat(src)
    print(p, "header-mtime", mtime, "src-mtime", int(st.st_mtime),
          "header-size", size, "src-size", st.st_size)
PY

两个值完全相同 = 缓存会被信任，这是根因的直接证据。

## 第 1 步 · 清缓存（只在第 0 步留证之后）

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

1. 红线不在此重复：清缓存与恢复用 git checkout、禁止改断言换绿灯、结论必须可追溯、引用必须可核——一律见 .codebuddy/rules/python.md 第 7 组与第 8 组。
2. 归因前不得通读源码与测试：先按 FAIL 名单定位，只读与之相关的片段。通读 440 行未提升证据强度，只增加耗时（A 组：1m45s）。
3. 未达归因门槛前，任何"大概""应该"式判断都不得写进结论。
