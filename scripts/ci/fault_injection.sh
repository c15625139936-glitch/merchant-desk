#!/usr/bin/env bash
# 第 10 章 · 故障注入 v2：三个用例，每个都三段式 —— 注入生效 → 必须变红 → 已复原。
# v2 相对 v1：把每个中间值打印出来（命中数、退出码、Ran 行、失败摘要），红了自己说原因。
# 用法：cd ~/Dev/merchant-desk && bash scripts/ci/fault_injection.sh; echo "EXIT=$?"
set -u

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO" || { echo "FAIL repo: 进不去 $REPO"; exit 9; }

pass=0; fail=0
ck() { if [ "$1" -eq 0 ]; then echo "  PASS $2"; pass=$((pass+1)); else echo "  FAIL $2"; fail=$((fail+1)); fi; }

echo "=== F1 数值污染：brief 总 GMV 1574.90 -> 1587.90（第 4 章那个人工错值）==="
cp out/brief-ch05.md /tmp/f1.bak
sed -i '' 's/1574\.90/1587.90/' out/brief-ch05.md
H1=$(grep -c '1587.90' out/brief-ch05.md)
echo "  · 注入命中=$H1"
[ "$H1" -ge 1 ]; ck $? "F1-a 注入生效"
python3 scripts/compare_brief.py >/dev/null 2>&1; E1=$?
echo "  · compare_brief EXIT=$E1"
[ "$E1" -eq 1 ]; ck $? "F1-b 逐行比对照红"
cp /tmp/f1.bak out/brief-ch05.md
git diff --quiet out/brief-ch05.md; ck $? "F1-c 已复原"

echo "=== F2 测试红：tests 期望值 1574.90 -> 1587.90（改网 vs 撞网的反向用例）==="
cp tests/test_brief.py /tmp/f2.bak
sed -i '' 's/1574\.90/1587.90/g' tests/test_brief.py
H2=$(grep -c '1587.90' tests/test_brief.py)
echo "  · 注入命中=$H2"
[ "$H2" -eq 2 ]; ck $? "F2-a 注入生效（应为 2）"
python3 -m unittest discover -s tests >/tmp/f2.log 2>&1; E2=$?
echo "  · unittest EXIT=$E2 · $(grep -oE 'Ran [0-9]+ tests' /tmp/f2.log | tail -1) · $(grep -oE 'FAILED \(.*\)' /tmp/f2.log | tail -1)"
[ "$E2" -eq 1 ]; ck $? "F2-b 单元测试红"
cp /tmp/f2.bak tests/test_brief.py
git diff --quiet tests/test_brief.py; ck $? "F2-c 已复原"

echo "=== F3 假绿：--max-turns 1，没做完但退出码 0 ==="
codebuddy -p "读 notes/concurrency-probe.md，把原有每一行一字不改地写回去，并在末尾追加一行 FAULT-01。" \
  --output-format json -y --max-turns 1 >/tmp/f3.json 2>&1
E3=$?
if grep -Eq "Max turns|max_turns_exceeded" /tmp/f3.json; then G3=0; else G3=1; fi
echo "  · codebuddy EXIT=$E3 · 输出命中 Max turns=$([ "$G3" -eq 0 ] && echo YES || echo NO)"
[ "$E3" -eq 0 ]; ck $? "F3-a 退出码是 0（这正是危险之处）"
[ "$G3" -eq 0 ]; ck $? "F3-b 输出里有'没做完'痕迹（内容判红才抓得到）"
git checkout -- notes/concurrency-probe.md 2>/dev/null
git diff --quiet notes/concurrency-probe.md; ck $? "F3-c 已复原"

echo
echo "PASS=$pass FAIL=$fail"
[ "$fail" -eq 0 ] && exit 0 || exit 1
