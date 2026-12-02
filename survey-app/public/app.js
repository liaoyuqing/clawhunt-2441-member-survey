(function () {
  "use strict";
  var schema = null, taker = "guest", takerNote = "", startedAt = null, timer = null;
  var timings = {};          // qid -> {first_shown_ms, first_answer_ms, answered_ms}
  var answers = {};
  var shownAt = {};

  function $(id) { return document.getElementById(id); }

  function nowMs() { return Date.now(); }

  function pad(n) { return String(n).padStart(2, "0"); }

  function fmtClock(ms) { var s = Math.floor(ms / 1000); return pad(Math.floor(s / 60)) + ":" + pad(s % 60); }

  function sectionTitle(code) {
    var sec = (schema.sections || []).find(function (s) { return s.code === code; });
    return sec ? sec.title : code;
  }

  /** 页面级跳转：Q17（resources_gained）选「否」或「不确定」时隐藏 Q18。 */
  function isVisible(q) {
    var prev = schema.questions.find(function (x) { return x.order === q.order - 1; });
    if (!prev || !prev.id) return true;
    if (q.order === 18 && prev.field === "resources_gained") {
      var v = answers[prev.id];
      return v === "yes";
    }
    return true;
  }

  function markShown(qid) {
    if (!shownAt[qid]) shownAt[qid] = nowMs();
    if (!timings[qid]) timings[qid] = { first_shown_ms: shownAt[qid], first_answer_ms: null, answered_ms: null };
    else if (!timings[qid].first_shown_ms) timings[qid].first_shown_ms = shownAt[qid];
  }

  function markAnswered(qid) {
    var t = timings[qid] || (timings[qid] = { first_shown_ms: nowMs(), first_answer_ms: null, answered_ms: null });
    if (!t.first_answer_ms) t.first_answer_ms = nowMs();
    t.answered_ms = nowMs();
  }

  function answeredCount() {
    return schema.questions.filter(function (q) {
      if (!isVisible(q)) return false;
      var v = answers[q.id];
      if (v === undefined || v === null || v === "") return false;
      if (Array.isArray(v)) return v.length > 0;
      return true;
    }).length;
  }

  function visibleCount() { return schema.questions.filter(isVisible).length; }

  function refreshProgress() {
    $("progress").textContent = answeredCount() + " / " + visibleCount();
    var pct = visibleCount() ? Math.round((answeredCount() / visibleCount()) * 100) : 0;
    $("barfill").style.width = pct + "%";
  }

  function setAnswer(q, value, box) {
    answers[q.id] = value;
    markAnswered(q.id);
    if (box) {
      var siblings = box.parentNode.querySelectorAll(".opt");
      siblings.forEach(function (el) { el.classList.remove("picked"); });
      if (q.type === "multi") {
        var chosen = (answers[q.id] || []);
        siblings.forEach(function (el) {
          var inp = el.querySelector("input");
          if (inp && chosen.indexOf(inp.value) >= 0) el.classList.add("picked");
        });
      } else {
        box.classList.add("picked");
      }
    }
    // 跳转题一致性：Q17 改为「否/不确定」时，清掉 Q18 的答案与计时，避免被跳过的题仍进入提交数据
    if (q.order === 17 && value !== "yes") {
      var q18 = schema.questions.find(function (x) { return x.order === 18; });
      if (q18) { delete answers[q18.id]; delete timings[q18.id]; }
    }
    refreshProgress();
    if (q.order === 17) renderJumped();
    try { localStorage.setItem("survey_answers_v1", JSON.stringify({ answers: answers, timings: timings })); } catch (e) {}
    scheduleProgress();
  }

  var progressTimer = null;
  function scheduleProgress() {
    if (progressTimer) clearTimeout(progressTimer);
    progressTimer = setTimeout(function () {
      fetch("/api/progress", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ taker_id: taker, answered: answeredCount(), timings: timings }) }).catch(function () {});
    }, 1500);
  }

  function renderJumped() {
    var q18 = schema.questions.find(function (q) { return q.order === 18; });
    if (!q18) return;
    var el = document.getElementById("q-" + q18.id);
    if (!el) return;
    var vis = isVisible(q18);
    el.classList.toggle("hide", !vis);
    var note = el.querySelector(".jump");
    if (note) note.textContent = vis ? "" : "（上一题答「否 / 不确定」，本题按规则跳过）";
    refreshProgress();
  }

  function buildQuestion(q) {
    var box = document.createElement("div");
    box.className = "q";
    box.id = "q-" + q.id;

    var h = document.createElement("h3");
    var sec = document.createElement("span");
    sec.className = "sec";
    sec.textContent = sectionTitle(q.section);
    h.appendChild(sec);
    h.appendChild(document.createTextNode(q.order + "、" + q.text));
    if (q.required) {
      var req = document.createElement("span");
      req.className = "req";
      req.textContent = "＊必答";
      h.appendChild(req);
    }
    box.appendChild(h);

    var note = document.createElement("div");
    note.className = "jump";
    box.appendChild(note);

    if (q.type === "text") {
      var ta = document.createElement("textarea");
      ta.setAttribute("data-hint", "选填，可留空");
      ta.addEventListener("input", function () { setAnswer(q, ta.value, null); });
      box.appendChild(ta);
    } else {
      var wrap = document.createElement("div");
      wrap.className = q.type === "scale" ? "scale" : "opts";
      q.options.forEach(function (o) {
        var label = document.createElement("label");
        label.className = "opt";
        var inp = document.createElement("input");
        inp.type = q.type === "multi" ? "checkbox" : "radio";
        inp.name = "q_" + q.id;
        inp.value = o.value;
        inp.addEventListener("change", function () {
          if (q.type === "multi") {
            var arr = answers[q.id] ? answers[q.id].slice() : [];
            var i = arr.indexOf(o.value);
            if (inp.checked && i < 0) arr.push(o.value);
            if (!inp.checked && i >= 0) arr.splice(i, 1);
            setAnswer(q, arr, label);
          } else {
            setAnswer(q, o.value, label);
          }
        });
        var txt = document.createElement("span");
        txt.textContent = o.letter + "." + o.label;
        label.appendChild(inp);
        label.appendChild(txt);
        wrap.appendChild(label);
      });
      box.appendChild(wrap);
    }
    return box;
  }

  function renderAll() {
    var form = $("form");
    form.innerHTML = "";
    schema.questions.forEach(function (q) { form.appendChild(buildQuestion(q)); });
    schema.questions.forEach(function (q) { if (isVisible(q)) markShown(q.id); });
    renderJumped();
    refreshProgress();
  }

  function validate() {
    var errs = [];
    schema.questions.forEach(function (q) {
      if (!isVisible(q)) return;
      var v = answers[q.id];
      var empty = v === undefined || v === null || v === "" || (Array.isArray(v) && v.length === 0);
      if (empty && q.required) errs.push(q.order + "、" + q.text);
    });
    return errs;
  }

  function tick() {
    if (!startedAt) return;
    $("clock").textContent = fmtClock(nowMs() - startedAt);
  }

  function start() {
    taker = $("taker").value;
    takerNote = $("taker-note").value.trim();
    startedAt = nowMs();
    $("gate").hidden = true;
    $("form").hidden = false;
    $("actions").hidden = false;
    renderAll();
    timer = setInterval(tick, 1000);
    tick();
  }

  function submit() {
    var errs = validate();
    if (errs.length) {
      $("err").textContent = "还有必答题未完成：" + errs.slice(0, 3).join("；") + (errs.length > 3 ? " 等 " + errs.length + " 题" : "");
      var first = document.getElementById("q-" + schema.questions.filter(function (q) { return String(q.order) === errs[0].split("、")[0]; })[0].id);
      if (first) first.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }
    $("err").textContent = "";
    $("submit").disabled = true;
    var plain = {};
    schema.questions.forEach(function (q) { if (isVisible(q)) plain[q.id] = answers[q.id] === undefined ? null : answers[q.id]; });
    var payload = {
      taker_id: taker, taker_note: takerNote,
      started_at: new Date(startedAt).toISOString(),
      duration_seconds: Math.round((nowMs() - startedAt) / 1000),
      answers: plain, timings: timings
    };
    fetch("/api/answer", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (res) {
        if (!res.ok) {
          $("submit").disabled = false;
          $("err").textContent = "提交失败：" + (res.j.error || "未知错误");
          return;
        }
        clearInterval(timer);
        localStorage.removeItem("survey_answers_v1");
        $("form").hidden = true;
        $("actions").hidden = true;
        $("done").hidden = false;
        $("done-meta").textContent = "用时 " + fmtClock(payload.duration_seconds * 1000) + "，编号 " + res.j.submission_id.slice(0, 8) + "。";
      })
      .catch(function () { $("submit").disabled = false; $("err").textContent = "提交失败：网络中断，请重试"; });
  }

  fetch("/api/schema").then(function (r) { return r.json(); }).then(function (s) {
    schema = s;
    $("title").textContent = s.title;
    $("intro").textContent = s.intro + "（预计 " + s.est_minutes + " 分钟）";
    $("progress").textContent = "0 / " + s.questions.length;
  });

  $("start").addEventListener("click", start);
  $("submit").addEventListener("click", submit);
})();