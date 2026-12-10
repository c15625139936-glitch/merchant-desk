#!/usr/bin/env bash
# 第 10 章 · 本地流水线（v5）：闸 0 在最前，任一红即总体红。
# v5 相对 v4：闸 1 改为「先清 __pycache__、再 python3 -B 跑」——排除陈旧字节码造成的假红/假绿。
#   机制：pyc 指纹 = 源文件 mtime(秒级) + size；等长替换（1574.90 -> 1587.90，均 7 字符）会让
#   指纹双命中，Python 复用旧字节码，于是跑的是旧代码、读数与当前源码无关。第 6 章已实证同一机制。
# 用法：cd ~/Dev/merchant-desk && bash scripts/ci/run_pipeline.sh; echo "EXIT=$?"
set -u

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
cd "${REPO}" || { echo "RED  repo: 进不去 ${REPO}"; exit 9; }

STAMP="$(date +%Y%m%d-%H%M%S)"
LOG="out/ci-${STAMP}.log"
HOUT="out/ci-headless.json"
mkdir -p out
: >"${LOG}"

RED=0
say() { printf '%s\n' "$*" | tee -a "${LOG}"; }

gate() {
  local name="$1" want="$2"; shift 2
  say "--- [${name}] ---"
  "$@" >>"${LOG}" 2>&1
  local ec=$?
  if [ "${ec}" -ne "${want}" ]; then
    say "RED   ${name} (exit=${ec}, 期望 ${want})"; RED=1
  else
    say "GREEN ${name} (exit=${ec})"
  fi
}

say "===== 流水线开始 $(date '+%F %T') ====="
say "repo=${REPO}  log=${LOG}"

# 闸 0：git 跟踪的业务文件必须无改动 —— 必须最先跑。
DIRTY="$(git status --porcelain -- src tests scripts spec-numbers.md 2>/dev/null)"
if [ -n "${DIRTY}" ]; then
  say "--- [clean] ---"
  say "RED   clean:git 跟踪的业务文件有未提交改动，后续读数一律不可信"
  printf '%s\n' "${DIRTY}" | tee -a "${LOG}"
  say "===== 中止（先复原工作区）====="
  exit 1
fi
say "GREEN clean:git 跟踪的业务文件无改动（范围声明：out/ 产物被 .gitignore:1 忽略、不在本闸覆盖内，由闸 2 与闸 2b 校验）"

# 闸 1：单元测试（先清缓存、且不写缓存）
rm -rf tests/__pycache__
gate tests 0 python3 -B -m unittest discover -s tests -q

# 闸 1b：测试数必须真的跑起来（防空转假绿）
RAN="$(grep -oE 'Ran [0-9]+ tests' "${LOG}" | tail -1 | grep -oE '[0-9]+')"
if [ "${RAN:-0}" -eq 14 ]; then
  say "GREEN tests:数量 Ran ${RAN} tests"
else
  say "RED   tests:数量 期望 Ran 14 tests，实得 '${RAN:-空}'"
  RED=1
fi

# 闸 2：24 项逐行比对（六店 × 4 字段）
gate brief 0 python3 scripts/compare_brief.py

# 闸 2b：汇总三行 vs 六店求和（堵 24 项盲区）
gate totals 0 python3 scripts/ci/check_totals.py

# 闸 3：headless 三参数（-p / -y / --output-format json）
say "--- [headless] ---"
codebuddy -p "只回答一个词：能不能看到名为 code-reviewer 的子代理？能回答 YES。" \
  --output-format json -y --max-turns 6 >"${HOUT}" 2>&1
HEC=$?
if [ "${HEC}" -ne 0 ]; then
  say "RED   headless (exit=${HEC})"; RED=1
else
  say "GREEN headless (exit=0)"
fi

# 闸 4：假绿防线 —— 退出码 0 但任务没做完
if grep -Eq "Max turns|max_turns_exceeded|is_error\": *true|Interrupted" "${HOUT}"; then
  say "RED   headless:内容 输出里有'没做完'痕迹（退出码却是 0）"; RED=1
else
  say "GREEN headless:内容 无'没做完'痕迹"
fi

# 闸 5：内容断言 —— 必须真的答出 YES
if grep -Eq "\"result\": *\"YES\"" "${HOUT}"; then
  say "GREEN headless:断言 result=YES"
else
  say "RED   headless:断言 没有 result=YES"; RED=1
fi

if [ "${RED}" -eq 0 ]; then
  say "===== ALL GREEN ====="; exit 0
else
  say "===== HAS RED (见 ${LOG}) ====="; exit 1
fi
