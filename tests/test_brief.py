"""月度对账简报生成器测试。"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from src.recon_v1 import (
    WINDOW_END,
    WINDOW_START,
    load_rows,
    render_brief,
    render_csv_rows,
    summarize,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "src" / "recon_v1.py"
SOURCE = Path("data/orders.csv")


def csv_rows(path: Path) -> list[str]:
    rows, _ = load_rows(path, WINDOW_START, WINDOW_END)
    return [",".join(r) for r in render_csv_rows(summarize(rows))]


class BriefTests(unittest.TestCase):
    def test_normal_summary(self) -> None:
        rows, skips = load_rows(SOURCE, WINDOW_START, WINDOW_END)
        lines = [",".join(r) for r in render_csv_rows(summarize(rows))]
        self.assertEqual(skips["total"], 0)
        self.assertEqual(
            lines,
            [
                "S1006,5,418.00,83.60,0",
                "S1004,4,415.00,103.75,1",
                "S1005,3,273.20,91.07,1",
                "S1003,3,220.00,73.33,1",
                "S1001,3,139.40,46.47,0",
                "S1002,2,109.30,54.65,1",
            ],
        )

    def test_refund_excluded(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "in.csv"
            p.write_text(
                "order_id,shop_id,order_time,status,sku,qty,unit_price\n"
                "R1,S9001,2026-11-05 10:00:00,refunded,SKU-X,2,10.00\n"
                "P1,S9001,2026-11-06 10:00:00,paid,SKU-X,3,20.00\n",
                encoding="utf-8",
            )
            self.assertEqual(csv_rows(p), ["S9001,1,60.00,60.00,1"])

    def test_markdown_blocks(self) -> None:
        rows, skips = load_rows(SOURCE, WINDOW_START, WINDOW_END)
        text = render_brief(SOURCE, summarize(rows), skips)
        for block in [
            "# 月度对账简报",
            "## 整体指标",
            "## 头部店铺",
            "## 各店明细",
            "## 跳过行交代",
            "- 总 GMV：1574.90",
            "- 总单量：20",
            "- 退款单量：4",
        ]:
            self.assertIn(block, text)

    def test_source_and_caliber(self) -> None:
        rows, skips = load_rows(SOURCE, WINDOW_START, WINDOW_END)
        text = render_brief(SOURCE, summarize(rows), skips)
        self.assertIn("- 数据源：data/orders.csv", text)
        self.assertIn("- 口径版本：v1.1", text)

    def test_dirty_rows_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "in.csv"
            p.write_text(
                "order_id,shop_id,order_time,status,sku,qty,unit_price\n"
                "E1,S9005,2026/13/01 10:00:00,paid,SKU-X,2,19.90\n"
                "E2,S9005,2026-11-02 10:00:00,UNKNOWN,SKU-X,1,19.90\n"
                "E3,S9005,2026-11-03 10:00:00,paid,SKU-X,-2,9.90\n"
                "E4,S9005,2026-11-04 10:00:00,paid,SKU-X,1,\n"
                "E5,S9005,2026-11-05 10:00:00,paid,SKU-X,2,-9.90\n"
                "E6,S9005,2026-11-06 10:00:00,paid,SKU-X,1,30.00\n",
                encoding="utf-8",
            )
            with self.assertLogs("recon", level="WARNING") as cm:
                rows, skips = load_rows(p, WINDOW_START, WINDOW_END)
            self.assertEqual(skips["total"], 5)
            self.assertEqual(skips["reasons"]["单价非法"], 2)
            self.assertTrue(any("跳过第 6 行 - 单价非法" in m for m in cm.output))
            self.assertEqual(
                [",".join(r) for r in render_csv_rows(summarize(rows))],
                ["S9005,1,30.00,30.00,0"],
            )
            brief = render_brief(p, summarize(rows), skips)
            self.assertIn("- 跳过行数：5", brief)
            self.assertIn("- 单价非法：2", brief)

    def test_top_shop_tiebreak(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "in.csv"
            p.write_text(
                "order_id,shop_id,order_time,status,sku,qty,unit_price\n"
                "A1,S9001,2026-11-07 10:00:00,paid,SKU-X,1,50.00\n"
                "A2,S9002,2026-11-07 11:00:00,paid,SKU-X,1,50.00\n",
                encoding="utf-8",
            )
            rows, skips = load_rows(p, WINDOW_START, WINDOW_END)
            shops = summarize(rows)
            self.assertEqual([s["shop_id"] for s in shops], ["S9001", "S9002"])
            self.assertEqual([str(s["gmv"]) for s in shops], ["50.00", "50.00"])
            self.assertEqual(str(shops[0]["gmv"].quantize(Decimal("0.01"))), "50.00")
            self.assertNotEqual(shops[0]["shop_id"], "S9002")

    def test_top_shop_avg(self) -> None:
        rows, skips = load_rows(SOURCE, WINDOW_START, WINDOW_END)
        text = render_brief(SOURCE, summarize(rows), skips)
        self.assertIn("- S1006：客单价 83.60", text)
        self.assertIn("- S1004：GMV 415.00，单量 4，退款单量 1，客单价 103.75", text)

    def test_shop_details(self) -> None:
        rows, skips = load_rows(SOURCE, WINDOW_START, WINDOW_END)
        lines = [",".join(r) for r in render_csv_rows(summarize(rows))]
        self.assertEqual(len(lines), 6)
        self.assertEqual(lines[0], "S1006,5,418.00,83.60,0")
        self.assertEqual(lines[4], "S1001,3,139.40,46.47,0")
        self.assertEqual(lines[5], "S1002,2,109.30,54.65,1")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "in.csv"
            p.write_text(
                "order_id,shop_id,order_time,status,sku,qty,unit_price\n"
                "Z1,S9006,2026-11-07 10:00:00,refunded,SKU-X,1,10.00\n",
                encoding="utf-8",
            )
            self.assertEqual(csv_rows(p), ["S9006,0,0.00,0.00,1"])

    def test_duplicate_order_id(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "in.csv"
            p.write_text(
                "order_id,shop_id,order_time,status,sku,qty,unit_price\n"
                "SO202612008,S2003,2026-11-10 09:30:11,refunded,SKU-C01,1,59.00\n"
                "SO202612008,S2003,2026-11-12 09:30:11,paid,SKU-C01,1,59.00\n",
                encoding="utf-8",
            )
            self.assertEqual(csv_rows(p), ["S2003,1,59.00,59.00,0"])

    def test_source_missing(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "brief.md"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(Path(d) / "missing.csv"), str(out)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertFalse(out.exists())

    def test_self_contained(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "brief.md"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(SOURCE), str(out)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0)
            text = out.read_text(encoding="utf-8")
            self.assertIn("- 数据源：data/orders.csv", text)
            self.assertIn("- 口径版本：v1.1", text)
            self.assertIn("- 总 GMV：1574.90", text)
            self.assertIn("- S1006：GMV 418.00，单量 5，退款单量 0，客单价 83.60", text)
            self.assertIn("- 本次无跳过行", text)

    def test_csv_header_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "summary.csv"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(SOURCE), str(out)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0)
            data = out.read_bytes()
            self.assertNotEqual(data[:3], b"\xef\xbb\xbf")
            first_line = data.split(b"\n", 1)[0] + b"\n"
            self.assertEqual(
                first_line, b"shop_id,order_count,gmv,avg_order_value,refund_count\n"
            )

    def test_window_boundary(self) -> None:
        """FR-010：口径文档未定义「窗口外行是否算跳过」，此处锁定当前实现的选择——静默排除、不计脏行。"""
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "in.csv"
            p.write_text(
                "order_id,shop_id,order_time,status,sku,qty,unit_price\n"
                "W1,S9100,2026-11-01 00:00:00,paid,SKU-W,1,10.00\n"
                "W2,S9100,2026-11-30 23:59:59,paid,SKU-W,2,15.00\n"
                "W3,S9100,2026-10-31 23:59:59,paid,SKU-W,1,99.00\n"
                "W4,S9100,2026-12-01 00:00:00,paid,SKU-W,1,99.00\n",
                encoding="utf-8",
            )
            rows, skips = load_rows(p, WINDOW_START, WINDOW_END)
            self.assertEqual(skips["total"], 0)
            self.assertEqual(
                [",".join(r) for r in render_csv_rows(summarize(rows))],
                ["S9100,2,40.00,20.00,0"],
            )

    def test_rounding_half_up(self) -> None:
        """FR-011：客单价 0.125 用 ROUND_HALF_UP 得 0.13；若改用银行家舍入 ROUND_HALF_EVEN 会得 0.12，此断言用于区分两者。"""
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "in.csv"
            p.write_text(
                "order_id,shop_id,order_time,status,sku,qty,unit_price\n"
                "R1,S9101,2026-11-05 10:00:00,paid,SKU-R,1,0.20\n"
                "R2,S9101,2026-11-06 10:00:00,paid,SKU-R,1,0.05\n",
                encoding="utf-8",
            )
            self.assertEqual(csv_rows(p), ["S9101,2,0.25,0.13,0"])


if __name__ == "__main__":
    unittest.main()
