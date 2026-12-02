#!/usr/bin/env node
/**
 * server.js - 会员空间满意度调研的局域网答题服务（单文件、无数据库、纯 Node 标准库）。
 *
 * 数据：survey/schema.json 为唯一题目来源；答卷与逐题用时落 survey-app/data/answers-<yyyymmdd>.jsonl。
 * 启动：node survey-app/server.js --port 8790 [--host 0.0.0.0] [--token <口令>]
 * 访问：http://<本机局域网 IP>:8790/ ；管理：/admin?token=<口令>
 */
const http = require("http");
const fs = require("fs");
const path = require("path");
const os = require("os");
const crypto = require("crypto");

const ROOT = path.dirname(__dirname);
const APP = __dirname;
const DATA = path.join(APP, "data");
const SCHEMA_PATH = path.join(ROOT, "survey", "schema.json");

function arg(name, def) {
  const i = process.argv.indexOf("--" + name);
  return i > 0 && process.argv[i + 1] ? process.argv[i + 1] : def;
}

const PORT = parseInt(arg("port", "8790"), 10);
const HOST = arg("host", "0.0.0.0");
const TOKEN = arg("token", process.env.SURVEY_ADMIN_TOKEN || "");

if (!fs.existsSync(DATA)) fs.mkdirSync(DATA, { recursive: true });

function loadSchema() {
  return JSON.parse(fs.readFileSync(SCHEMA_PATH, "utf8"));
}

function todayFile() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, "0");
  return path.join(DATA, "answers-" + d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()) + ".jsonl");
}

function appendJsonl(file, obj) {
  fs.appendFileSync(file, JSON.stringify(obj) + "\n", { encoding: "utf8" });
}

function readAll() {
  const rows = [];
  for (const f of fs.readdirSync(DATA)) {
    if (!f.startsWith("answers-") || !f.endsWith(".jsonl")) continue;
    for (const line of fs.readFileSync(path.join(DATA, f), "utf8").split("\n")) {
      if (!line.trim()) continue;
      try { rows.push(JSON.parse(line)); } catch (e) { /* 跳过坏行不中断统计 */ }
    }
  }
  return rows;
}

function send(res, code, body, type) {
  const buf = Buffer.isBuffer(body) ? body : Buffer.from(String(body), "utf8");
  res.writeHead(code, { "Content-Type": type || "text/plain; charset=utf-8", "Content-Length": buf.length, "Cache-Control": "no-store" });
  res.end(buf);
}

function sendJson(res, code, obj) {
  send(res, code, JSON.stringify(obj), "application/json; charset=utf-8");
}

function readBody(req, limit) {
  return new Promise((resolve, reject) => {
    let size = 0; const chunks = [];
    req.on("data", (c) => {
      size += c.length;
      if (size > (limit || 256 * 1024)) { reject(new Error("body too large")); req.destroy(); return; }
      chunks.push(c);
    });
    req.on("end", () => resolve(Buffer.concat(chunks).toString("utf8")));
    req.on("error", reject);
  });
}

/** 只暴露答题需要的字段，不下发 analysis / field / jump_logic 等内部口径。 */
function publicSchema(s) {
  return {
    title: s.title,
    intro: s.intro,
    est_minutes: s.est_minutes,
    sections: s.sections,
    questions: s.questions.map((q) => ({
      id: q.id, order: q.order, section: q.section, type: q.type, required: !!q.required,
      text: q.text,
      options: (q.options || []).map((o, i) => ({ value: o.value, label: o.label, letter: String.fromCharCode(65 + i) }))
    }))
  };
}

