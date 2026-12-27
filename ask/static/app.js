const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...children) => { const n = Object.assign(document.createElement(tag), props); n.append(...children); return n; };
const svg = (tag, attrs) => { const n = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const k in attrs) n.setAttribute(k, attrs[k]); return n; };
const day = (iso, month = "long") => new Date(iso + "T00:00Z").toLocaleDateString("en-US", { timeZone: "UTC", month, day: "numeric", ...(month === "long" && { year: "numeric" }) });
const show = (v) => v === null ? "unknown" : typeof v === "number" ? v.toLocaleString("en-US", { maximumFractionDigits: 4 }) : Array.isArray(v) ? v.map(show).join(", ") : /^\d{4}-\d{2}-\d{2}$/.test(v) ? day(v) : String(v);
const short = (v) => Math.abs(v) >= 1e6 ? v.toLocaleString("en-US", { notation: "compact", maximumFractionDigits: 1 }) : show(v);
const CATEGORY = { "AI and agents": "ai", "Data engineering": "data", "Tech pulse": "tech", "World signals": "world" }, colorOf = {};
const REPO = "https://github.com/Pranavmodem/open-data-pulse";

// Everything from the server goes in as text, never as HTML: feed titles are written by strangers.
function render(question, a) {
  const table0 = a.citations?.[0]?.row_id.split("/")[0];
  const card = el("article", { className: `${a.status} ${colorOf[table0] || ""}` });
  card.append(el("p", { className: "asked", textContent: question }), el("p", { className: "said", textContent: a.text }));
  if (a.status === "answered") {
    if (a.show_table) card.append(table(a));
    if (a.truncated) card.append(el("p", { className: "caveat", textContent: `Showing the first ${a.rows.length} rows.` }));
    for (const c of a.caveats) card.append(el("p", { className: "caveat", textContent: c }));
  }
  const proof = el("div", { className: "proof" });
  if (a.citations?.length) {
    const more = a.cited_rows > a.citations.length ? `First ${a.citations.length} of ${show(a.cited_rows)} source records` : "Source records";
    proof.append(el("div", {}, el("h3", { textContent: more }), el("ul", {}, ...a.citations.map((c) => {
      const [name, d, line] = c.row_id.split("/");
      return el("li", {}, el("a", { href: c.url, title: name, textContent: name === "runs" ? `${day(d, "short")}, ${line}` : `${day(d, "short")}, line ${line}` }));
    }))));
  }
  if (a.sql) proof.append(el("div", {}, el("h3", { textContent: a.source === "reference" ? "The query, prepared in advance" : "The query it ran" }), el("pre", { textContent: a.sql })));
  if (proof.children.length) card.append(proof);
  $("out").replaceChildren(card);
}

function table(a) {
  const num = a.columns.findIndex((_, i) => a.rows.every((r) => typeof r[i] === "number"));
  const top = num < 0 ? 0 : Math.max(...a.rows.map((r) => r[num]));
  const bars = top > 0 && a.rows.every((r) => r[num] >= 0);
  const head = el("tr", {}, ...a.columns.map((c) => el("th", { textContent: c === "dt" ? "day" : c.replaceAll("_", " ") })), ...(bars ? [el("th", { ariaHidden: "true" })] : []));
  const body = a.rows.map((r) => {
    const row = el("tr", {}, ...r.map((v) => el("td", { textContent: show(v), className: typeof v === "number" ? "n" : "" })));
    if (bars) { const i = el("i"); i.style.width = `${(100 * r[num]) / top}%`; row.append(el("td", { className: "b", ariaHidden: "true" }, i)); }
    return row;
  });
  return el("div", { className: "scroll" }, el("table", { className: "result" }, el("thead", {}, head), el("tbody", {}, ...body)));
}

// Without a server, only the prepared answers are here. Offer the closest ones to anything else.
const key = (q) => q.trim().replace(/\s+/g, " ").toLowerCase(), words = (q) => new Set(key(q).match(/[a-z0-9]{3,}/g));
let answers = null;
function lookUp(question) {
  const found = answers.get(key(question));
  if (found) return render(question, found);
  const asked = words(question), overlap = (q) => { const w = words(q); return [...asked].filter((x) => w.has(x) && !COMMON.has(x)).length / Math.sqrt(w.size); };
  const close = [...answers.values()].map((a) => [overlap(a.question), a.question]).filter(([n]) => n > 0).sort((a, b) => b[0] - a[0]).slice(0, 4);
  render(question, { status: "refused", text: close.length ? "That one isn't prepared. The closest questions are:" : "That one isn't prepared. Pick a question from the list, or click a feed." });
  $("out").firstChild.append(el("ul", { className: "close" }, ...close.map(([, q]) => el("li", {}, el("button", { type: "button", textContent: q, onclick: () => ask(q) })))));
}
const COMMON = new Set("the and was were how many what which did does that this had have has for from with are any all most".split(" "));

