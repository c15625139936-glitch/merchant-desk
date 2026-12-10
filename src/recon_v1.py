"""对账脚本 v1：按店铺汇总订单。"""
from __future__ import annotations

import csv
import logging
import sys
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

HEADER = ["shop_id", "order_count", "gmv", "avg_order_value", "refund_count"]
MONEY = Decimal("0.01")
VALID_STATUS = {"paid", "shipped", "completed", "refunded"}

logger = logging.getLogger("recon")


def setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="[%(name)s] %(message)s")


def parse_money(raw: str) -> Decimal | None:
    try:
        return Decimal(raw.strip())
    except Exception:
        return None


def load_rows(path: Path, start: datetime, end: datetime) -> list[dict]:
    rows: list[dict] = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        for idx, row in enumerate(csv.DictReader(f), start=2):
            status = (row.get("status") or "").strip()
            if status not in VALID_STATUS:
                logger.warning("跳过第 %d 行 - 状态非法 %r", idx, status)
                continue
            try:
                ts = datetime.strptime(row["order_time"], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                logger.warning("跳过第 %d 行 - 时间格式非法", idx)
                continue
            if not (start <= ts <= end):
                continue
            unit = parse_money(row.get("unit_price") or "")
            qty = int(row.get("qty") or 0)
            if unit is None or qty <= 0:
                logger.warning("跳过第 %d 行 - 数量或单价非法", idx)
                continue
            rows.append(
                {
                    "shop_id": row["shop_id"],
                    "order_id": row["order_id"],
                    "ts": ts,
                    "status": status,
                    "amount": unit * qty,
                }
            )
    return rows


def summarize(rows: list[dict]) -> list[list[str]]:
    shops: dict[str, dict] = {}
    for r in rows:
        s = shops.setdefault(r["shop_id"], {"count": 0, "gmv": Decimal("0"), "refund": 0})
        s["refund"] += 1 if r["status"] == "refunded" else 0
        if r["status"] != "refunded":
            s["count"] += 1
            s["gmv"] += r["amount"]
    out: list[list[str]] = []
    for shop_id, s in shops.items():
        avg = (s["gmv"] / s["count"]).quantize(MONEY, ROUND_HALF_UP) if s["count"] else Decimal("0.00")
        out.append(
            [
                shop_id,
                str(s["count"]),
                str(s["gmv"].quantize(MONEY, ROUND_HALF_UP)),
                str(avg),
                str(s["refund"]),
            ]
        )
    out.sort(key=lambda r: (-Decimal(r[2]), r[0]))
    return out


def main(argv: list[str]) -> int:
    setup_logging()
    if len(argv) < 3:
        logger.error("用法 - python recon_v1.py <csv> <out.csv>")
        return 2
    src = Path(argv[1])
    dst = Path(argv[2])
    if not src.exists():
        logger.error("文件不存在 - %s", src)
        return 2
    rows = load_rows(src, datetime(2026, 11, 1), datetime(2026, 11, 30, 23, 59, 59))
    result = summarize(rows)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(result)
    logger.info("完成 - %d 家店写出到 %s", len(result), dst)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
