"""对账脚本 v1：按店铺汇总订单并生成 Markdown 简报。"""
from __future__ import annotations

import csv
import logging
import sys
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import TypedDict

DEFAULT_SOURCE = Path("data/orders.csv")
WINDOW_START = datetime(2026, 11, 1, 0, 0, 0)
WINDOW_END = datetime(2026, 11, 30, 23, 59, 59)
CALIBER_VERSION = "v1.1"
HEADER = ["shop_id", "order_count", "gmv", "avg_order_value", "refund_count"]
MONEY = Decimal("0.01")
VALID_STATUS = {"paid", "shipped", "completed", "refunded"}

logger = logging.getLogger("recon")


class OrderRow(TypedDict):
    shop_id: str
    order_id: str
    ts: datetime
    status: str
    amount: Decimal


class ShopStat(TypedDict):
    shop_id: str
    count: int
    gmv: Decimal
    refund: int


class SkipStats(TypedDict):
    total: int
    reasons: dict[str, int]


def setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="[%(name)s] %(message)s")


def parse_money(raw: str) -> Decimal | None:
    try:
        return Decimal(raw.strip())
    except Exception:
        return None


def load_rows(path: Path, start: datetime, end: datetime) -> tuple[list[OrderRow], SkipStats]:
    rows: list[OrderRow] = []
    skips: SkipStats = {"total": 0, "reasons": {}}
    seen: dict[str, OrderRow] = {}
    seen_idx: dict[str, int] = {}

    def skip(idx: int, reason: str) -> None:
        logger.warning("跳过第 %d 行 - %s", idx, reason)
        skips["total"] += 1
        skips["reasons"][reason] = skips["reasons"].get(reason, 0) + 1

    with path.open(encoding="utf-8-sig", newline="") as f:
        for idx, row in enumerate(csv.DictReader(f), start=2):
            status = (row.get("status") or "").strip()
            if status not in VALID_STATUS:
                skip(idx, "状态非法")
                continue
            try:
                ts = datetime.strptime(row["order_time"], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                skip(idx, "时间格式非法")
                continue
            if not (start <= ts <= end):
                continue
            unit = parse_money(row.get("unit_price") or "")
            if unit is None or unit <= 0:
                skip(idx, "单价非法")
                continue
            try:
                qty = int(row.get("qty") or 0)
            except ValueError:
                qty = 0
            if qty <= 0:
                skip(idx, "数量非法")
                continue
            key = row["order_id"]
            item: OrderRow = {
                "shop_id": row["shop_id"],
                "order_id": key,
                "ts": ts,
                "status": status,
                "amount": unit * qty,
            }
            prev = seen.get(key)
            if prev is None or (ts, idx) >= (prev["ts"], seen_idx[key]):
                seen[key] = item
                seen_idx[key] = idx
    return list(seen.values()), skips


def summarize(rows: list[OrderRow]) -> list[ShopStat]:
    shops: dict[str, ShopStat] = {}
    for r in rows:
        s = shops.setdefault(
            r["shop_id"], {"shop_id": r["shop_id"], "count": 0, "gmv": Decimal("0"), "refund": 0}
        )
        if r["status"] == "refunded":
            s["refund"] += 1
        else:
            s["count"] += 1
            s["gmv"] += r["amount"]
    return sorted(shops.values(), key=lambda s: (-s["gmv"], s["shop_id"]))


def avg_value(s: ShopStat) -> Decimal:
    if s["count"] == 0:
        return Decimal("0.00")
    return (s["gmv"] / s["count"]).quantize(MONEY, ROUND_HALF_UP)


def render_brief(src: Path, shops: list[ShopStat], skips: SkipStats) -> str:
    total_gmv = sum((s["gmv"] for s in shops), Decimal("0")).quantize(MONEY, ROUND_HALF_UP)
    total_orders = sum(s["count"] for s in shops)
    total_refunds = sum(s["refund"] for s in shops)
    lines: list[str] = [
        "# 月度对账简报",
        "",
        "- 数据源：%s" % src,
        "- 口径版本：%s" % CALIBER_VERSION,
        "",
        "## 整体指标",
        "",
        "- 总 GMV：%s" % total_gmv,
        "- 总单量：%d" % total_orders,
        "- 退款单量：%d" % total_refunds,
        "",
        "## 头部店铺",
        "",
    ]
    if shops:
        top = shops[0]
        lines.append("- %s：客单价 %s" % (top["shop_id"], avg_value(top)))
    else:
        lines.append("- 本期无有效店铺")
    lines += ["", "## 各店明细", ""]
    for s in shops:
        lines.append(
            "- %s：GMV %s，单量 %d，退款单量 %d，客单价 %s"
            % (
                s["shop_id"],
                s["gmv"].quantize(MONEY, ROUND_HALF_UP),
                s["count"],
                s["refund"],
                avg_value(s),
            )
        )
    lines += ["", "## 跳过行交代", ""]
    if skips["total"] == 0:
        lines.append("- 本次无跳过行")
    else:
        lines.append("- 跳过行数：%d" % skips["total"])
        for reason, count in skips["reasons"].items():
            lines.append("- %s：%d" % (reason, count))
    return "\n".join(lines) + "\n"


def render_csv_rows(shops: list[ShopStat]) -> list[list[str]]:
    out: list[list[str]] = []
    for s in shops:
        out.append(
            [
                s["shop_id"],
                str(s["count"]),
                str(s["gmv"].quantize(MONEY, ROUND_HALF_UP)),
                str(avg_value(s)),
                str(s["refund"]),
            ]
        )
    return out


def main(argv: list[str]) -> int:
    setup_logging()
    if len(argv) < 3:
        logger.error("用法 - python recon_v1.py <csv> <输出文件>")
        return 2
    src = Path(argv[1])
    dst = Path(argv[2])
    if not src.exists():
        logger.error("文件不存在 - %s", src)
        return 2
    rows, skips = load_rows(src, WINDOW_START, WINDOW_END)
    shops = summarize(rows)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", encoding="utf-8", newline="") as f:
        if dst.suffix == ".md":
            f.write(render_brief(src, shops, skips))
        else:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(HEADER)
            w.writerows(render_csv_rows(shops))
    logger.info("完成 - %d 家店写出到 %s", len(shops), dst)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
