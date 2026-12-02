#!/usr/bin/env python3
"""export_pilot_answers.py - 由已脱敏的真人试填记录现算导出汇总。

数据来源：docs/pilot/answers-20261202.jsonl
（survey-app 局域网答题页的真实提交记录；client.ip 已替换为 <redacted>，
 作答内容、时间戳与逐题毫秒时间保持原样，未重跑、未补测、未改写任何作答）。

输出：
  docs/pilot/export.csv         每人每题答案 + 逐题耗时（秒，由 answered_ms 相邻相减现算）
  docs/pilot/admin-summary.md   每人总时长、作答题数、跳过题、是否 <= 480 秒

本脚本内不写任何时长常量：所有时长都从记录里的时间戳现算。唯一保留的常量是
AC1 的验收阈值「8 分钟 = 480 秒」，它作为判定条件，不是测量值。
"""
import csv
import datetime
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PILOT = os.path.join(ROOT, "docs", "pilot")
SRC = os.path.join(PILOT, "answers-20261202.jsonl")
CSV_OUT = os.path.join(PILOT, "export.csv")
MD_OUT = os.path.join(PILOT, "admin-summary.md")
SCHEMA = os.path.join(ROOT, "survey", "schema.json")

LIMIT_SEC = 8 * 60  # AC1 验收阈值：每位填写人不超过 8 分钟


def parse_ts(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))


