#!/usr/bin/env python3
"""test_render_wjx_text.py - 校验问卷星文本导入文件与 schema 不漂移，且格式符合官方示例。"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import render_wjx_text as rw  # noqa: E402

Q_LINE = re.compile(r"^(\d+)、")
OPT_LINE = re.compile(r"^[A-Z]\.[^ ]")


class TestRender(unittest.TestCase):
    def setUp(self):
        self.doc = rw.load_schema()
        self.text = rw.render(self.doc)
        self.lines = self.text.splitlines()

    def test_title_is_first_line(self):
        self.assertEqual(self.lines[0], self.doc["title"])

    def test_all_questions_present_in_order(self):
        seen = [int(m.group(1)) for m in (Q_LINE.match(l) for l in self.lines) if m]
        nums = [q["order"] for q in sorted(self.doc["questions"], key=lambda x: x["order"])]
        self.assertEqual(seen, nums)

    def test_type_tags(self):
        self.assertIn("[多选题]", self.text)
        self.assertIn("[量表题]", self.text)
        self.assertIn("[填空题]", self.text)

    def test_option_prefix_matches_schema_labels(self):
        """每题选项行必须是 A./B./C. 前缀，且逐条等于 schema 里的 label（不被斜杠空格拆开）。"""
        qs = {q["order"]: q for q in self.doc["questions"]}
        cur = None
        got = {}
        for line in self.lines:
            m = Q_LINE.match(line)
            if m:
                cur = int(m.group(1))
                got[cur] = []
                continue
            if cur is None or not line.strip():
                continue
            if OPT_LINE.match(line):
                got[cur].append(line[2:])
        for order, q in qs.items():
            want = [o["label"] for o in (q.get("options") or [])]
            self.assertEqual(got.get(order, []), want, "Q%d 选项行与 schema 不一致" % order)

    def test_option_labels_keep_inner_slash(self):
        """回归：旧版无前缀格式下「信息技术 / 互联网」被拆成三行，这里断言它仍是单个选项。"""
        self.assertIn("B.信息技术 / 互联网", self.lines)
        self.assertNotIn("/", [l.strip() for l in self.lines])

    def test_scale_options_are_lettered(self):
        idx = self.lines.index([l for l in self.lines if l.startswith("15、")][0])
        self.assertEqual(self.lines[idx + 1], "A.0")
        self.assertEqual(self.lines[idx + 11], "K.10")

    def test_text_question_has_no_options(self):
        for q in self.doc["questions"]:
            if q["type"] == "text":
                start = self.lines.index([l for l in self.lines if l.startswith("%d、" % q["order"])][0])
                self.assertEqual(self.lines[start + 1], "____")

    def test_committed_file_matches_render(self):
        with open(os.path.join(ROOT, "survey", "item_bank_wjx.txt"), "r", encoding="utf-8") as f:
            cur = f.read()
        self.assertEqual(cur, self.text, "survey/item_bank_wjx.txt 已过期，请运行 python tools/render_wjx_text.py")


if __name__ == "__main__":
    unittest.main()
