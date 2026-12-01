#!/usr/bin/env python3
"""test_render_wjx_text.py - 校验问卷星文本导入文件与 schema 不漂移。"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import render_wjx_text as rw  # noqa: E402

Q_LINE = re.compile(r"^(\d+)\.")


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

    def test_options_carry_no_value_prefix(self):
        # 旧版文件把选项写成 "manufacturing. 制造业"，问卷星会把它当选项文本；新版只留标签
        for line in self.lines:
            self.assertIsNone(re.match(r"^[a-z_0-9]+\.[ ]", line),
                              "选项行不应带 value 前缀: " + line)

    def test_committed_file_matches_render(self):
        with open(os.path.join(ROOT, "survey", "item_bank_wjx.txt"), "r", encoding="utf-8") as f:
            cur = f.read()
        self.assertEqual(cur, self.text, "survey/item_bank_wjx.txt 已过期，请运行 python tools/render_wjx_text.py")


if __name__ == "__main__":
    unittest.main()