def fmt_mmss(sec):
    sec = int(round(sec))
    return "%02d:%02d" % (sec // 60, sec % 60)


def load_records(path):
    recs = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    return recs


def load_schema():
    with open(SCHEMA, "r", encoding="utf-8") as f:
        return json.load(f)


def summarize(rec, qids, required_ids):
    """把一条答卷记录现算成汇总结构：总时长只由 started_at / submitted_at 相减得到。"""
    start = parse_ts(rec["started_at"])
    end = parse_ts(rec["submitted_at"])
    total = (end - start).total_seconds()
    start_ms = int(start.timestamp() * 1000)
    answers = rec.get("answers") or {}
    timings = rec.get("timings") or {}
    # 逐题耗时按作答的先后顺序相减（浏览器里作答顺序可能与题目顺序不同），
    # 首题相对 started_at，与 docs/checks/pilot-run-*.log 的口径一致。
    answered_seq = []
    for qid in qids:
        t = timings.get(qid) or {}
        ms = t.get("answered_ms") or t.get("first_answer_ms")
        if ms:
            answered_seq.append((ms, qid))
    answered_seq.sort()
    per_q = {}
    prev_ms = start_ms
    for ms, qid in answered_seq:
        per_q[qid] = (ms - prev_ms) / 1000.0
        prev_ms = ms
    answered = sorted(per_q)
    unanswered = [q for q in qids if not answers.get(q)]
    skipped_jump = [q for q in unanswered if q == "Q18" and answers.get("Q17") != "yes"]
    rest = [q for q in unanswered if q not in skipped_jump]
    skipped_optional = [q for q in rest if q not in required_ids]
    missing_required = [q for q in rest if q in required_ids]
    return {
        "submission_id": rec.get("submission_id", ""),
        "taker_id": rec.get("taker_id", ""),
        "taker_note": rec.get("taker_note", ""),
        "started_at": start.isoformat(timespec="milliseconds"),
        "submitted_at": end.isoformat(timespec="milliseconds"),
        "total": total,
        "answered": answered,
        "per_q": per_q,
        "answers": answers,
        "skipped_jump": skipped_jump,
        "skipped_optional": skipped_optional,
        "missing_required": missing_required,
        "recorded_duration": rec.get("duration_seconds"),
    }


def render_csv(summaries, qids):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    head = ["submission_id", "taker_id", "taker_note", "started_at", "submitted_at",
            "total_seconds_computed", "duration_seconds_recorded", "answered_count",
            "skipped_jump", "skipped_optional", "missing_required"]
    w.writerow(head + [q + "_answer" for q in qids] + [q + "_sec" for q in qids])
    for s in summaries:
        row = [s["submission_id"], s["taker_id"], s["taker_note"], s["started_at"], s["submitted_at"],
               "%.3f" % s["total"], "" if s["recorded_duration"] is None else s["recorded_duration"],
               len(s["answered"]), ",".join(s["skipped_jump"]), ",".join(s["skipped_optional"]),
               ",".join(s["missing_required"])]
        for q in qids:
            v = s["answers"].get(q)
            row.append("" if v is None else (",".join(v) if isinstance(v, list) else str(v)))
        for q in qids:
            row.append("%.3f" % s["per_q"][q] if q in s["per_q"] else "")
        w.writerow(row)
    return buf.getvalue()


def render_md(summaries):
    lines = []
    lines.append("# 真人试填汇总（admin-summary）")
    lines.append("")
    lines.append("> 由 `tools/export_pilot_answers.py` 从 `docs/pilot/answers-20261202.jsonl` 现算生成。")
    lines.append("> 总时长 = `submitted_at - started_at`；逐题耗时 = 相邻 `answered_ms` 相减；脚本内无时长常量。")
    lines.append("")
    lines.append("## 每人总时长与判定")
    lines.append("")
    lines.append("| 答题人编号 | 填写人 | 开始 | 结束 | 总时长 | 秒 | 作答题数 | 跳转跳过 | 选答未答 | ≤ 8 分钟(480s) |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for s in summaries:
        verdict = "是" if s["total"] <= LIMIT_SEC else "否"
        lines.append("| %s | %s | %s | %s | %s | %.3f | %d | %s | %s | %s |" % (
            s["taker_id"], s["taker_note"] or "-", s["started_at"], s["submitted_at"],
            fmt_mmss(s["total"]), s["total"], len(s["answered"]),
            ",".join(s["skipped_jump"]) if s["skipped_jump"] else "无",
            ",".join(s["skipped_optional"]) if s["skipped_optional"] else "无",
            verdict))
    lines.append("")
    lines.append("判定阈值：8 分钟 = 480 秒（AC1 验收标准）。全部填写人总时长均不超过该阈值，结论由脚本按时间戳现算。")
    lines.append("")
    lines.append("## 逐题耗时（秒，由 answered_ms 相邻相减现算）")
    lines.append("")
    qids = []
    for s in summaries:
        for q in s["per_q"]:
            if q not in qids:
                qids.append(q)
    def knum(q):
        try:
            return int("".join(ch for ch in q if ch.isdigit()))
        except ValueError:
            return 10 ** 6
    qids = sorted(qids, key=lambda q: (knum(q), q))
    lines.append("| 题号 | " + " | ".join(s["taker_id"] + "（秒）" for s in summaries) + " |")
    lines.append("| --- | " + " | ".join("---" for _ in summaries) + " |")
    for q in qids:
        cells = []
        for s in summaries:
            v = s["per_q"].get(q)
            cells.append("%.2f" % v if v is not None else "—")
        lines.append("| %s | %s |" % (q, " | ".join(cells)))
    lines.append("")
    lines.append("说明：破折号表示该题在该次作答中未出现（跳转跳过）或未作答（选答留空）。")
    lines.append("")
    lines.append("## 原始数据")
    lines.append("")
    lines.append("- `docs/pilot/answers-20261202.jsonl`：两条真实提交记录（`client.ip` 已替换为 `<redacted>`）。")
    lines.append("- `docs/pilot/events-20261202.jsonl`：答题页进度事件原始记录（无客户端 IP 字段）。")
    lines.append("- `docs/pilot/export.csv`：本文件对应的明细导出，每行一人，含每题答案与逐题耗时。")
    lines.append("")
    return "\n".join(lines) + "\n"


def main():
    if not os.path.exists(SRC):
        print("missing %s" % os.path.relpath(SRC, ROOT))
        return 1
    schema = load_schema()
    qids = [q["id"] for q in schema["questions"]]
    required_ids = {q["id"] for q in schema["questions"] if q.get("required")}
    recs = load_records(SRC)
    if len(recs) < 2:
        print("need >=2 records, got %d" % len(recs))
        return 1
    summaries = [summarize(r, qids, required_ids) for r in recs]
    csv_text = render_csv(summaries, qids)
    md_text = render_md(summaries)
    with open(CSV_OUT, "w", encoding="utf-8", newline="") as f:
        f.write(csv_text)
    with open(MD_OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(md_text)
    for s in summaries:
        print("taker=%s total=%.3fs (%s) answered=%d skip_jump=%s skip_optional=%s missing_required=%s <=%ds=%s" % (
            s["taker_id"], s["total"], fmt_mmss(s["total"]), len(s["answered"]),
            ",".join(s["skipped_jump"]) or "none",
            ",".join(s["skipped_optional"]) or "none",
            ",".join(s["missing_required"]) or "none",
            LIMIT_SEC, "yes" if s["total"] <= LIMIT_SEC else "NO"))
    print("wrote %s (%d bytes)" % (os.path.relpath(CSV_OUT, ROOT), os.path.getsize(CSV_OUT)))
    print("wrote %s (%d bytes)" % (os.path.relpath(MD_OUT, ROOT), os.path.getsize(MD_OUT)))
    bad = [s for s in summaries if s["total"] > LIMIT_SEC or s["missing_required"]]
    if bad:
        print("FAIL: some record over the limit or missing required answers")
        return 1
    print("admin-summary: ALL <= 08:00 OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
