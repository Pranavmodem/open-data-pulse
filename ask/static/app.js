const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...children) => { const n = Object.assign(document.createElement(tag), props); n.append(...children); return n; };
const day = (iso) => new Date(iso + "T00:00Z").toLocaleDateString("en-US", { timeZone: "UTC", month: "long", day: "numeric", year: "numeric" });
const show = (v) => v === null ? "unknown" : typeof v === "number" ? v.toLocaleString("en-US", { maximumFractionDigits: 4 }) : Array.isArray(v) ? v.map(show).join(", ") : /^\d{4}-\d{2}-\d{2}$/.test(v) ? day(v) : String(v);

// Everything from the server goes in as text, never as HTML: feed titles are written by strangers.
function render(question, a) {
  const card = el("article", { className: "answer " + a.status });
  card.append(el("p", { className: "asked", textContent: question }), el("p", { className: "said", textContent: a.text }));
  if (a.status === "answered") {
    if (a.rows.length > 1) {
      const head = el("tr", {}, ...a.columns.map((c) => el("th", { textContent: c.replaceAll("_", " ") })));
      const body = a.rows.map((r) => el("tr", {}, ...r.map((v) => el("td", { textContent: show(v), className: typeof v === "number" ? "n" : "" }))));
      card.append(el("div", { className: "scroll" }, el("table", {}, el("thead", {}, head), el("tbody", {}, ...body))));
      if (a.truncated) card.append(el("p", { className: "caveat", textContent: `Showing the first ${a.rows.length} rows.` }));
    }
    for (const c of a.caveats) card.append(el("p", { className: "caveat", textContent: c }));
    if (a.citations.length) {
      const more = a.cited_rows > a.citations.length ? `Source records (first ${a.citations.length} of ${a.cited_rows.toLocaleString("en-US")})` : "Source records";
      const links = a.citations.map((c) => { const [table, d, line] = c.row_id.split("/"); return el("li", {}, el("a", { href: c.url, textContent: table === "runs" ? `run manifest, ${day(d)}` : `${table}, ${day(d)}, line ${line}` })); });
      card.append(el("div", { className: "cites" }, el("h3", { textContent: more }), el("ul", {}, ...links)));
    }
  }
  if (a.sql) card.append(el("details", {}, el("summary", { textContent: a.source === "reference" ? "The query, prepared in advance" : "The query it ran" }), el("pre", { textContent: a.sql })));
  $("out").replaceChildren(card);
}

function say(question, text) { render(question, { status: "refused", text, sql: null }); }

async function ask(question) {
  const button = $("form").querySelector("button");
  button.disabled = true; button.textContent = "Asking"; $("out").setAttribute("aria-busy", "true");
  try {
    const r = await fetch("/api/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question }) });
    const body = await r.json();
    r.ok ? render(question, body) : say(question, typeof body.detail === "string" ? body.detail : "Ask a shorter question.");
  } catch { say(question, "The server didn't answer. Check your connection and try again."); }
  button.disabled = false; button.textContent = "Ask"; $("out").removeAttribute("aria-busy");
}

function scores(s) {
  const box = $("score-body");
  if (!s) return box.append(el("p", { textContent: "Not measured yet. There are 60 labeled questions, 20 of which the data can't answer. The scores will appear here, mistakes included, once the model has been run on them." }));
  const m = s.summary, of = ([a, b]) => `${a} of ${b}`;
  box.append(
    el("p", { textContent: `${s.model} was tested on ${m.questions} labeled questions over a frozen copy of the data.` }),
    el("table", {}, el("tbody", {}, ...[["Answered correctly", of(m.answers_right)], ["Refused when the data can't answer", of(m.refusals_right)], ["Right answers citing only the right records", of(m.citations_right)]].map(([k, v]) => el("tr", {}, el("td", { textContent: k }), el("td", { textContent: v, className: "n" }))))));
  box.append(el("p", { className: "caveat" }, el("a", { href: "https://github.com/Pranavmodem/open-data-pulse/tree/main/ask/evals", textContent: "See every question, answer and mistake" })));
}

const setTheme = (t) => { document.documentElement.dataset.theme = t; $("theme").textContent = t === "night" ? "Day" : "Night"; try { localStorage.setItem("theme", t); } catch {} };
$("theme").onclick = () => setTheme(document.documentElement.dataset.theme === "night" ? "day" : "night");
try { setTheme(localStorage.getItem("theme") || "day"); } catch { setTheme("day"); }
$("form").onsubmit = (e) => { e.preventDefault(); const q = $("q").value.trim(); if (q) ask(q); };
fetch("/api/meta").then((r) => r.json()).then((m) => {
  $("span").textContent = `${m.snapshots} daily snapshots of 21 public feeds, from ${day(m.first_day)} to ${day(m.last_day)}.`;
  $("mode").hidden = m.live;
  $("examples").append(...m.examples.map((q) => el("li", {}, el("button", { type: "button", textContent: q, onclick: () => { $("q").value = q; ask(q); } }))));
  scores(m.scores);
});
