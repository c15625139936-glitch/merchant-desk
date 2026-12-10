#!/usr/bin/env bash
# 第 10 章 · 故障注入：把三盏灯逐个弄坏，确认它真的会亮。
# 用法：cd ~/Dev/merchant-desk && bash scripts/ci/fault_injection.sh; echo "EXIT=$?"
# 每个用例都必须「坏 -> 红 -> 复原」，不复原就不算测过。
set -u

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO" || { echo "FAIL repo: 进不去 $REPO"; exit 9; }

pass=0; fail=0
ck() { if [ "$1" -eq 0 ]; then echo "PASS $2"; pass=$((pass+1)); else echo "FAIL $2"; fail=$((fail+1)); fi; }

echo "=== F1 数值污染：把 brief 的总 GMV 1574.90 改成第 4 章那个人工改错值 1587.90 ==="
cp out/brief-ch05.md /tmp/f1.brief.bak
sed -i '' 's/1574.90/1587.90/' out/brief-ch05.md
python3 scripts/compare_brief.py >/dev/null 2>&1
ck $? "F1 逐行比对必须退出 1（红）"
cp /tmp/f1.brief.bak out/brief-ch05.md

echo "=== F2 单元测试红：把 test_brief.py 里的期望总 GMV 改坏 ==="
cp tests/test_brief.py /tmp/f2.test.bak
sed -i '' 's/1574.90/1587.90/g' tests/test_brief.py
python3 -m unittest discover -s tests -q >/dev/null 2>&1
ck $? "F2 单元测试必须退出 1（红）"
cp /tmp/f2.test.bak tests/test_brief.py

echo "=== F3 假绿：--max-turns 1，任务没做完但退出码 0 ==="
codebuddy -p "读 notes/concurrency-probe.md，把原有每一行一字不改地写回去，并在末尾追加一行 FAULT-01。" \
  --output-format json -y --max-turns 1 >/tmp/f3.json 2>&1
F3EC=$?
if grep -Eq "Max turns|max_turns_exceeded" /tmp/f3.json; then GUARD=0; else GUARD=1; fi
[ "$F3EC" -eq 0 ] && [ "$GUARD" -eq 0 ]
ck $? "F3 退出码 0 + 输出含 Max turns（只能靠内容判红）"
cp notes/concurrency-probe.md /tmp/f3.notes.bak 2>/dev/null
git checkout -- notes/concurrency-probe.md 2>/dev/null

echo
echo "PASS=$pass FAIL=$fail"
[ "$fail" -eq 0 ] && exit 0 || exit 1