function validateAnswers(schema, answers) {
  const errs = [];
  for (const q of schema.questions) {
    const v = answers[q.id];
    const empty = v === undefined || v === null || v === "" || (Array.isArray(v) && v.length === 0);
    if (empty) { if (q.required) errs.push({ id: q.id, msg: "必答未填" }); continue; }
    const allowed = (q.options || []).map((o) => o.value);
    if (q.type === "text") {
      if (typeof v !== "string") errs.push({ id: q.id, msg: "题型不符" });
      continue;
    }
    if (q.type === "multi") {
      if (!Array.isArray(v)) { errs.push({ id: q.id, msg: "多选需为数组" }); continue; }
      for (const item of v) if (!allowed.includes(item)) errs.push({ id: q.id, msg: "选项非法：" + item });
      continue;
    }
    if (!allowed.includes(v)) errs.push({ id: q.id, msg: "选项非法：" + v });
  }
  return errs;
}
function stats(rows) {
  const out = { total: 0, by_taker: {}, avg_seconds: null, by_question: {}, nps: null };
  out.total = rows.length;
  if (!rows.length) return out;
  const perTaker = new Map();
  for (const r of rows) {
    const k = r.taker_id || "(未填写)";
    perTaker.set(k, (perTaker.get(k) || 0) + 1);
  }
  out.by_taker = Object.fromEntries(perTaker);
  const durs = rows.map((r) => r.duration_seconds).filter((x) => typeof x === "number");
  if (durs.length) out.avg_seconds = Math.round(durs.reduce((a, b) => a + b, 0) / durs.length);
  const schema = loadSchema();
  for (const q of schema.questions) {
    if (q.type === "text") continue;
    const counts = {};
    for (const r of rows) {
      const v = r.answers ? r.answers[q.id] : undefined;
      const vs = Array.isArray(v) ? v : (v === undefined ? [] : [v]);
      for (const one of vs) counts[one] = (counts[one] || 0) + 1;
    }
    out.by_question[q.id] = { order: q.order, counts };
  }
  const npsQ = schema.questions.find((q) => q.field === "nps_score");
  if (npsQ) {
    let prom = 0, det = 0, n = 0;
    for (const r of rows) {
      const v = r.answers ? r.answers[npsQ.id] : undefined;
      const num = v === undefined ? NaN : Number(v);
      if (!Number.isFinite(num)) continue;
      n += 1;
      if (num >= 9) prom += 1; else if (num <= 6) det += 1;
    }
    out.nps = n ? { n, promoters: prom, detractors: det, value: Math.round(((prom - det) / n) * 1000) / 10 } : null;
  }
  return out;
}

