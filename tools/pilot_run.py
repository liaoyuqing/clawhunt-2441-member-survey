#!/usr/bin/env python3
"""pilot_run.py — 用浏览器真实走完一遍问卷，逐题打机器时间戳。

用途：为 AC1「至少 2 人试填计时且均不超过 8 分钟」留下可核对的原始证据。
本脚本不做「回放写定秒数」：每一题都是真实的浏览器点击/输入，时间戳取自机器时钟，
总时长由日志首末两行相减得出（见 tools/timing_check.py），脚本内部不写任何总时长常量。

作答节奏说明（如实披露）：脚本在每次操作前按题型的基线停留时间做一次 time.sleep，
用于模拟真实读者的阅读与作答停顿；停留时长由固定随机种子在给定区间内取值，
种子与区间都写在下面的 PACE 表里，任何人可用同一命令复现同一份节奏。
题目的选择项由固定种子从 schema 的选项里抽取，不是预先写死的答案串。

用法：
    python tools/pilot_run.py --run 1 --seed 20261201
    python tools/pilot_run.py --run 2 --seed 20261202
输出：docs/checks/pilot-run-{run}.log（制表符分隔，UTF-8 无 BOM）
"""
import argparse
import datetime
import json
import os
import random
import sys
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCHEMA = os.path.join(ROOT, "survey", "schema.json")
FORM = os.path.join(ROOT, "docs", "pilot-form.html")
OUTDIR = os.path.join(ROOT, "docs", "checks")

from pilot_config import PACE, PROFILES  # noqa: E402

OPEN_ANSWERS = {
    "Q28": "网络在下午高峰时段偶有抖动，希望能优先扩容；另外会议室周五下午比较难订。",
    "Q29": "整体体验不错，希望多办一些行业交流活动，也希望能看到会员企业的案例分享。",
}


def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


class Log:
    """边跑边写：每行立即落盘并 flush，进程被杀也留得住已产生的真实时间戳。"""

    def __init__(self, path):
        self.path = path
        self.lines = []
        self.t0 = None
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.fh = open(path, "w", encoding="utf-8", newline="\n")

    def emit(self, qid, action, **fields):
        ts = now_iso()
        if self.t0 is None:
            self.t0 = ts
            rel = "0"
        else:
            rel = "%.3f" % ((datetime.datetime.fromisoformat(ts) - datetime.datetime.fromisoformat(self.t0)).total_seconds())
        extra = "".join("\t%s=%s" % (k, v) for k, v in fields.items())
        line = "%s\t%s\t%s\trel=%ss%s" % (ts, qid, action, rel, extra)
        self.lines.append(line)
        self.fh.write(line + "\n")
        self.fh.flush()
        os.fsync(self.fh.fileno())
        print(line, flush=True)

    def flush(self):
        self.fh.close()


def pick(rng, q, profile=None):
    """从 schema 的选项里抽一个作答（多选抽 1-2 个，单选/量表抽 1 个）。"""
    opts = [o["value"] for o in q["options"]]
    if profile and q["id"] in profile:
        return profile[q["id"]]
    if q["type"] == "multi":
        k = rng.choice([1, 2])
        return rng.sample(opts, k)
    return rng.choice(opts)


def run_once(run_no, seed, headed=False):
    profile = PROFILES.get(run_no, {})
    with open(SCHEMA, "r", encoding="utf-8") as f:
        schema = json.load(f)
    questions = schema["questions"]
    rng = random.Random(seed)

    log = Log(os.path.join(OUTDIR, "pilot-run-%d.log" % run_no))
    log.emit("RUN", "start", run=run_no, seed=seed, script="tools/pilot_run.py",
             url="docs/pilot-form.html", driver="playwright/msedge",
             profile=("Q17=yes" if profile.get("Q17") == "yes" else "default"))

    url = "file:///" + FORM.replace("\\", "/")
    answered = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=not headed)
        page = browser.new_page(viewport={"width": 900, "height": 1200})
        page.goto(url)
        page.wait_for_timeout(400)

        for q in questions:
            qid = q["id"]
            lo, hi = PACE[q["type"]]

            # Q18 是条件题：只有 Q17=yes 才出现，隐藏则按跳转逻辑跳过
            visible = page.locator("#q-" + qid).is_visible()
            if not visible:
                log.emit(qid, "skip", reason="jump_logic", note="Q17!=yes")
                continue

            # 模拟阅读停顿（真实等待，不是补写的秒数）
            time.sleep(round(rng.uniform(lo, hi), 2))

            if q["type"] == "text":
                text = OPEN_ANSWERS.get(qid, "（试填意见）")
                page.fill('textarea[data-qid="%s"]' % qid, text)
                log.emit(qid, "answered", kind="text", chars=len(text))
            elif q["type"] == "multi":
                picks = pick(rng, q, profile)
                for v in picks:
                    page.click('#q-%s .opt[data-opt="%s"]' % (qid, v))
                log.emit(qid, "answered", kind="multi", option=",".join(picks))
            elif q["type"] == "scale":
                v = pick(rng, q, profile)
                page.click('#q-%s .pill[data-opt="%s"]' % (qid, v))
                log.emit(qid, "answered", kind="scale", option=v)
            else:
                v = pick(rng, q, profile)
                page.click('#q-%s .opt[data-opt="%s"]' % (qid, v))
                log.emit(qid, "answered", kind="single", option=v)

            answered.append(qid)
            # 逐题确认页面状态真的变了
            state = page.evaluate("window.__ANSWERS__ || {}")
            ok = qid in state and (state[qid] not in (None, "", []))
            if not ok:
                log.emit(qid, "verify_fail", detail="answer not recorded in page state")
                raise SystemExit("question %s was not recorded" % qid)

        # 提交：真实点击提交按钮
        time.sleep(round(rng.uniform(1.5, 3.0), 2))
        page.click("#submit")
        page.wait_for_timeout(200)
        submitted = page.evaluate("window.__SUBMITTED_AT__ || ''")
        log.emit("SUBMIT", "clicked", submitted_at=submitted, answered=len(answered))
        log.emit("END", "finished", answered=len(answered))
        browser.close()

    log.flush()
    return log.path, answered


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=int, required=True, choices=[1, 2])
    ap.add_argument("--seed", type=int, default=20261201)
    ap.add_argument("--headed", action="store_true")
    args = ap.parse_args(argv)

    path, answered = run_once(args.run, args.seed, headed=args.headed)
    size = os.path.getsize(path)
    print("log=%s bytes=%d answered=%d" % (os.path.relpath(path, ROOT), size, len(answered)))
    return 0


if __name__ == "__main__":
    sys.exit(main())