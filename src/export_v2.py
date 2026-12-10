"""对账脚本 v2：把按店铺汇总的 CSV 转成 Markdown 简报。"""
from __future__ import annotations

import csv
import logging
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import TypedDict

MONEY = Decimal("0.01")

logger = logging.getLogger("recon")


class Total(TypedDict):
    gmv: Decimal
    orders: int
    refund: int


def setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="[%(name)s] %(message)s")


def parse_money(raw: str) -> Decimal | None:
    try:
        return Decimal(raw.strip())
    except Exception:
        return None


def load_summary(path: Path) -> Total:
    total: Total = {"gmv": Decimal("0"), "orders": 0, "refund": 0}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for idx, row in enumerate(csv.DictReader(f), start=2):
            gmv = parse_money(row.get("gmv") or "")
            if gmv is None:
                logger.warning("跳过第 %d 行 - GMV 非法", idx)
                continue
            total["gmv"] += gmv
            total["orders"] += int(row["order_count"])
            total["refund"] += int(row["refund_count"])
    return total


def render(total: Total) -> str:
    gmv = total["gmv"].quantize(MONEY, ROUND_HALF_UP)
    return "\n".join(
        [
            "# 对账简报",
            "",
            f"- 总 GMV：{gmv}",
            f"- 总单量：{total['orders']}",
            f"- 退款单量：{total['refund']}",
            "",
        ]
    )


def main(argv: list[str]) -> int:
    setup_logging()
    src = Path(argv[1]) if len(argv) > 1 else Path("out/recon_v1.csv")
    dst = Path(argv[2]) if len(argv) > 2 else Path("out/brief.md")
    if not src.exists():
        logger.error("文件不存在 - %s", src)
        return 2
    total = load_summary(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", encoding="utf-8", newline="") as f:
        f.write(render(total))
    logger.info("完成 - 简报写出到 %s", dst)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
