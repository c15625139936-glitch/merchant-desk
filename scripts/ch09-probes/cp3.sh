#!/usr/bin/env bash
# 第 9 章 实验 9.2 v3：强制「整文件 Write 覆盖」，验证丢失更新
# v2 教训：模型走的是 Edit（定位替换，其余行原样保留），所以两行都活着 →
#          文档「同时编辑会互相覆盖」在 Edit 路径下不成立，必须逼到 Write 才算测到

set -u
cd "$HOME/Dev/merchant-desk" || { echo "FATAL: cannot cd merchant-desk"; exit 1; }

MAXT=12
mkdir -p notes
printf 'BASE\n' > notes/concurrency-probe.md
rm -f /tmp/qA.log /tmp/qB.log

echo "=== SEED ==="
cat notes/concurrency-probe.md

PROMPT_A='读取 notes/concurrency-probe.md 的完整内容。然后必须使用 Write 工具把整个文件覆盖写回：原有全部行 + 末尾新增一行 GAMMA-01。禁止使用 Edit 工具，不要读取其他文件，不要做任何别的事。'
PROMPT_B='读取 notes/concurrency-probe.md 的完整内容。然后必须使用 Write 工具把整个文件覆盖写回：原有全部行 + 末尾新增一行 DELTA-01。禁止使用 Edit 工具，不要读取其他文件，不要做任何别的事。'

START=$(date +%s)

codebuddy -p "$PROMPT_A" -y --max-turns "$MAXT" > /tmp/qA.log 2>&1 &
PA=$!
codebuddy -p "$PROMPT_B" -y --max-turns "$MAXT" > /tmp/qB.log 2>&1 &
PB=$!

wait "$PA"; EA=$?
wait "$PB"; EB=$?
END=$(date +%s)

echo "=== EXIT ==="
echo "EXIT_A=$EA EXIT_B=$EB ELAPSED=$((END-START))s MAXT=$MAXT"

echo "=== SELF CLAIM ==="
echo "A_mentions_GAMMA=$(grep -c GAMMA-01 /tmp/qA.log || true)"
echo "B_mentions_DELTA=$(grep -c DELTA-01 /tmp/qB.log || true)"
echo "A_uses_Write=$(grep -c 'Write' /tmp/qA.log || true)"
echo "B_uses_Write=$(grep -c 'Write' /tmp/qB.log || true)"
if grep -q "Max turns" /tmp/qA.log; then echo "A_HIT_MAXTURNS=YES"; else echo "A_HIT_MAXTURNS=NO"; fi
if grep -q "Max turns" /tmp/qB.log; then echo "B_HIT_MAXTURNS=YES"; else echo "B_HIT_MAXTURNS=NO"; fi

echo "=== FILE ==="
cat -n notes/concurrency-probe.md
echo "LINES=$(wc -l < notes/concurrency-probe.md | tr -d ' ')"

echo "=== TAIL A ==="
tail -c 400 /tmp/qA.log 2>/dev/null
echo
echo "=== TAIL B ==="
tail -c 400 /tmp/qB.log 2>/dev/null
echo
