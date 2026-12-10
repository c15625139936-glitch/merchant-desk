"""把对账结果 CSV 转成 Markdown 简报。"""
from __future__ import annotations

import csv
import logging
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

MONEY = Decimal("0.01")
DEFAULT_SRC = Path("out/recon_v1.csv")
DEFAULT_DST = Path("out/brief_toggle.md")

logger = logging.getLogger("export_toggle")


def setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="[%(name)s] %(message)s")


def summarize(path: Path) -> dict[str, object]:
    gmv = Decimal("0")
    order_count = 0
    refund_count = 0
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            gmv += Decimal(row["gmv"])
            order_count += int(row["order_count"])
            refund_count += int(row["refund_count"])
    return {
        "gmv": gmv.quantize(MONEY, ROUND_HALF_UP),
        "order_count": order_count,
        "refund_count": refund_count,
    }


def render(stats: dict[str, object]) -> str:
    return (
        "# 对账简报\n\n"
        f"- 总 GMV：{stats['gmv']}\n"
        f"- 总单量：{stats['order_count']}\n"
        f"- 退款单量：{stats['refund_count']}\n"
    )


def main(argv: list[str]) -> int:
    setup_logging()
    src = Path(argv[1]) if len(argv) > 1 else DEFAULT_SRC
    dst = Path(argv[2]) if len(argv) > 2 else DEFAULT_DST
    if not src.exists():
        logger.error("文件不存在 - %s", src)
        return 2
    stats = summarize(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(render(stats), encoding="utf-8")
    logger.info("完成 - 简报写出到 %s", dst)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
