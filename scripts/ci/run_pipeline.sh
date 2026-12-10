#!/usr/bin/env bash
# 第 10 章 · 本地流水线：六道闸，任一红即总体红。
# 用法：cd ~/Dev/merchant-desk && bash scripts/ci/run_pipeline.sh; echo "EXIT=$?"
# 设计原则：退出码 0 不等于完成 —— 第 9 章已实证「Max turns exceeded + EXIT=0」。
set -u

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO" || { echo "RED  repo: 进不去 $REPO"; exit 9; }

STAMP="$(date +%Y%m%d-%H%M%S)"
LOG="out/ci-$STAMP.log"
HOUT="out/ci-headless.json"
mkdir -p out
: >"$LOG"

RED=0
say() { printf '%s\n' "$*" | tee -a "$LOG"; }

gate() {                      # 名字 期望退出码 命令...
  local name="$1" want="$2"; shift 2
  say "--- [$name] ---"
  "$@" >>"$LOG" 2>&1
  local ec=$?
  if [ "$ec" -ne "$want" ]; then
    say "RED   $name (exit=$ec, 期望 $want)"; RED=1
  else
    say "GREEN $name (exit=$ec)"
  fi
}

say "===== 流水线开始 $(date '+%F %T') ====="
say "repo=$REPO  log=$LOG"

# 闸 1：单元测试 14 项
gate tests 0 python3 -m unittest discover -s tests -q

# 闸 2：24 项逐行比对（口径 vs 产物）
gate brief 0 python3 scripts/compare_brief.py

# 闸 3：headless 三参数（-p / -y / --output-format json）
say "--- [headless] ---"
codebuddy -p "只回答一个词：能不能看到名为 code-reviewer 的子代理？能回答 YES。" \
  --output-format json -y --max-turns 6 >"$HOUT" 2>&1
HEC=$?
if [ "$HEC" -ne 0 ]; then
  say "RED   headless (exit=$HEC)"; RED=1
else
  say "GREEN headless (exit=0)"
fi

# 闸 4：假绿防线 —— 退出码 0 但任务没做完
if grep -Eq "Max turns|max_turns_exceeded|is_error\": *true|Interrupted" "$HOUT"; then
  say "RED   headless:内容 输出里有'没做完'痕迹（退出码却是 0）"; RED=1
else
  say "GREEN headless:内容 无'没做完'痕迹"
fi

# 闸 5：内容断言 —— 必须真的答出 YES
if grep -Eq "\"result\": *\"YES\"" "$HOUT"; then
  say "GREEN headless:断言 result=YES"
else
  say "RED   headless:断言 没有 result=YES"; RED=1
fi

# 闸 6：仓库洁净 —— CI 跑的必须是被提交的东西
DIRTY="$(git status --porcelain -- src tests scripts spec-numbers.md out/brief-ch05.md 2>/dev/null)"
if [ -n "$DIRTY" ]; then
  say "RED   clean:业务文件有未提交改动"; printf '%s\n' "$DIRTY" | tee -a "$LOG"; RED=1
else
  say "GREEN clean:业务文件无未提交改动"
fi

if [ "$RED" -eq 0 ]; then
  say "===== ALL GREEN ====="; exit 0
else
  say "===== HAS RED (见 $LOG) ====="; exit 1
fi
