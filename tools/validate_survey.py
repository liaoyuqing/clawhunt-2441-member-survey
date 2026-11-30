#!/usr/bin/env python3
"""validate_survey.py — 校验 survey/schema.json 是否满足验收标准。"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCHEMA_PATH = os.path.join(ROOT, "survey", "schema.json")

TYPES = {"single", "multi", "scale", "text", "ranking"}
REQUIRED_KEYS = ("type", "options", "required", "analysis")


def load_schema(path=SCHEMA_PATH):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate(schema):
    errors = []
    questions = schema.get("questions", [])
    n = len(questions)

    # AC1: 20-30 题
    if not (20 <= n <= 30):
        errors.append(f"question count {n} not in 20..30")
    print(f"questions={n} (20<={n}<=30) " + ("OK" if 20 <= n <= 30 else "FAIL"))

    # 题号唯一
    ids = [q.get("id") for q in questions]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        errors.append(f"duplicate question ids: {dup}")
    print("ids.unique=" + ("OK" if not dup else "FAIL:" + ",".join(map(str, dup))))

    # 每题字段齐全
    missing = []
    for q in questions:
        miss = [k for k in REQUIRED_KEYS if k not in q]
        if miss:
            missing.append((q.get("id"), miss))
    if missing:
        errors.append(f"questions missing keys: {missing}")
    print("fields.complete=" + ("OK" if not missing else "FAIL"))

    # required 必须布尔
    bad_req = [q.get("id") for q in questions if not isinstance(q.get("required"), bool)]
    if bad_req:
        errors.append(f"required not boolean: {bad_req}")
    print("required.bool=" + ("OK" if not bad_req else "FAIL"))

    # 题型枚举
    bad_type = [q.get("id") for q in questions if q.get("type") not in TYPES]
    if bad_type:
        errors.append(f"bad type: {bad_type}")
    print("types.enum(single/multi/scale/text/ranking)=" + ("OK" if not bad_type else "FAIL"))

    # 非空选项题型须有选项
    bad_opt = [q.get("id") for q in questions
               if q.get("type") in ("single", "multi", "scale") and not q.get("options")]
    if bad_opt:
        errors.append(f"choice questions without options: {bad_opt}")
    print("options.present=" + ("OK" if not bad_opt else "FAIL"))

    # AC2: >=8 个服务项
    svc = schema.get("satisfaction_service_items", [])
    if len(svc) < 8:
        errors.append(f"service items {len(svc)} < 8")
    print(f"service_items={len(svc)} (>=8) " + ("OK" if len(svc) >= 8 else "FAIL"))
    # 每个服务项都要有对应的 scale 题
    fields = {q.get("field") for q in questions if q.get("type") == "scale"}
    svc_missing = [s.get("field") for s in svc if s.get("field") not in fields]
    if svc_missing:
        errors.append(f"service items without scale question: {svc_missing}")
    print("service_items.have_scales=" + ("OK" if not svc_missing else "FAIL"))

    # AC2: NPS 定义
    nps = schema.get("nps") or {}
    nps_ok = all(k in nps for k in ("field", "promoters", "passives", "detractors", "formula"))
    if not nps_ok:
        errors.append("nps definition incomplete")
    print("nps.definition=" + ("OK" if nps_ok else "FAIL"))

    # AC3: 禁采字段集合 ∩ 实际字段集合 = 空
    forbidden = set(schema.get("forbidden_fields", []))
    actual = {q.get("field") for q in questions}
    clash = sorted(forbidden & actual)
    if clash:
        errors.append(f"forbidden fields present: {clash}")
    print("forbidden_intersection=" + ("OK(empty)" if not clash else "FAIL:" + ",".join(clash)))

    return errors


def main():
    schema = load_schema()
    errors = validate(schema)
    if errors:
        print("RESULT: FAIL")
        for e in errors:
            print("  - " + e)
        return 1
    print("RESULT: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
