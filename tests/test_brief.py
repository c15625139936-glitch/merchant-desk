"""月度对账简报生成器测试骨架。"""
from __future__ import annotations

import unittest


class BriefTests(unittest.TestCase):
    def test_normal_summary(self) -> None:
        pass

    def test_refund_excluded(self) -> None:
        pass

    def test_dirty_rows_skipped(self) -> None:
        pass

    def test_source_missing(self) -> None:
        pass


if __name__ == "__main__":
    unittest.main()
