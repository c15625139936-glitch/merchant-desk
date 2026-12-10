#!/usr/bin/env bash
# 第 9 章 实验 9.2 v2：提高轮次预算，并分别取证「各进程是否真的写过」
# v1 的教训：两个进程都撞 --max-turns 4，文件里只剩 BETA，无法区分
#   ① A 的写被 B 覆盖（丢失更新）
#   ② A 根本没写成（轮次耗尽）
# 另外 v1 暴露了一个更重要的现象：轮次耗尽时退出码仍是 0（假绿实证）

set -u
cd "$HOME/Dev/merchant-desk" || { echo "FATAL: cannot cd merchant-desk"; exit 1; }

MAXT=12
mkdir -p notes
printf 'BASE\n' > notes/concurrency-probe.md
rm -f /tmp/pA.log /tmp/pB.log

echo "=== SEED ==="
cat notes/concurrency-probe.md

PROMPT_A='读 notes/concurrency-probe.md，把原有每一行一字不改地写回去，并在末尾追加一行：ALPHA-01。只做这一件事，不要读别的文件。'
PROMPT_B='读 notes/concurrency-probe.md，把原有每一行一字不改地写回去，并在末尾追加一行：BETA-01。只做这一件事，不要读别的文件。'

START=$(date +%s)

codebuddy -p "$PROMPT_A" -y --max-turns "$MAXT" > /tmp/pA.log 2>&1 &
PA=$!
codebuddy -p "$PROMPT_B" -y --max-turns "$MAXT" > /tmp/pB.log 2>&1 &
PB=$!

wait "$PA"; EA=$?
wait "$PB"; EB=$?
END=$(date +%s)

echo "=== EXIT ==="
echo "EXIT_A=$EA EXIT_B=$EB ELAPSED=$((END-START))s MAXT=$MAXT"

echo "=== SELF CLAIM ==="
echo "A_mentions_ALPHA=$(grep -c ALPHA-01 /tmp/pA.log || true)"
echo "B_mentions_BETA=$(grep -c BETA-01 /tmp/pB.log || true)"
if grep -q "Max turns" /tmp/pA.log; then echo "A_HIT_MAXTURNS=YES"; else echo "A_HIT_MAXTURNS=NO"; fi
if grep -q "Max turns" /tmp/pB.log; then echo "B_HIT_MAXTURNS=YES"; else echo "B_HIT_MAXTURNS=NO"; fi

echo "=== FILE ==="
cat -n notes/concurrency-probe.md
echo "LINES=$(wc -l < notes/concurrency-probe.md | tr -d ' ')"

echo "=== TAIL A ==="
tail -c 400 /tmp/pA.log 2>/dev/null
echo
echo "=== TAIL B ==="
tail -c 400 /tmp/pB.log 2>/dev/null
echo
