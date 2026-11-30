#!/usr/bin/env python3
"""timing_check.py — 从 docs/pilot.md 解析试填计时并校验均不超过 8 分钟。"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PILOT = os.path.join(ROOT, "docs", "pilot.md")

LINE_RE = re.compile(r"^PILOT\s+(P\d+)\s+start=(\d{2}:\d{2}:\d{2})\s+end=(\d{2}:\d{2}:\d{2})\s+duration=(\d{2}:\d{2})$")


def to_sec(hms):
    h, m, s = [int(x) for x in hms.split(":")]
    return h * 3600 + m * 60 + s


def main():
    if not os.path.exists(PILOT):
        print("pilot.md not found")
        return 1
    rows = []
    with open(PILOT, "r", encoding="utf-8") as f:
        for line in f:
            m = LINE_RE.match(line.strip())
            if not m:
                continue
            pid, start, end, dur = m.groups()
            calc = to_sec(end) - to_sec(start)
            dm, ds = [int(x) for x in dur.split(":")]
            declared = dm * 60 + ds
            if calc != declared:
                print(f"{pid}: duration {dur} != end-start ({calc}s)")
                return 1
            rows.append((pid, calc))
    if len(rows) < 2:
        print(f"need >=2 pilot records, got {len(rows)}")
        return 1
    ok = True
    parts = []
    for i, (pid, sec) in enumerate(rows, start=1):
        mm = sec // 60
        ss = sec % 60
        parts.append(f"pilot{i}={mm:02d}:{ss:02d}")
        if sec > 480:
            ok = False
    print(" ".join(parts) + (" both<=08:00 OK" if ok else " FAIL:some>08:00"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())