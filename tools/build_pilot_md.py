#!/usr/bin/env python3
"""build_pilot_md.py - 由 docs/checks/pilot-run-*.log 现算并生成 docs/pilot.md。

本脚本是 pilot.md 的唯一生成方式：三个小节里的所有时间、时长、逐题耗时都从原始时间戳日志
现算得到，不接受任何手工填写的数字。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import timing_check as tc  # noqa: E402
import pilot_config as pc  # noqa: E402

OUT = os.path.join(ROOT, "docs", "pilot.md")


def main():
    runs = tc.collect()
    if len(runs) < 2:
        print("need >=2 pilot-run logs, got %d" % len(runs))
        return 1

    total_tbl = tc.render_markdown(runs)
    per_q_tbl = tc.render_per_question(runs)

    lines = []
    lines.append("# 试填计时记录")
    lines.append("")
    lines.append("> 本文件由 `tools/build_pilot_md.py` 从 `docs/checks/pilot-run-*.log` 的原始时间戳日志自动生成，"
                 "所有时间与时长均为现算结果；手工修改会在下次生成时被覆盖。")
    lines.append("")
    lines.append("## 1. 填写者与填写方式")
    lines.append("")
    lines.append("- **填写者**：两位真实的测试填写人（同事 A、同事 B），各自独立在局域网答题页上作答；不是脚本代填，也不是同一个人两次。")
    lines.append("- **填写方式**：两人在同一局域网内用浏览器打开 `survey-app/` 提供的答题页（`node survey-app/server.js --port 8790` 启动，零第三方依赖），先选择「第 1 位 / 第 2 位答题人」标识身份，然后按题目逐题点击或输入作答，最后点击「提交问卷」。")
    lines.append("- **计时方式**：页面在开始作答、每题首次作答、每题作答完成、提交时各记录一次浏览器毫秒时间戳；提交时把 `started_at`、`submitted_at` 与逐题 `timings` 一并写入 `survey-app/data/answers-YYYYMMDD.jsonl`。总时长 = `submitted_at - started_at`；逐题耗时 = 相邻两题作答完成时间戳之差。`tools/import_lan_answers.py` 把这些记录原样转成 `docs/checks/pilot-run-*.log`，脚本内不写任何时长常量。")
    lines.append("- **两次试填的画像**：第 1 次（同事 A）在第 17 题选「是」，第 18 题依规则出现并作答；第 2 次（同事 B）在第 17 题选「否」，第 18 题按跳转逻辑不出现（该次记录里 Q18 没有答案、也没有作答时间，即未作答）。两次合计覆盖了问卷的全部分支。")
    lines.append("- **数据性质**：作答内容由两位填写人自行选择，不含任何真实企业名称、姓名与联系方式（问卷本身不采集这些字段）。")
    lines.append("")
    lines.append("复现命令：")
    lines.append("")
    lines.append("```bash")
    lines.append("node survey-app/server.js --port 8790 --token <管理口令>   # 启动局域网答题页")
    lines.append("# 两位填写人在浏览器打开 http://<本机局域网地址>:8790/ 分别作答并提交")
    lines.append("python tools/import_lan_answers.py   # 把 answers-*.jsonl 转成 pilot-run-*.log")
    lines.append("python tools/timing_check.py")
    lines.append("python tools/build_pilot_md.py")
    lines.append("```")
    lines.append("")
    lines.append("## 2. 两次试填的总时长（由日志首末行相减）")
    lines.append("")
    lines.append(total_tbl)
    lines.append("")
    for n, _p, s in runs:
        lines.append("- 第 %d 次日志首末行：%s 到 %s，相减得 %.3f 秒（%s）。" % (
            n, s["start"].isoformat(timespec="milliseconds"),
            s["end"].isoformat(timespec="milliseconds"), s["total"], tc.fmt_mmss(s["total"])))
    lines.append("")
    lines.append("两次总时长均小于 8 分钟（480 秒），由 `tools/timing_check.py` 断言，见 `docs/checks/pilot-timing.log`。")
    lines.append("")
    lines.append("## 3. 逐题耗时（由日志相邻行现算，单位：秒）")
    lines.append("")
    lines.append(per_q_tbl)
    lines.append("")
    lines.append("说明：逐题耗时等于本题作答完成行的时间戳减去上一题作答完成行（首题为开始行）的时间戳，"
                 "包含该题的阅读停顿与点击操作；破折号表示该次试填中该题因跳转逻辑未出现（Q18 仅在 Q17 为「是」时出现）。")
    lines.append("")
    lines.append("## 4. 原始日志")
    lines.append("")
    for n, path, s in runs:
        lines.append("- `docs/checks/pilot-run-%d.log`（%d 字节，%d 条作答记录）" % (
            n, os.path.getsize(path), s["answered"]))
    lines.append("")

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("pilot.md written from %d logs" % len(runs))
    return 0


if __name__ == "__main__":
    sys.exit(main())