async function ask(question) {
  if (answers) { $("q").value = question; lookUp(question); return reveal(); }
  const button = $("form").querySelector(".row button");
  $("q").value = question; button.disabled = true; button.textContent = "Asking"; $("out").setAttribute("aria-busy", "true");
  const say = (text) => render(question, { status: "refused", text });
  try {
    const r = await fetch("api/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question }) });
    const body = await r.json();
    r.ok ? render(question, body) : say(typeof body.detail === "string" ? body.detail : "Ask a shorter question.");
  } catch { say("The server didn't answer. Check your connection and try again."); }
  button.disabled = false; button.textContent = "Ask"; $("out").removeAttribute("aria-busy");
  reveal();
}

function reveal() {
  if ($("out").getBoundingClientRect().top < 0 || $("out").getBoundingClientRect().top > innerHeight) $("form").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}

function board(m) {
  const days = Array.from({ length: m.feeds[0].series.length }, (_, i) => new Date(Date.parse(m.first_day) + i * 864e5).toISOString().slice(0, 10));
  const last = days.length - 1, updates = [];
  for (const f of m.feeds) {
    const value = el("span", { className: "v" }), top = Math.max(...f.series), low = Math.min(...f.series.filter((v) => v !== null));
    const base = low > top * 0.6 ? low - (top - low) * 0.25 : 0; // a series that barely moves needs a closer look
    const chart = svg("svg", { viewBox: `0 0 ${days.length} 40`, preserveAspectRatio: "none", "aria-hidden": "true" });
    const bars = f.series.map((v, i) => { const h = v === null ? 0 : Math.max(1, (38 * (v - base)) / (top - base || 1)); const r = svg("rect", { x: i + 0.08, width: 0.84, y: 40 - h, height: h }); chart.append(r); return r; });
    const label = el("span", { className: "l", textContent: f.label }), headline = el("span", { className: "h" });
    const tile = el(f.question ? "button" : "div", { className: `tile ${CATEGORY[f.category]}`, title: f.question ? `Ask: ${f.question}` : f.about }, el("span", { className: "t", textContent: f.title }), value, label, headline, chart);
    if (f.question) { tile.type = "button"; tile.onclick = () => ask(f.question); }
    chart.addEventListener("pointermove", (e) => { const b = chart.getBoundingClientRect(); setDay(Math.min(last, Math.max(0, Math.floor(((e.clientX - b.left) / b.width) * days.length)))); });
    $("wall").append(tile);
    updates.push((i, was) => { bars[was]?.classList.remove("on"); bars[i].classList.add("on"); value.textContent = f.series[i] === null ? "No data" : short(f.series[i]) + f.unit; headline.textContent = f.headlines[i]; });
  }
  $("wall").addEventListener("pointerleave", () => setDay(last));

  const grid = $("grid"), columns = days.map(() => []);
  grid.style.gridTemplateColumns = `minmax(130px, 230px) repeat(${days.length}, minmax(0, 1fr))`;
  for (const f of m.feeds) {
    grid.append(el("span", { className: "name", textContent: f.title }));
    f.status.forEach(([state, rows], i) => {
      const cell = el("a", { className: `${state} ${CATEGORY[f.category]}`, title: `${f.title}, ${day(days[i])}: ${state === "ok" ? `${show(rows)} rows` : { failed: "failed", empty: "nothing to save", missing: "never ran" }[state]}`, tabIndex: -1 });
      if (state === "ok") cell.href = `${REPO}/blob/main/data/${f.name}/dt=${days[i]}/data.jsonl`;
      columns[i].push(cell); grid.append(cell);
    });
  }
  grid.append(el("span"));
  days.forEach((d, i) => { const n = el("span", { className: "d", textContent: i % 7 === 0 ? day(d, "short") : "" }); n.style.overflow = "visible"; n.style.width = "0"; grid.append(n); });

  let now = -1;
  function setDay(i) {
    if (i === now) return;
    updates.forEach((u) => u(i, now)); columns[now]?.forEach((c) => c.classList.remove("on")); columns[i].forEach((c) => c.classList.add("on"));
    now = i; $("day").value = i; $("day-name").textContent = day(days[i]);
  }
  $("day").max = last; $("day").oninput = (e) => setDay(+e.target.value);
  setDay(last);
}

function scores(s) {
  const box = $("score-body");
  if (!s) return box.append(el("p", { textContent: "Not measured yet. There are 60 labeled questions, and the data can't answer 20 of them. The model's scores will appear here, mistakes included, once it has been run on them." }));
  const m = s.summary;
  for (const [text, [a, b]] of [["answered correctly", m.answers_right], ["rightly refused", m.refusals_right], ["cited only the right records", m.citations_right]]) box.append(el("div", {}, el("strong", { textContent: `${a} of ${b}` }), text));
  box.append(el("p", {}, `One run of ${s.model} on ${day(s.ran_at.slice(0, 10))}. The ${m.questions} test questions are clear ones, drafted with Claude's help and not yet reviewed by a person, so expect mistakes on vaguer questions. `, el("a", { href: `${REPO}/tree/main/ask/evals`, textContent: "See every question and answer" })));
}

const setTheme = (t) => { document.documentElement.dataset.theme = t; $("theme").textContent = t === "night" ? "Day" : "Night"; try { localStorage.setItem("theme", t); } catch {} };
$("theme").onclick = () => setTheme(document.documentElement.dataset.theme === "night" ? "day" : "night");
try { setTheme(localStorage.getItem("theme") || "day"); } catch { setTheme("day"); }
$("form").onsubmit = (e) => { e.preventDefault(); const q = $("q").value.trim(); if (q) ask(q); };
fetch(document.body.dataset.from).then((r) => r.json()).then((m) => {
  if (m.answers) answers = new Map(Object.entries(m.answers).map(([q, a]) => [key(q), a]));
  $("count").textContent = m.prepared.length;
  if (!m.live) $("ask-label").textContent = "Pick a question about these 21 feeds";
  $("totals").textContent = `${show(m.rows)} rows from ${m.feeds.length} public feeds, ${m.snapshots} daily snapshots`;
  $("mode").hidden = m.live;
  $("prepared").append(...m.prepared.map((q) => el("option", { value: q })));
  $("examples").append(...m.examples.map((q) => el("li", {}, el("button", { type: "button", textContent: q, onclick: () => ask(q) }))));
  for (const f of m.feeds) colorOf[f.name] = CATEGORY[f.category];
  render(m.opening.question, m.opening); board(m); scores(m.scores);
});
