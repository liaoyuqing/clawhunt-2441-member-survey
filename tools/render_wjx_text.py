#!/usr/bin/env python3
"""render_wjx_text.py - 由 survey/schema.json 生成问卷星「从文本创建问卷」可直接粘贴的纯文本。

格式依据问卷星官方图文示例（用户提供的导入截图）与帮助中心《题型说明》catid=12：
  首行为问卷标题；
  每题以「1、题干」开头，同一行末尾可写题型标记：
    单选题不给标记（默认）；多选题 -> [多选题]；填空题 -> [填空题]；
    量表题 -> [量表题]（导入后按 5 级 / 11 级量表识别）；段落说明 -> [段落说明]；
  选项每行一个，写成「A.选项文本」「B.选项文本」；字母点号前缀是问卷星切分选项的锚点，
  选项内部出现的斜杠、空格、加号都不会再把一个选项拆成多行（这是旧版无前缀格式的翻车原因）；
  填空题不给选项，留一行空下划线；
  题目之间空一行。

用法: python tools/render_wjx_text.py [--check]
  --check 只比对现有文件与重新生成的结果是否一致，不写盘。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCHEMA = os.path.join(ROOT, "survey", "schema.json")
OUT = os.path.join(ROOT, "survey", "item_bank_wjx.txt")

TYPE_TAG = {
    "single": "",
    "multi": " [多选题]",
    "scale": " [量表题]",
    "text": " [填空题]",
}

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def load_schema(path=None):
    with open(path or SCHEMA, "r", encoding="utf-8") as f:
        return json.load(f)


def option_prefix(idx):
    """0 -> A, 25 -> Z, 26 -> AA（问卷星接受单字母；超过 26 个选项时退化为两位字母）。"""
    if idx < len(LETTERS):
        return LETTERS[idx]
    return LETTERS[idx // len(LETTERS) - 1] + LETTERS[idx % len(LETTERS)]


def question_line(q):
    if q["type"] not in TYPE_TAG:
        raise ValueError("unsupported type: %s (%s)" % (q["type"], q["id"]))
    return "%d、%s%s" % (q["order"], q["text"], TYPE_TAG[q["type"]])


def render(doc):
    out = [doc["title"], ""]
    out.append(doc["intro"] + " [段落说明]")
    out.append("")
    for q in sorted(doc["questions"], key=lambda x: x["order"]):
        out.append(question_line(q))
        for i, opt in enumerate(q.get("options") or []):
            out.append("%s.%s" % (option_prefix(i), opt["label"]))
        if q["type"] == "text":
            out.append("____")
        out.append("")
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args(argv)
    text = render(load_schema())
    if args.check:
        try:
            with open(args.out, "r", encoding="utf-8") as f:
                cur = f.read()
        except FileNotFoundError:
            print("MISSING: %s" % args.out)
            return 1
        if cur == text:
            print("WJX_TEXT: OK")
            return 0
        print("WJX_TEXT: DRIFT")
        return 1
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("WROTE: %s (%d bytes)" % (args.out, len(text.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
