#!/usr/bin/env python3
"""render_pilot_form.py — 从 survey/schema.json 生成可真实作答的试填页 docs/pilot-form.html。

与 docs/screens/preview.html 的区别：本页含真实表单控件（radio / checkbox / 量表按钮 / 文本域），
供 tools/pilot_run.py 用浏览器逐题真实作答并记录时间戳。视觉与 preview.html 保持一致，
题目内容同样来自 survey/schema.json，不做任何改写。
"""
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCHEMA = os.path.join(ROOT, "survey", "schema.json")
OUT = os.path.join(ROOT, "docs", "pilot-form.html")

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
.q.hidden { display: none; }
.q.done { background: #f7fbff; }
.q .title { font-size: 14px; font-weight: 600; line-height: 1.6; }
.q .title .req { color:#e34d59; font-weight:700; margin-right:4px; }
.q .title .idx { color:#0052d9; margin-right:6px; }
.meta { font-size: 12px; color:#8d939c; margin: 2px 0 8px; }
.opts { display:flex; flex-direction:column; gap:6px; }
.opt { display:flex; align-items:center; gap:8px; font-size:13px; border:1px solid #e7e9ec; border-radius:8px; padding:8px 10px; background:#fafbfc; cursor:pointer; user-select:none; }
.opt:hover { border-color:#0052d9; }
.opt.on { border-color:#0052d9; background:#e8efff; }
.opt .mark { width:16px; height:16px; border:1.5px solid #b6bcc4; border-radius:50%; flex:none; display:flex; align-items:center; justify-content:center; font-size:10px; color:#fff; }
.opt .mark.sq { border-radius:4px; }
.opt.on .mark { background:#0052d9; border-color:#0052d9; }
.scale { display:flex; gap:6px; flex-wrap:wrap; }
.scale .pill { min-width:64px; text-align:center; font-size:12px; border:1px solid #e7e9ec; border-radius:20px; padding:6px 10px; background:#fafbfc; cursor:pointer; user-select:none; }
.scale .pill:hover { border-color:#0052d9; }
.scale .pill.on { border-color:#0052d9; background:#e8efff; color:#0052d9; font-weight:600; }
textarea { width:100%; border:1px solid #e7e9ec; border-radius:8px; background:#fafbfc; padding:8px 10px; font-family:inherit; font-size:13px; resize:vertical; }
textarea:focus { outline:none; border-color:#0052d9; }
.tag { display:inline-block; font-size:11px; color:#0052d9; background:#e8efff; border-radius:4px; padding:1px 6px; margin-left:6px; }
#submit-bar { position:sticky; bottom:0; background:#fff; border-top:1px solid #e7e9ec; padding:12px 16px; text-align:center; }
#submit { background:#0052d9; color:#fff; border:none; border-radius:8px; padding:10px 28px; font-size:14px; cursor:pointer; }
#submit:disabled { background:#b6bcc4; cursor:not-allowed; }
"""


def esc(s):
    return html.escape(str(s))


def render_question(q):
    req = '<span class="req">*</span>' if q.get("required") else ''
    t = TYPE_CN.get(q["type"], q["type"])
    qid = q["id"]
    parts = [f'<div class="q" id="q-{qid}" data-qid="{qid}" data-type="{q["type"]}" data-required="{str(q.get("required")).lower()}">']
    parts.append(f'<div class="title">{req}<span class="idx">{q["order"]}.</span>{esc(q["text"])}<span class="tag">{t}</span></div>')
    parts.append(f'<div class="meta">字段 {esc(q["field"])} · {"必填" if q.get("required") else "选填"} · {esc(t)}</div>')
    if q["type"] == "scale":
        parts.append('<div class="scale">')
        for o in q["options"]:
            txt = esc(o["label"]) if o["label"] == o["value"] else f'{esc(o["value"])} {esc(o["label"])}'
            parts.append(f'<div class="pill" data-qid="{qid}" data-opt="{esc(o["value"])}">{txt}</div>')
        parts.append('</div>')
    elif q["type"] == "text":
        parts.append(f'<textarea data-qid="{qid}" rows="3" placeholder=""></textarea>')
    else:
        cls = "mark sq" if q["type"] == "multi" else "mark"
        parts.append('<div class="opts">')
        for o in q["options"]:
            parts.append(f'<div class="opt" data-qid="{qid}" data-opt="{esc(o["value"])}">'
                         f'<span class="{cls}"></span><span>{esc(o["value"])}. {esc(o["label"])}</span></div>')
        parts.append('</div>')
    parts.append('</div>')
    return "\n".join(parts)


def main():
    with open(SCHEMA, "r", encoding="utf-8") as f:
        s = json.load(f)
    out = ['<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">',
           f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>试填 · {esc(s["title"])}</title>',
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
    out.append('<div id="submit-bar"><button id="submit" type="button">提交问卷</button></div>')
    out.append('</div>')
    out.append(SCRIPT)
    out.append('</body></html>')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print(f"pilot-form.html written, questions={len(s['questions'])} sections={len(s['sections'])}")


SCRIPT = """
<script>
(function () {
  // 极简作答状态机：单选互斥、多选累加、量表单选、文本记录；Q18 依赖 Q17=yes。
  var state = {};
  function show(id, on) {
    var el = document.getElementById('q-' + id);
    if (el) el.classList.toggle('hidden', !on);
  }
  function markDone(id) {
    var el = document.getElementById('q-' + id);
    if (el) el.classList.add('done');
  }
  function applyJump() {
    // Q18 仅在 Q17 = yes 时出现（与 survey/questionnaire.md 的跳转逻辑一致）
    var q17 = state['Q17'];
    show('Q18', q17 === 'yes');
  }
  document.querySelectorAll('.opt, .pill').forEach(function (node) {
    node.addEventListener('click', function () {
      var qid = node.getAttribute('data-qid');
      var opt = node.getAttribute('data-opt');
      var type = node.closest('.q').getAttribute('data-type');
      var group = node.closest('.q').querySelectorAll('[data-opt]');
      if (type === 'multi') {
        var cur = state[qid] || [];
        var idx = cur.indexOf(opt);
        if (idx >= 0) { cur.splice(idx, 1); node.classList.remove('on'); }
        else { cur.push(opt); node.classList.add('on'); }
        state[qid] = cur;
      } else {
        group.forEach(function (n) { n.classList.remove('on'); });
        node.classList.add('on');
        state[qid] = opt;
      }
      markDone(qid);
      if (qid === 'Q17') applyJump();
      window.__ANSWERS__ = state;
    });
  });
  document.querySelectorAll('textarea').forEach(function (ta) {
    ta.addEventListener('input', function () {
      var qid = ta.getAttribute('data-qid');
      state[qid] = ta.value;
      if (ta.value.length) markDone(qid);
      window.__ANSWERS__ = state;
    });
  });
  window.__ANSWERS__ = state;
  applyJump();
  document.getElementById('submit').addEventListener('click', function () {
    window.__SUBMITTED_AT__ = new Date().toISOString();
    document.getElementById('submit-bar').textContent = '已提交（试填用，不产生真实数据）';
  });
})();
</script>
"""


if __name__ == "__main__":
    main()
