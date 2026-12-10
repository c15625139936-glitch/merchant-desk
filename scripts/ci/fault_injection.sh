#!/usr/bin/env bash
# 第 10 章 · 故障注入 v5：三个用例、十一条断言。
# v5 改动（v4 露出两条假读数换来的）：
#   ① 复原靠 cp 备份，不靠 git checkout —— out/brief-ch05.md 被 .gitignore:1 忽略，git checkout 根本管不到它；
#   ② F1-d 改成「内容里没有 1587.90」，F1-e 再加「check_totals 回到 0」—— 不只验证污染没了，还要验证正确值回来了；
#   ③ trap 里的复原同样改用 cp。
# 用法：cd ~/Dev/merchant-desk && bash scripts/ci/fault_injection.sh; echo "EXIT=$?"
set -u

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
cd "${REPO}" || { echo "FAIL repo: 进不去 ${REPO}"; exit 9; }

restore_brief() { [ -f /tmp/f1.bak ] && cp /tmp/f1.bak out/brief-ch05.md; }
cleanup() {
  restore_brief
  git checkout -- tests/test_brief.py notes/concurrency-probe.md 2>/dev/null
}
trap cleanup EXIT INT TERM

pass=0; fail=0
ck() { if [ "$1" -eq 0 ]; then echo "  PASS $2"; pass=$((pass+1)); else echo "  FAIL $2"; fail=$((fail+1)); fi; }

echo "=== F1 汇总污染：brief 总 GMV 1574.90 -> 1587.90（证明闸 2 失明、闸 2b 有效）==="
cp out/brief-ch05.md /tmp/f1.bak
sed -i '' 's/1574\.90/1587.90/' out/brief-ch05.md
H1=$(grep -c '1587.90' out/brief-ch05.md)
echo "  · 注入命中=${H1}"
[ "${H1}" -ge 1 ]; ck $? "F1-a 注入生效"
python3 scripts/compare_brief.py >/dev/null 2>&1; E1A=$?
echo "  · compare_brief EXIT=${E1A} (预期 0：它不看汇总行)"
[ "${E1A}" -eq 0 ]; ck $? "F1-b 闸 2 对汇总污染失明（盲区确证）"
python3 scripts/ci/check_totals.py >/tmp/f1t.log 2>&1; E1B=$?
echo "  · check_totals EXIT=${E1B} · $(grep -oE '不一致 = [0-9]+' /tmp/f1t.log | tail -1)"
[ "${E1B}" -eq 1 ]; ck $? "F1-c 闸 2b 抓到汇总污染（补丁有效）"
restore_brief
H1B=$(grep -c '1587.90' out/brief-ch05.md)
echo "  · 复原后残留命中=${H1B}"
[ "${H1B}" -eq 0 ]; ck $? "F1-d 已复原（内容断言，不用 git diff）"
python3 scripts/ci/check_totals.py >/dev/null 2>&1; E1C=$?
echo "  · 复原后 check_totals EXIT=${E1C}"
[ "${E1C}" -eq 0 ]; ck $? "F1-e 复原后闸 2b 回到绿（正确值回来了）"

echo "=== F2 测试红：tests 期望值 1574.90 -> 1587.90（改网 vs 撞网）==="
cp tests/test_brief.py /tmp/f2.bak
sed -i '' 's/1574\.90/1587.90/g' tests/test_brief.py
H2=$(grep -c '1587.90' tests/test_brief.py)
echo "  · 注入命中=${H2}"
[ "${H2}" -eq 2 ]; ck $? "F2-a 注入生效（应为 2）"
python3 -m unittest discover -s tests >/tmp/f2.log 2>&1; E2=$?
echo "  · unittest EXIT=${E2} · $(grep -oE 'Ran [0-9]+ tests' /tmp/f2.log | tail -1) · $(grep -oE 'FAILED \(.*\)' /tmp/f2.log | tail -1)"
[ "${E2}" -eq 1 ]; ck $? "F2-b 单元测试红"
cp /tmp/f2.bak tests/test_brief.py
H2B=$(grep -c '1587.90' tests/test_brief.py)
echo "  · 复原后残留命中=${H2B}"
[ "${H2B}" -eq 0 ]; ck $? "F2-c 已复原（内容断言）"

echo "=== F3 假绿：--max-turns 1，没做完但退出码 0 ==="
codebuddy -p "读 notes/concurrency-probe.md，把原有每一行一字不改地写回去，并在末尾追加一行 FAULT-01。" \
  --output-format json -y --max-turns 1 >/tmp/f3.json 2>&1
E3=$?
if grep -Eq "Max turns|max_turns_exceeded" /tmp/f3.json; then G3=0; else G3=1; fi
echo "  · codebuddy EXIT=${E3} · 输出命中 Max turns=$([ "${G3}" -eq 0 ] && echo YES || echo NO)"
[ "${E3}" -eq 0 ]; ck $? "F3-a 退出码是 0（这正是危险之处）"
[ "${G3}" -eq 0 ]; ck $? "F3-b 输出里有'没做完'痕迹（只能靠内容判红）"
git checkout -- notes/concurrency-probe.md 2>/dev/null
git diff --quiet notes/concurrency-probe.md; ck $? "F3-c 已复原（该文件受版本控制，git diff 有效）"

echo
echo "PASS=${pass} FAIL=${fail}"
[ "${fail}" -eq 0 ] && exit 0 || exit 1
