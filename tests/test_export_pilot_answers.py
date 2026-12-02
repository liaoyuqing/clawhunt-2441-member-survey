#!/usr/bin/env python3
"""test_export_pilot_answers.py - 校验导出脚本：时长只由时间戳现算，不写死常量。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import export_pilot_answers as ep  # noqa: E402


def base_rec(**kw):
    rec = {
        "submission_id": "test-1",
        "taker_id": "pilot-1",
        "taker_note": "测试人",
        "started_at": "2026-12-02T14:34:45.162Z",
        "submitted_at": "2026-12-02T14:36:49.173Z",
        "duration_seconds": 999,
        "answers": {"Q01": "a", "Q02": "b", "Q17": "yes", "Q18": "x", "Q30": "no"},
        "timings": {},
        "client": {"ua": "ua", "ip": "<redacted>"},
    }
    rec.update(kw)
    return rec


QIDS = ["Q01", "Q02", "Q17", "Q18", "Q28", "Q30"]
REQUIRED = {"Q01", "Q02", "Q17", "Q18", "Q30"}


class TestSummarize(unittest.TestCase):
    def test_total_comes_from_timestamps_and_ignores_recorded_value(self):
        rec = base_rec(timings={"Q01": {"answered_ms": 1796222087432},
                                      "Q02": {"answered_ms": 1796222089886}})
        s = ep.summarize(rec, QIDS, REQUIRED)
        self.assertAlmostEqual(s["total"], 124.011, places=3)
        self.assertNotEqual(s["total"], 999.0)
        self.assertEqual(s["recorded_duration"], 999)

    def test_per_question_seconds_are_adjacent_differences(self):
        start_ms = 1796222085162
        rec = base_rec(timings={"Q01": {"answered_ms": start_ms + 2270},
                                      "Q02": {"answered_ms": start_ms + 4720}})
        s = ep.summarize(rec, QIDS, REQUIRED)
        self.assertAlmostEqual(s["per_q"]["Q01"], 2.27, places=3)
        self.assertAlmostEqual(s["per_q"]["Q02"], 2.45, places=3)

    def test_per_question_follows_answer_order_not_question_order(self):
        start_ms = int(ep.parse_ts("2026-12-02T14:34:45.162Z").timestamp() * 1000)
        # 浏览器里后答的题在题目顺序上排在前面，逐题耗时仍须按作答先后相减
        rec = base_rec(timings={"Q02": {"answered_ms": start_ms + 10000},
                                "Q01": {"answered_ms": start_ms + 20000}})
        s = ep.summarize(rec, QIDS, REQUIRED)
        self.assertAlmostEqual(s["per_q"]["Q02"], 10.0, places=3)
        self.assertAlmostEqual(s["per_q"]["Q01"], 10.0, places=3)

    def test_q17_not_yes_marks_q18_as_jump_skipped(self):
        rec = base_rec(answers={"Q01": "a", "Q02": "b", "Q17": "no", "Q30": "no"},
                        timings={"Q01": {"answered_ms": 1}, "Q02": {"answered_ms": 2},
                                 "Q17": {"answered_ms": 3}})
        s = ep.summarize(rec, QIDS, REQUIRED)
        self.assertEqual(s["skipped_jump"], ["Q18"])
        self.assertEqual(s["missing_required"], [])

    def test_optional_unanswered_is_listed_separately(self):
        rec = base_rec(timings={"Q01": {"answered_ms": 1}, "Q02": {"answered_ms": 2},
                                 "Q17": {"answered_ms": 3}, "Q18": {"answered_ms": 4},
                                 "Q30": {"answered_ms": 5}})
        s = ep.summarize(rec, QIDS, REQUIRED)
        self.assertEqual(s["skipped_optional"], ["Q28"])
        self.assertEqual(s["missing_required"], [])

    def test_required_unanswered_is_reported(self):
        rec = base_rec(answers={"Q01": "a", "Q02": "b", "Q17": "yes", "Q18": "x"},
                        timings={"Q01": {"answered_ms": 1}, "Q02": {"answered_ms": 2},
                                 "Q17": {"answered_ms": 3}, "Q18": {"answered_ms": 4}})
        s = ep.summarize(rec, QIDS, REQUIRED)
        self.assertEqual(s["missing_required"], ["Q30"])


class TestRender(unittest.TestCase):
    def test_csv_contains_computed_total(self):
        rec = base_rec(timings={"Q01": {"answered_ms": 1796222087432},
                                      "Q02": {"answered_ms": 1796222089886}})
        s = ep.summarize(rec, QIDS, REQUIRED)
        text = ep.render_csv([s], QIDS)
        self.assertIn("124.011", text)
        self.assertIn("pilot-1", text)
        self.assertIn("Q01_answer", text)
        self.assertIn("Q01_sec", text)

    def test_md_contains_verdict(self):
        rec = base_rec(timings={"Q01": {"answered_ms": 1796222087432},
                                      "Q02": {"answered_ms": 1796222089886}})
        s = ep.summarize(rec, QIDS, REQUIRED)
        text = ep.render_md([s])
        self.assertIn("02:04", text)
        self.assertIn("是", text)


class TestRepoData(unittest.TestCase):
    def test_repo_pilot_records_are_two_and_under_limit(self):
        recs = ep.load_records(ep.SRC)
        self.assertEqual(len(recs), 2)
        schema = ep.load_schema()
        qids = [q["id"] for q in schema["questions"]]
        required = {q["id"] for q in schema["questions"] if q.get("required")}
        for rec in recs:
            s = ep.summarize(rec, qids, required)
            self.assertLessEqual(s["total"], ep.LIMIT_SEC)
            self.assertEqual(s["missing_required"], [])
        for rec in recs:
            self.assertEqual(rec["client"]["ip"], "<redacted>")


if __name__ == "__main__":
    unittest.main()
