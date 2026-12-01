#!/usr/bin/env python3
"""render_wjx_text.py - 由 survey/schema.json 生成问卷星「从文本创建问卷」可直接粘贴的纯文本。

格式依据问卷星帮助中心《从文本创建问卷》: 首行为问卷标题；单选题默认无需题型标识；
多选题标 [多选题]，填空题标 [填空题]，量表题标 [量表题]；选项每行一个、不写序号前缀；
题目之间用空行分隔。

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


def load_schema(path=None):
    with open(path or SCHEMA, "r", encoding="utf-8") as f:
        return json.load(f)


def question_line(q):
    if q["type"] not in TYPE_TAG:
        raise ValueError("unsupported type: %s (%s)" % (q["type"], q["id"]))
    return "%d.%s%s" % (q["order"], q["text"], TYPE_TAG[q["type"]])


def render(doc):
    out = [doc["title"], ""]
    out.append(doc["intro"] + " [段落说明]")
    out.append("")
    for q in sorted(doc["questions"], key=lambda x: x["order"]):
        out.append(question_line(q))
        for opt in (q.get("options") or []):
            out.append(opt["label"])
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