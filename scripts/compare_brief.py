#!/usr/bin/env python3
"""7.4 逐行比对：SQL 通道（SQLite 引擎）vs out/brief-ch05.md（Python 通道输出）。

只读、不写仓库内任何文件；退出码 0 = 六店四字段全一致，1 = 存在差异。

用法：cd <仓库根> && python3 scripts/compare_brief.py [db] [brief]
默认：database.db / out/brief-ch05.md
"""
import re
import sqlite3
import sys

SQL = """
select shop_id,
       round(sum(case when status <> 'refunded'
                     then cast(qty as integer) * cast(unit_price as real)
                     else 0 end), 2)                                      as gmv,
       count(distinct case when status <> 'refunded' then order_id end)   as orders,
       sum(case when status = 'refunded' then 1 else 0 end)                as refunds,
       round(sum(case when status <> 'refunded'
                      then cast(qty as integer) * cast(unit_price as real)
                      else 0 end)
             / nullif(count(distinct case when status <> 'refunded'
                                    then order_id end), 0), 2)             as aov
from orders
group by shop_id
order by gmv desc, shop_id asc
"""

LINE = re.compile(
    r"- (S\d+)：GMV (\d+\.\d{2})，单量 (\d+)，退款单量 (\d+)，客单价 (\d+\.\d{2})"
)


def main() -> int:
    db = sys.argv[1] if len(sys.argv) > 1 else "database.db"
    brief = sys.argv[2] if len(sys.argv) > 2 else "out/brief-ch05.md"

    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    rows = con.execute(SQL).fetchall()
    con.close()

    ref = {}
    with open(brief, encoding="utf-8") as f:
        for ln in f:
            m = LINE.search(ln)
            if m:
                ref[m.group(1)] = (m.group(2), int(m.group(3)), int(m.group(4)), m.group(5))

    bad = 0
    print(f"{'shop':<6} {'字段':<8} {'SQL':>10} {'brief':>10}  结果")
    for sid, gmv, orders, refunds, aov in rows:
        if sid not in ref:
            print(f"{sid:<6} {'—':<8} {'':>10} {'':>10}  ✗ brief 中无此店")
            bad += 1
            continue
        got = (f"{gmv:.2f}", int(orders), int(refunds), f"{aov:.2f}")
        exp = ref[sid]
        for name, g, e in zip(("GMV", "单量", "退款单量", "客单价"), got, exp):
            ok = g == e
            print(f"{sid:<6} {name:<8} {str(g):>10} {str(e):>10}  {'✓' if ok else '✗'}")
            if not ok:
                bad += 1

    for sid in sorted(set(ref) - {r[0] for r in rows}):
        print(f"{sid:<6} {'—':<8} {'':>10} {'':>10}  ✗ 仅存在于 brief")
        bad += 1

    print(f"\n差异总数 = {bad}（6 店 × 4 字段 = 24 项）")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
