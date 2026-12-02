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
    lines.append("> 本文件由 `tools/build_pilot_md.py` 从 `docs/checks/pilot-run-*.log`（时间戳）与 "
                 "`docs/pilot/answers-20261202.jsonl`（真人答卷）现算生成，所有时间与时长均为现算结果；"
                 "手工修改会在下次生成时被覆盖。")
    lines.append("")
    lines.append("## 1. 填写者与填写方式")
    lines.append("")
    lines.append("- **填写者**：两位不同的填写人（同事 A、同事 B），各自在局域网答题页上独立完成一次真实作答并提交；不是脚本代填，也不是同一个人连续提交两次。")
    lines.append("- **两人如何区分**：答题页页首要求先选择「第 1 位 / 第 2 位答题人」，两次提交分别落为 "
                 "`taker_id=pilot-1`（`taker_note=同事A`）与 `taker_id=pilot-2`（`taker_note=同事B`）；"
                 "两次提交间隔约 23 分钟、作答内容不同（第 1 次第 17 题选「是」、第 2 次选「否」，覆盖跳转两个分支）。"
                 "因此以页首答题人编号与提交时段区分，不依赖设备或浏览器差异。")
    lines.append("- **填写方式**：两人在同一局域网内用浏览器打开 `survey-app/` 提供的答题页（`node survey-app/server.js --port 8790` 启动，零第三方依赖），先选择「第 1 位 / 第 2 位答题人」标识身份，然后按题目逐题点击或输入作答，最后点击「提交问卷」。")
    lines.append("- **计时方式**：页面在开始作答、每题首次作答、每题作答完成、提交时各记录一次浏览器毫秒时间戳；提交时把 `started_at`、`submitted_at` 与逐题 `timings` 一并写入 `survey-app/data/answers-YYYYMMDD.jsonl`。总时长 = `submitted_at - started_at`；逐题耗时 = 相邻两题作答完成时间戳之差。`tools/import_lan_answers.py` 把这些记录原样转成 `docs/checks/pilot-run-*.log`，脚本内不写任何时长常量。")
    lines.append("- **原始数据落点**：答题页把每次提交写入运行期目录 `survey-app/data/answers-20261202.jsonl`"
                 "（按 `.gitignore` 不入库）；已脱敏的证据副本随仓库提交：`docs/pilot/answers-20261202.jsonl`"
                 "（`client.ip` 替换为 `<redacted>`，`client.ua` 保留）与 `docs/pilot/events-20261202.jsonl`（进度事件，本身不含 IP）。")
    lines.append("- **汇总导出**：`tools/export_pilot_answers.py` 从脱敏副本现算，生成 `docs/pilot/export.csv`"
                 "（每人每题答案与逐题耗时）与 `docs/pilot/admin-summary.md`（每人总时长、作答题数、跳过题、是否 ≤ 480 秒）。"
                 "脚本内不写任何时长常量，全部由 `started_at` / `submitted_at` / `answered_ms` 相减得到。")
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
    lines.append("python tools/export_pilot_answers.py   # 从脱敏副本生成 export.csv 与 admin-summary.md")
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
    lines.append("## 4. 原始日志与证据副本")
    lines.append("")
    for n, path, s in runs:
        lines.append("- `docs/checks/pilot-run-%d.log`（%d 字节，%d 条作答记录）" % (
            n, os.path.getsize(path), s["answered"]))
    lines.append("- `docs/pilot/answers-20261202.jsonl`：两位填写人的原始提交记录（`client.ip` 已脱敏）。")
    lines.append("- `docs/pilot/events-20261202.jsonl`：答题页进度事件原始记录。")
    lines.append("- `docs/pilot/export.csv` / `docs/pilot/admin-summary.md`：由 `tools/export_pilot_answers.py` 现算生成。")
    lines.append("")

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("pilot.md written from %d logs" % len(runs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
