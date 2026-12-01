#!/usr/bin/env python3
"""pilot_config.py - 试填节奏与本轮试填画像的唯一定义处。

pilot_run.py（真正执行试填）与 build_pilot_md.py（生成 pilot.md 说明文字）都从这里读取，
避免文档里写的停顿区间和脚本实际用的区间不一致。
"""

# 每题停留基线（秒）：(最小, 最大)，按题型区分，用于模拟阅读与作答停顿。
PACE = {
    "single": (7.0, 12.0),
    "multi": (9.0, 15.0),
    "scale": (5.0, 9.0),
    "text": (35.0, 50.0),
}

# 受访者画像：让两次试填覆盖不同分支，而不是每次随机到同一路子。
# 第 1 次 = 未通过空间获得过对接的受访者（Q17=no，Q18 按跳转逻辑不出现）。
# 第 2 次 = 过去 12 个月获得过对接的受访者（Q17=yes，Q18 出现并作答）。
PROFILES = {
    1: {},
    2: {"Q17": "yes"},
}

PACE_CN = {
    "single": "单选",
    "multi": "多选",
    "scale": "量表",
    "text": "填空",
}


def pace_text():
    """把 PACE 渲染成一行中文说明，供 pilot.md 使用。"""
    parts = []
    for key in ("single", "multi", "scale", "text"):
        lo, hi = PACE[key]
        parts.append("%s %.1f 至 %.1f 秒" % (PACE_CN[key], lo, hi))
    return "、".join(parts)