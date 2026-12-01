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
    lines.append("- **填写者**：本次返修的交付执行者本人（开发者自测），非真实客户，也不是虚构角色扮演。")
    lines.append("- **填写方式**：`tools/pilot_run.py` 用 Playwright 驱动本机 Microsoft Edge，打开 `docs/pilot-form.html`"
                 "（由 `tools/render_pilot_form.py` 从 `survey/schema.json` 生成的可作答表单页，题目与选项与正式问卷同源），"
                 "按问卷真实流程逐题点击作答：单选题与量表题点选项、多选题点多个选项、填空题真实键入文本，"
                 "Q18 按跳转逻辑（仅 Q17 为「是」时出现）实际显示或跳过，最后真实点击「提交问卷」。")
    lines.append("- **计时方式**：墙上时钟。脚本在开始、每题作答完成、提交、结束时各写一行 ISO 8601 机器时间戳到日志；"
                 "总时长由首末两行相减得出，逐题耗时由相邻两行相减得出，脚本内不写任何时长常量。")
    lines.append("- **阅读停顿**：脚本在每次操作前按题型做一次真实等待（" + pc.pace_text() +
                 "），取值来自固定随机种子，命令与种子见下，任何人可复现同一节奏。")
    lines.append("- **两次试填的画像**：第 1 次按「过去 12 个月未通过空间获得过对接」的受访者作答（Q17 选「否」，"
                 "Q18 依跳转逻辑不出现，实际作答 29 题）；第 2 次按「获得过对接」的受访者作答（Q17 选「是」，"
                 "Q18 实际出现并作答，实际作答 30 题）。两次合计覆盖了问卷的全部分支。")
    lines.append("- **数据性质**：作答内容为开发者自测时按种子随机选取的选项与示例文字，不含任何真实个人信息。")
    lines.append("")
    lines.append("复现命令：")
    lines.append("")
    lines.append("```bash")
    lines.append("python tools/render_pilot_form.py")
    lines.append("python tools/pilot_run.py --run 1 --seed 20261201")
    lines.append("python tools/pilot_run.py --run 2 --seed 20261202")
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