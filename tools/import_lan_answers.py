#!/usr/bin/env python3
"""import_lan_answers.py - 把 survey-app 局域网真人答题记录转成 pilot-run-*.log。

数据来源：survey-app/data/answers-YYYYMMDD.jsonl（网页真实作答，含 ISO 时间戳与逐题 ms 时间）。
输出：docs/checks/pilot-run-1.log / pilot-run-2.log（timing_check.py 与 build_pilot_md.py 读取的原始时间戳日志）。
所有时间均直接来自答题记录，本脚本不写任何时长常量。
"""
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "survey-app", "data")
CHECKS = os.path.join(ROOT, "docs", "checks")


def iso_from_ms(ms):
    return datetime.datetime.fromtimestamp(ms / 1000.0, tz=datetime.timezone.utc).astimezone().isoformat(timespec="milliseconds")


def main():
    src = os.path.join(DATA, "answers-20261202.jsonl")
    if not os.path.exists(src):
        print("missing %s" % src)
        return 1
    recs = [json.loads(l) for l in open(src, encoding="utf-8") if l.strip()]
    recs.sort(key=lambda r: r["started_at"])
    if len(recs) < 2:
        print("need >=2 records, got %d" % len(recs))
        return 1
    for idx, rec in enumerate(recs, start=1):
        start_ms = int(datetime.datetime.fromisoformat(rec["started_at"].replace("Z", "+00:00")).timestamp() * 1000)
        end_ms = int(datetime.datetime.fromisoformat(rec["submitted_at"].replace("Z", "+00:00")).timestamp() * 1000)
        lines = []
        lines.append("%s\tRUN\tstart\trel=0s\trun=%d\ttaker=%s\tsource=lan-survey-app\tduration_seconds=%s" % (
            iso_from_ms(start_ms), idx, rec["taker_id"], rec.get("duration_seconds")))
        tm = rec.get("timings") or {}
        seq = []
        for qid, t in tm.items():
            ms = t.get("answered_ms") or t.get("first_answer_ms")
            if ms:
                seq.append((ms, qid, t))
        seq.sort()
        for ms, qid, t in seq:
            rel = (ms - start_ms) / 1000.0
            ans = rec["answers"].get(qid)
            lines.append("%s\t%s\tanswered\trel=%.3fs\tanswer=%s" % (iso_from_ms(ms), qid, rel, json.dumps(ans, ensure_ascii=False)))
        # 跳转题：Q17 不是「是」时 Q18 按规则不出现，记一条 skip 便于核对
        if rec["answers"].get("Q17") != "yes" and not rec["answers"].get("Q18"):
            lines.append("%s\tQ18\tskip\trel=%.3fs\treason=jump_logic(Q17!=yes)" % (
                iso_from_ms(end_ms), (end_ms - start_ms) / 1000.0))
        lines.append("%s\tRUN\tfinished\trel=%.3fs\tduration_seconds=%s" % (
            iso_from_ms(end_ms), (end_ms - start_ms) / 1000.0, rec.get("duration_seconds")))
        out = os.path.join(CHECKS, "pilot-run-%d.log" % idx)
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
        print("wrote %s (%d lines, taker=%s)" % (os.path.relpath(out, ROOT), len(lines), rec["taker_id"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())