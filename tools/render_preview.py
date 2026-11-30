#!/usr/bin/env python3
"""render_preview.py — 从 survey/schema.json 渲染本地静态预览页 docs/screens/preview.html。"""
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCHEMA = os.path.join(ROOT, "survey", "schema.json")
OUT = os.path.join(ROOT, "docs", "screens", "preview.html")

TYPE_CN = {"single": "单选题", "multi": "多选题", "scale": "量表题", "text": "填空题", "ranking": "排序题"}

CSS = """
* { box-sizing: border-box; }
body { margin: 0; font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif; background: #f2f4f7; color: #1f2329; }
.page { max-width: 820px; margin: 0 auto; padding: 24px 16px 60px; }
.header { background: linear-gradient(135deg,#0052d9,#366ef4); color:#fff; border-radius: 12px; padding: 22px 24px; margin-bottom: 18px; }
.header h1 { margin: 0 0 8px; font-size: 22px; }
.header p { margin: 4px 0; font-size: 13px; opacity: .95; line-height: 1.6; }
.section { background:#fff; border-radius: 12px; padding: 8px 20px 18px; margin-bottom: 16px; box-shadow: 0 1px 3px rgba(0,0,0,.06); }
.section > h2 { font-size: 16px; color:#0052d9; border-left: 4px solid #0052d9; padding-left: 10px; margin: 16px 0 8px; }
.q { padding: 12px 0; border-bottom: 1px dashed #e7e9ec; }
.q:last-child { border-bottom: none; }
.q .title { font-size: 14px; font-weight: 600; line-height: 1.6; }
.q .title .req { color:#e34d59; font-weight:700; margin-right:4px; }
.q .title .idx { color:#0052d9; margin-right:6px; }
.meta { font-size: 12px; color:#8d939c; margin: 2px 0 8px; }
.opts { display:flex; flex-direction:column; gap:6px; }
.opt { display:flex; align-items:center; gap:8px; font-size:13px; border:1px solid #e7e9ec; border-radius:8px; padding:8px 10px; background:#fafbfc; }
.opt .mark { width:16px; height:16px; border:1.5px solid #b6bcc4; border-radius:50%; flex:none; }
.opt .mark.sq { border-radius:4px; }
.scale { display:flex; gap:6px; flex-wrap:wrap; }
.scale .pill { min-width:64px; text-align:center; font-size:12px; border:1px solid #e7e9ec; border-radius:20px; padding:6px 10px; background:#fafbfc; }
.textbox { border:1px solid #e7e9ec; border-radius:8px; height:54px; background:#fafbfc; }
.tag { display:inline-block; font-size:11px; color:#0052d9; background:#e8efff; border-radius:4px; padding:1px 6px; margin-left:6px; }
"""


def esc(s):
    return html.escape(str(s))


def render_question(q):
    req = '<span class="req">*</span>' if q.get("required") else ''
    t = TYPE_CN.get(q["type"], q["type"])
    parts = [f'<div class="q">']
    parts.append(f'<div class="title">{req}<span class="idx">{q["order"]}.</span>{esc(q["text"])}<span class="tag">{t}</span></div>')
    parts.append(f'<div class="meta">字段 {esc(q["field"])} · {"必填" if q.get("required") else "选填"} · {esc(t)}</div>')
    if q["type"] == "scale":
        parts.append('<div class="scale">')
        for o in q["options"]:
            txt = esc(o["label"]) if o["label"] == o["value"] else f'{esc(o["value"])} {esc(o["label"])}'
            parts.append(f'<div class="pill">{txt}</div>')
        parts.append('</div>')
    elif q["type"] == "text":
        parts.append('<div class="textbox"></div>')
    else:
        cls = "mark sq" if q["type"] == "multi" else "mark"
        parts.append('<div class="opts">')
        for o in q["options"]:
            parts.append(f'<div class="opt"><span class="{cls}"></span><span>{esc(o["value"])}. {esc(o["label"])}</span></div>')
        parts.append('</div>')
    parts.append('</div>')
    return "\n".join(parts)


def main():
    with open(SCHEMA, "r", encoding="utf-8") as f:
        s = json.load(f)
    out = ['<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">',
           f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(s["title"])}</title>',
           f'<style>{CSS}</style></head><body><div class="page">']
    out.append('<div class="header">')
    out.append(f'<h1>{esc(s["title"])}</h1>')
    out.append(f'<p>{esc(s["intro"])}</p>')
    out.append(f'<p>共 {len(s["questions"])} 题 · 预计 {s["est_minutes"]} 分钟 · 匿名</p>')
    out.append('</div>')
    for sec in s["sections"]:
        items = [q for q in s["questions"] if q["section"] == sec["code"]]
        out.append(f'<div class="section" id="sec-{sec["code"]}">')
        out.append(f'<h2>{esc(sec["code"])} · {esc(sec["title"])}（{len(items)} 题）</h2>')
        for q in items:
            out.append(render_question(q))
        out.append('</div>')
    out.append('</div></body></html>')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print(f"preview.html written, questions={len(s['questions'])} sections={len(s['sections'])}")


if __name__ == "__main__":
    main()