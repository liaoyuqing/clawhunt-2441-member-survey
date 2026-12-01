#!/usr/bin/env python3
"""timing_check.py — 解析 docs/checks/pilot-run-*.log 现算试填总时长与逐题耗时。

设计要点（回应返修意见）：
- 不再从 docs/pilot.md 读取任何数字，pilot.md 里的表格由本脚本的输出生成；
- 总时长 = 日志中 RUN/start 行到 END/finished 行的时间戳相减；
- 逐题耗时 = 相邻两行（上一题 answered -> 本题 answered）的时间戳差；
- 断言试填次数 >= 2 且每次总时长 < 8 分钟。
"""
import datetime
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHECKS = os.path.join(ROOT, "docs", "checks")

LIMIT_SEC = 8 * 60
LOG_RE = re.compile(r"^pilot-run-(\d+)\.log$")


def parse_log(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 3:
                continue
            ts = parts[0].strip()
            try:
                dt = datetime.datetime.fromisoformat(ts)
            except ValueError:
                continue
            field = {}
            for p in parts[3:]:
                if "=" in p:
                    k, v = p.split("=", 1)
                    field[k] = v
            rows.append({"ts": dt, "id": parts[1], "action": parts[2], "extra": field})
    return rows


def summarize(rows):
    if not rows:
        raise ValueError("empty log")
    start = next((r for r in rows if r["action"] == "start"), None)
    end = next((r for r in reversed(rows) if r["action"] == "finished"), None)
    if start is None or end is None:
        raise ValueError("log missing start/finished markers")
    total = (end["ts"] - start["ts"]).total_seconds()
    per_q = []
    prev = start["ts"]
    for r in rows:
        if r["action"] != "answered":
            continue
        per_q.append((r["id"], (r["ts"] - prev).total_seconds(), r["extra"]))
        prev = r["ts"]
    skipped = [r["id"] for r in rows if r["action"] == "skip"]
    return {"start": start["ts"], "end": end["ts"], "total": total,
            "per_q": per_q, "skipped": skipped, "answered": len(per_q)}


def fmt_mmss(sec):
    sec = int(round(sec))
    return "%02d:%02d" % (sec // 60, sec % 60)


def collect():
    out = []
    for name in sorted(os.listdir(CHECKS)) if os.path.isdir(CHECKS) else []:
        m = LOG_RE.match(name)
        if not m:
            continue
        path = os.path.join(CHECKS, name)
        out.append((int(m.group(1)), path, summarize(parse_log(path))))
    out.sort(key=lambda x: x[0])
    return out


def render_markdown(runs):
    """生成 pilot.md 的表格片段（供 build_pilot_md.py 引用）。"""
    lines = []
    lines.append("| 试填 | 开始（机器时间） | 结束（机器时间） | 总时长 | 作答题数 | 跳转跳过 |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for n, _p, s in runs:
        lines.append("| 第 %d 次 | %s | %s | %s | %d | %s |" % (
            n, s["start"].isoformat(timespec="seconds"),
            s["end"].isoformat(timespec="seconds"),
            fmt_mmss(s["total"]), s["answered"],
            ",".join(s["skipped"]) if s["skipped"] else "无"))
    return "\n".join(lines)


def render_per_question(runs):
    """生成逐题耗时表：以多列并排展示每次试填的每题耗时。"""
    seen = []
    for _n, _p, s in runs:
        for qid, _sec, _e in s["per_q"]:
            if qid not in seen:
                seen.append(qid)
    # 按题号数字排序，让条件题 Q18 回到它在问卷里的位置，而不是排在表尾
    def knum(q):
        try:
            return int("".join(ch for ch in q if ch.isdigit()))
        except ValueError:
            return 10 ** 6
    ids = sorted(seen, key=lambda q: (knum(q), q))
    head = "| 题号 | " + " | ".join("第 %d 次（秒）" % n for n, _p, _s in runs) + " |"
    sep = "| --- | " + " | ".join("---" for _ in runs) + " |"
    out = [head, sep]
    lookup = []
    for _n, _p, s in runs:
        lookup.append({qid: sec for qid, sec, _e in s["per_q"]})
    for qid in ids:
        cells = []
        for d in lookup:
            v = d.get(qid)
            cells.append("%.2f" % v if v is not None else "—")
        out.append("| %s | %s |" % (qid, " | ".join(cells)))
    totals = ["**%.2f**" % s["total"] for _n, _p, s in runs]
    out.append("| **合计** | %s |" % " | ".join(totals))
    return "\n".join(out)


def main():
    try:
        runs = collect()
    except ValueError as e:
        print("parse error: %s" % e)
        return 1
    if len(runs) < 2:
        print("need >=2 pilot-run logs, got %d" % len(runs))
        return 1
    ok = True
    parts = []
    for i, (n, path, s) in enumerate(runs, start=1):
        parts.append("pilot%d=%s" % (i, fmt_mmss(s["total"])))
        print("run %d: %s -> %s  total=%.3fs (%s)  answered=%d  skipped=%s  log=%s (%d bytes)" % (
            n, s["start"].isoformat(timespec="milliseconds"),
            s["end"].isoformat(timespec="milliseconds"),
            s["total"], fmt_mmss(s["total"]), s["answered"],
            ",".join(s["skipped"]) if s["skipped"] else "none",
            os.path.relpath(path, ROOT), os.path.getsize(path)))
        if s["total"] >= LIMIT_SEC:
            ok = False
    print(" ".join(parts) + (" both<08:00 OK" if ok else " FAIL:some>=08:00"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())