function quoteText(t) {
  return String(t == null ? "" : t).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function escapeAttr(v) { return quoteText(v); }

const MIME = { ".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8", ".png": "image/png", ".md": "text/markdown; charset=utf-8" };

function serveStatic(res, rel) {
  const file = path.join(APP, rel);
  if (!file.startsWith(APP) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) return send(res, 404, "not found");
  return send(res, 200, fs.readFileSync(file), MIME[path.extname(file)] || "application/octet-stream");
}

const TAKERS = new Set(["pilot-1", "pilot-2", "pilot-3", "pilot-4", "guest"]);

function handle(req, res) {
  const url = new URL(req.url, "http://" + (req.headers.host || "0.0.0.0:" + PORT));
  const p = url.pathname;
  const method = req.method;

  if (method === "GET" && (p === "/" || p === "/index.html")) return serveStatic(res, "public/index.html");
  if (method === "GET" && p.startsWith("/static/")) return serveStatic(res, path.join("public", p.replace("/static/", "")));
  if (method === "GET" && p === "/api/schema") return sendJson(res, 200, publicSchema(loadSchema()));

  if (method === "POST" && p === "/api/answer") {
    return readBody(req).then((raw) => {
      let body;
      try { body = JSON.parse(raw || "{}"); } catch (e) { return sendJson(res, 400, { ok: false, error: "bad json" }); }
      const schema = loadSchema();
      const errs = validateAnswers(schema, body.answers || {});
      if (errs.length) return sendJson(res, 400, { ok: false, error: "validation_failed", details: errs });
      const now = new Date();
      const taker = TAKERS.has(body.taker_id) ? body.taker_id : "guest";
      const rec = {
        submission_id: crypto.randomUUID(),
        taker_id: taker,
        taker_note: typeof body.taker_note === "string" ? body.taker_note.slice(0, 120) : "",
        started_at: body.started_at || null,
        submitted_at: now.toISOString(),
        duration_seconds: typeof body.duration_seconds === "number" ? Math.round(body.duration_seconds) : null,
        answers: body.answers || {},
        timings: body.timings || {},
        client: { ua: (req.headers["user-agent"] || "").slice(0, 200), ip: req.socket.remoteAddress }
      };
      appendJsonl(todayFile(), rec);
      appendJsonl(path.join(DATA, "events.jsonl"), { kind: "submit", submission_id: rec.submission_id, taker_id: taker, at: rec.submitted_at, duration_seconds: rec.duration_seconds });
      return sendJson(res, 200, { ok: true, submission_id: rec.submission_id, taker_id: taker, duration_seconds: rec.duration_seconds });
    }).catch((e) => sendJson(res, 400, { ok: false, error: String(e.message || e) }));
  }

  if (method === "POST" && p === "/api/progress") {
    return readBody(req).then((raw) => {
      let body; try { body = JSON.parse(raw || "{}"); } catch (e) { body = {}; }
      appendJsonl(path.join(DATA, "events.jsonl"), { kind: "progress", taker_id: body.taker_id || "guest", at: new Date().toISOString(), answered: body.answered || 0, timings: body.timings || {} });
      return sendJson(res, 200, { ok: true });
    }).catch((e) => sendJson(res, 400, { ok: false, error: String(e) }));
  }

  if (method === "GET" && p === "/api/export.csv") {
    if (!TOKEN || url.searchParams.get("token") !== TOKEN) return send(res, 403, "forbidden");
    const schema = loadSchema();
    const rows = readAll().filter((r) => r.submission_id);
    const head = ["submission_id", "taker_id", "started_at", "submitted_at", "duration_seconds"].concat(schema.questions.map((q) => q.id));
    const lines = [head.join(",")];
    for (const r of rows) {
      const cells = [r.submission_id, r.taker_id, r.started_at || "", r.submitted_at, r.duration_seconds == null ? "" : r.duration_seconds];
      for (const q of schema.questions) {
        const v = r.answers ? r.answers[q.id] : undefined;
        const s = Array.isArray(v) ? v.join("|") : (v == null ? "" : String(v));
        cells.push('"' + s.replace(/"/g, '""') + '"');
      }
      lines.push(cells.join(","));
    }
    res.writeHead(200, { "Content-Type": "text/csv; charset=utf-8", "Content-Disposition": 'attachment; filename="answers.csv"' });
    return res.end("\ufeff" + lines.join("\r\n"));
  }

  if (method === "GET" && p === "/admin") {
    if (!TOKEN || url.searchParams.get("token") !== TOKEN) return send(res, 403, "forbidden");
    const rows = readAll().filter((r) => r.submission_id);
    const st = stats(rows);
    const list = rows.map((r) => "<tr><td>" + quoteText(r.taker_id) + "</td><td>" + quoteText(r.submitted_at) + "</td><td>" + (r.duration_seconds == null ? "" : r.duration_seconds) + "</td><td>" + quoteText(r.submission_id.slice(0, 8)) + "</td></tr>").join("");
    const html = "<!doctype html><meta charset=utf-8><title>答卷汇总</title>" +
      "<style>body{font:14px/1.7 system-ui;margin:24px}table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:4px 10px}</style>" +
      "<h2>答卷汇总</h2><p>合计 " + st.total + " 份；平均用时 " + (st.avg_seconds == null ? "-" : st.avg_seconds + " 秒") +
      "；答题人分布 " + quoteText(JSON.stringify(st.by_taker)) +
      "；NPS " + (st.nps ? st.nps.value + "（n=" + st.nps.n + "，推荐者 " + st.nps.promoters + "，贬损者 " + st.nps.detractors + "）" : "-") + "</p>" +
      "<p><a href=\"/api/export.csv?token=" + encodeURIComponent(TOKEN) + "\">下载 CSV</a></p>" +
      "<table><tr><th>答题人</th><th>提交时间</th><th>用时(秒)</th><th>编号</th></tr>" + list + "</table>";
    return send(res, 200, html, "text/html; charset=utf-8");
  }

  return send(res, 404, "not found");
}

http.createServer(handle).listen(PORT, HOST, () => {
  const ips = [];
  for (const [name, addrs] of Object.entries(os.networkInterfaces())) {
    for (const a of addrs || []) if (a.family === "IPv4" && !a.internal) ips.push(a.address + " (" + name + ")");
  }
  console.log("SURVEY_APP listening on http://" + HOST + ":" + PORT);
  for (const ip of ips) console.log("LAN: http://" + ip.split(" ")[0] + ":" + PORT + "/");
  if (TOKEN) console.log("ADMIN: /admin?token=***（口令见启动参数）");
  else console.log("ADMIN: 未设置 --token，汇总与导出接口关闭");
});