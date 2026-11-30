#!/usr/bin/env python3
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from nps_calc import classify, nps  # noqa: E402


class TestClassify(unittest.TestCase):
    def test_promoter(self):
        self.assertEqual(classify(9), "promoter")
        self.assertEqual(classify(10), "promoter")

    def test_passive(self):
        self.assertEqual(classify(7), "passive")
        self.assertEqual(classify(8), "passive")

    def test_detractor(self):
        for s in (0, 3, 6):
            self.assertEqual(classify(s), "detractor")

    def test_out_of_range(self):
        for s in (-1, 11, 100):
            with self.assertRaises(ValueError):
                classify(s)

    def test_non_int(self):
        with self.assertRaises(ValueError):
            classify(9.5)
        with self.assertRaises(ValueError):
            classify(True)
        with self.assertRaises(ValueError):
            classify("9")


class TestNps(unittest.TestCase):
    def test_example_one(self):
        # 45 推荐 / 30 被动 / 25 贬损 -> NPS = 20
        scores = [10] * 45 + [8] * 30 + [5] * 25
        r = nps(scores)
        self.assertEqual(r["n"], 100)
        self.assertEqual(r["promoters"], 45)
        self.assertEqual(r["passives"], 30)
        self.assertEqual(r["detractors"], 25)
        self.assertEqual(r["promoter_pct"], 45.0)
        self.assertEqual(r["detractor_pct"], 25.0)
        self.assertEqual(r["nps"], 20.0)

    def test_example_two(self):
        # 60 推荐 / 25 被动 / 15 贬损 -> NPS = 45
        scores = [9] * 60 + [7] * 25 + [6] * 15
        r = nps(scores)
        self.assertEqual(r["n"], 100)
        self.assertEqual(r["nps"], 45.0)

    def test_example_three_negative(self):
        # 10 推荐 / 15 被动 / 25 贬损 -> NPS = -30
        scores = [10] * 10 + [8] * 15 + [2] * 25
        r = nps(scores)
        self.assertEqual(r["n"], 50)
        self.assertEqual(r["nps"], -30.0)

    def test_all_promoters(self):
        r = nps([9, 10, 10, 9])
        self.assertEqual(r["nps"], 100.0)

    def test_all_detractors(self):
        r = nps([0, 3, 6, 1])
        self.assertEqual(r["nps"], -100.0)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            nps([])


if __name__ == "__main__":
    unittest.main()
