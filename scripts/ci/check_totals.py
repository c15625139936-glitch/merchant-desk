#!/usr/bin/env python3
"""闸 2b：brief 的汇总三行必须等于「六店行解析值的求和」。

自洽校验，不重算业务口径：只用闸 2 已经解析出来的六店数据做加总对照。
堵的是今天确认的盲区 —— compare_brief.py 只比 6 店 × 4 字段（24 项），
不看「总 GMV / 总单量 / 退款单量」三行，于是把总 GMV 写成 1587.90 它仍判 0 差异。

用法：python3 scripts/ci/check_totals.py；退出码 0 自洽 / 1 不一致或解析失败。
"""
import re
import sys
from decimal import Decimal, ROUND_HALF_UP

BRIEF = "out/brief-ch05.md"
SHOP = re.compile(r"- (S\d+)：GMV ([\d.]+)，单量 (\d+)，退款单量 (\d+)，客单价 ([\d.]+)")
T_GMV = re.compile(r"- 总 GMV：([\d.]+)")
T_CNT = re.compile(r"- 总单量：(\d+)")
T_REF = re.compile(r"- 退款单量：(\d+)")


def main():
    try:
        text = open(BRIEF, encoding="utf-8").read()
    except OSError as exc:
        print(f"FAIL 读不到 {BRIEF}: {exc}")
        return 1

    shops = SHOP.findall(text)
    found = {"总 GMV": T_GMV.search(text), "总单量": T_CNT.search(text), "退款单量": T_REF.search(text)}
    missing = [k for k, v in found.items() if v is None]

    if len(shops) != 6 or missing:
        print(f"FAIL 解析失败：门店行 {len(shops)} 条（应 6 条）、缺失 {missing}")
        return 1

    exp_gmv = sum(Decimal(s[1]) for s in shops).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    exp_cnt = sum(int(s[2]) for s in shops)
    exp_ref = sum(int(s[3]) for s in shops)

    rows = [
        ("总 GMV", found["总 GMV"].group(1), str(exp_gmv)),
        ("总单量", found["总单量"].group(1), str(exp_cnt)),
        ("退款单量", found["退款单量"].group(1), str(exp_ref)),
    ]
    bad = 0
    for name, got, exp in rows:
        ok = got == exp
        print(f"{'✓' if ok else '✗'} {name}  brief={got}  六店求和={exp}")
        bad += 0 if ok else 1

    print(f"自洽项 = {len(rows)}，不一致 = {bad}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
