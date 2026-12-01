#!/usr/bin/env python3
"""test_timing_check.py - 校验计时解析器本身：只认日志时间戳，不认写好的时长。"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import timing_check as tc  # noqa: E402


def write_log(path, lines):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


class TestParse(unittest.TestCase):
    def test_total_comes_from_first_and_last_timestamp(self):
        rows = [
            "2026-12-01T10:00:00.000+08:00\tRUN\tstart\trel=0s",
            "2026-12-01T10:00:30.000+08:00\tQ01\tanswered\trel=30s\tkind=single\toption=a",
            "2026-12-01T10:01:30.000+08:00\tQ02\tanswered\trel=90s\tkind=scale\toption=4",
            "2026-12-01T10:02:00.000+08:00\tEND\tfinished\trel=120s",
        ]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "pilot-run-1.log")
            write_log(p, rows)
            s = tc.summarize(tc.parse_log(p))
        self.assertAlmostEqual(s["total"], 120.0, places=3)
        self.assertEqual(s["answered"], 2)
        # 逐题耗时 = 相邻行相减
        self.assertAlmostEqual(s["per_q"][0][1], 30.0, places=3)
        self.assertAlmostEqual(s["per_q"][1][1], 60.0, places=3)

    def test_written_duration_in_text_is_ignored(self):
        # 日志里若混入一句手写的 duration，解析器不应采信它，只按时间戳算
        rows = [
            "2026-12-01T10:00:00.000+08:00\tRUN\tstart\trel=0s\tduration=00:01",
            "2026-12-01T10:05:00.000+08:00\tEND\tfinished\trel=300s",
        ]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "pilot-run-9.log")
            write_log(p, rows)
            s = tc.summarize(tc.parse_log(p))
        self.assertAlmostEqual(s["total"], 300.0, places=3)

    def test_missing_markers_is_an_error(self):
        rows = ["2026-12-01T10:00:00.000+08:00\tQ01\tanswered\trel=0s"]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "pilot-run-3.log")
            write_log(p, rows)
            with self.assertRaises(ValueError):
                tc.summarize(tc.parse_log(p))


class TestRepoSideEffects(unittest.TestCase):
    def test_both_logs_under_eight_minutes(self):
        runs = tc.collect()
        self.assertGreaterEqual(len(runs), 2)
        for n, path, s in runs:
            self.assertLess(s["total"], tc.LIMIT_SEC,
                            "run %d took %.1fs, over the 8 minute limit (%s)" % (n, s["total"], path))


if __name__ == "__main__":
    unittest.main()
