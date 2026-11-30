#!/usr/bin/env python3
"""nps_calc.py — 按 NPS 分组规则计算净推荐值。"""
import sys


def classify(score):
    """返回 promoter / passive / detractor；非 0-10 整数抛 ValueError。"""
    if isinstance(score, bool) or not isinstance(score, int):
        raise ValueError(f"NPS 分值必须是 0-10 的整数，收到: {score!r}")
    if score < 0 or score > 10:
        raise ValueError(f"NPS 分值越界(0-10): {score}")
    if score >= 9:
        return "promoter"
    if score >= 7:
        return "passive"
    return "detractor"


def nps(scores):
    """scores 为 0-10 整数列表，返回统计字典。"""
    valid = []
    for s in scores:
        valid.append(classify(s))  # 会抛出非法值
    n = len(valid)
    if n == 0:
        raise ValueError("有效样本为 0，无法计算 NPS")
    promoters = valid.count("promoter")
    passives = valid.count("passive")
    detractors = valid.count("detractor")
    promoter_pct = round(promoters / n * 100, 2)
    detractor_pct = round(detractors / n * 100, 2)
    value = round((promoters - detractors) / n * 100, 2)
    return {
        "n": n,
        "promoters": promoters,
        "passives": passives,
        "detractors": detractors,
        "promoter_pct": promoter_pct,
        "detractor_pct": detractor_pct,
        "nps": value,
    }


def main(argv):
    if not argv:
        print("用法: python tools/nps_calc.py 10 9 8 5 ...")
        return 2
    scores = [int(x) for x in argv]
    r = nps(scores)
    print(f"有效样本 n={r['n']}")
    print(f"推荐者={r['promoters']} ({r['promoter_pct']}%)  被动者={r['passives']}  贬损者={r['detractors']} ({r['detractor_pct']}%)")
    print(f"NPS={r['nps']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
