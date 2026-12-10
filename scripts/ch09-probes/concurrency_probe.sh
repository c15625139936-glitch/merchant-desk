#!/usr/bin/env bash
# 第 9 章 实验 9.2：两个 headless 进程同时「读-改-写」同一个文件，验证丢失更新
# 关键设计：prompt 强制「读出原有内容 → 一字不改写回 → 末尾追加一行」，制造读-改-写窗口
# 若只做 append，操作系统保证不丢，实验必然假绿

set -u

cd "$HOME/Dev/merchant-desk" || { echo "FATAL: cannot cd merchant-desk"; exit 1; }

mkdir -p notes
printf 'BASE\n' > notes/concurrency-probe.md

echo "=== SEED ==="
cat notes/concurrency-probe.md

PROMPT_A='读 notes/concurrency-probe.md，把原有每一行一字不改地写回去，并在末尾追加一行：ALPHA-01。只做这一件事。'
PROMPT_B='读 notes/concurrency-probe.md，把原有每一行一字不改地写回去，并在末尾追加一行：BETA-01。只做这一件事。'

rm -f /tmp/pA.log /tmp/pB.log

codebuddy -p "$PROMPT_A" -y --max-turns 4 > /tmp/pA.log 2>&1 &
PA=$!
codebuddy -p "$PROMPT_B" -y --max-turns 4 > /tmp/pB.log 2>&1 &
PB=$!

wait "$PA"; EA=$?
wait "$PB"; EB=$?

echo "=== EXIT ==="
echo "EXIT_A=$EA EXIT_B=$EB"

echo "=== FILE ==="
cat notes/concurrency-probe.md

echo "=== TAIL A ==="
tail -c 300 /tmp/pA.log 2>/dev/null
echo
echo "=== TAIL B ==="
tail -c 300 /tmp/pB.log 2>/dev/null
echo
