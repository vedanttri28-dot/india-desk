/* Side by side: any number of funds or companies on the same measures, and every pair against each other. Records come from sides.py, the pairing is done here. */
"use strict";
{
const {$, esc, none, num, sg, tone, FILE, srcs, chips, pick, box, empty, asked, ask, S, put, VIEW, list, plot, fc, mon, plur, sorters} = INS;
const kind = () => S("sd.kind", "funds"), KEY = () => kind() === "companies" ? "sd.c" : "sd.f", chosen = D => D.items.map(x => x.id);
const cr = v => none(v) ? "–" : v >= 1e5 ? `₹${num(v / 1e5, 2)} lakh crore` : `₹${Math.round(v).toLocaleString("en-IN")} crore`, pc = (v, d = 1) => none(v) ? "–" : `${num(v, d)}%`, sp = (v, d = 1) => none(v) ? "–" : `${sg(v, d)}%`, tx = v => none(v) ? "–" : `${num(v, 1)} times`, pts = v => none(v) ? "–" : sg(v, 1);
const w2 = v => v ? pc(v, 2) : "–";
const dot = i => `<i class="sdd" style="background:${fc(i)}"></i>`, VS = D => D.items.map((x, i) => ({...x, i}));
/* measure: [key, name, how it is written, which way is better (1 more, -1 less, 0 neither), a note] */
const ROWS = {funds: [["Returns, direct plan, a year", [["y1", "One year", pc, 1], ["y3", "Three years", pc, 1], ["y5", "Five years", pc, 1], ["y10", "Ten years", pc, 1]]],
    ["Ahead of its own benchmark, points a year", [["g1", "One year", pts, 1], ["g3", "Three years", pts, 1], ["g5", "Five years", pts, 1], ["g10", "Ten years", pts, 1]]],
    ["Risk, over the last three years", [["fall", "Deepest fall, month end to month end", sp, 1], ["worst", "Worst month", sp, 1], ["swing", "Usual monthly swing", pc, -1]]],
    ["How it is built", [["size", "Size", cr, 0], ["n", "Shares held", v => none(v) ? "–" : num(v, 0), 0], ["ten", "In the ten largest", pc, 0], ["large", "Large companies", pc, 0], ["mid", "Middle sized", pc, 0], ["small", "Small", pc, 0], ["churn", "Swapped for other shares in a year", v => pc(v, 0), 0]]],
    ["What it owns, on average", [["pe", "Price to profit", tx, 0], ["roce", "Return on capital", pc, 0], ["grow", "Sales growth, five years", pc, 0], ["yoy", "Sales growth, newest quarter", pc, 0]]]],
  companies: [["Price", [["mcap", "Size", cr, 0], ["pe", "Price to profit", tx, -1], ["pb", "Price to book", tx, -1], ["ev", "Value to operating profit", tx, -1], ["high", "Below its year's high", sp, 0]]],
    ["The share, a year", [["r1", "One year", sp, 1], ["r3", "Three years", sp, 1], ["r5", "Five years", sp, 1]]],
    ["Growth, a year", [["yoy", "Sales, newest quarter", sp, 1], ["s3", "Sales, three years", sp, 1], ["s5", "Sales, five years", sp, 1], ["p3", "Net profit, three years", sp, 1], ["p5", "Net profit, five years", sp, 1]]],
    ["Quality", [["opm", "Operating margin", pc, 1], ["roce", "Return on capital", pc, 1], ["cash", "Operating profit that arrived as cash, three years", v => pc(v, 0), 1], ["debt", "Borrowings to owners' money", tx, -1]]],
    ["Who owns it", [["promoter", "Promoters", pc, 0], ["fii", "Foreign funds", pc, 0], ["dii", "Indian funds and insurers", pc, 0], ["own", "Active mutual fund schemes holding it", pc, 0]]]]};

function risks(x, ms) {                                 // from month end levels
  const v = (x.nav || []).slice(-37); if (v.length < 37 || v.some(none)) return {};
  let top = v[0], fall = 0; const r = []; v.forEach((y, j) => { top = Math.max(top, y); fall = Math.min(fall, 100 * (y / top - 1)); if (j) r.push(100 * (y / v[j - 1] - 1)); });
  const m = r.reduce((a, b) => a + b, 0) / r.length; return {fall, worst: Math.min(...r), swing: Math.sqrt(r.reduce((a, b) => a + (b - m) ** 2, 0) / (r.length - 1))};
}
function weights(D) {                                   // companies: a row for your fund, the benchmark and each rival
  return ["Share of each fund", [["w", "Your fund", w2, 0], ["b", "Your benchmark", w2, 0], ...D.rivals.map((n, j) => [`rv${j}`, n, w2, 0])]];
}
function full(D) {
  if (D.sd) return D; D.sd = 1;
  for (const x of [...D.items, ...D.bench ? [D.bench] : []]) { if (D.kind === "funds") Object.assign(x, risks(x)); else x.riv.forEach((v, j) => x[`rv${j}`] = v); }
  return D;
}
const lead = (L, m) => { if (!m[3] || L.length < 2) return null; const v = L.filter(x => !none(x[m[0]])); if (v.length < 2) return null; const b = v.reduce((a, x) => (x[m[0]] - a[m[0]]) * m[3] > 0 ? x : a); return v.filter(x => m[2](x[m[0]]) === m[2](b[m[0]])).length > 1 ? null : b.id; };

function head(D) {
  const co = D.kind === "companies", L = VS(D), dflt = !S(KEY(), []).length, cats = co ? [] : [...new Set(D.list.map(x => x[2]).filter(Boolean))].sort();
  return `<div class="sdp">${chips("sd.kind", [["funds", "Funds", null], ["companies", "Companies", null]], D.kind)}
    <ul class="sdc">${L.map(x => `<li>${dot(x.i)}${co ? `<a href="${FILE(x.id)}">${esc(x.name)}</a>` : `<span>${x.me ? `${esc(x.name)}, you` : esc(x.name)}</span>`}${L.length > 1 ? `<button type="button" data-act="drop" data-v="${esc(x.id)}" aria-label="Take out ${esc(x.name)}">×</button>` : ""}</li>`).join("")}</ul>
    <div class="aso"><label class="ipick">Add ${co ? "a company" : "a fund"} <input type="search" class="mini" list="sdl" data-ch="add" autocomplete="off" placeholder="Type a name"></label><datalist id="sdl">${D.list.map(x => `<option value="${esc(x[1])}">`).join("")}</datalist>
      ${co ? `<label class="ipick">Or a whole segment <select data-ch="seg"><option value="">Choose</option>${D.groups.map((g, j) => `<option value="${j}">${esc(g[0])}, ${plur(g[1].length, "company", "companies")}</option>`).join("")}</select></label>` : `<label class="ipick">Or the ten largest of a kind <select data-ch="cat"><option value="">Choose</option>${cats.map(c => `<option>${esc(c)}</option>`).join("")}</select></label>`}
      ${dflt ? "" : `<button type="button" class="act" data-act="back">${co ? "Back to the first list" : "Back to my rivals"}</button>`}</div></div>`;
}
function lead1(D) {
  const L = VS(D), M = (D.kind === "companies" ? ROWS.companies : ROWS.funds).flatMap(g => g[1]).filter(m => m[3]), n = {}; let of = 0;
  for (const m of M) { const b = lead(L, m); if (b) { of++; n[b] = (n[b] || 0) + 1; } }
  const R = L.filter(x => n[x.id]).sort((a, b) => n[b.id] - n[a.id]); if (!R.length) return "";
  const me = L.find(x => x.me), top = R.filter(x => n[x.id] === n[R[0].id]);
  return `<p class="lead2">${top.length > 1 ? `${list(top.map(x => esc(x.name)))} each come first on ${n[top[0].id]}` : `${esc(R[0].name)} comes first on ${n[R[0].id]}`} of ${of} measures where more or less is clearly better.${me && !top.includes(me) ? ` You come first on ${n[me.id] || "none"}.` : ""} Coming first says what has been, not what comes next.</p>`;
}
function table1(D) {
  const so = S("sd.sort", ""), G = D.kind === "companies" ? [...ROWS.companies, weights(D)] : ROWS.funds, M = G.flatMap(g => g[1]), by = M.find(m => m[0] === so);
  const L = VS(D); if (by) L.sort((a, b) => none(a[so]) - none(b[so]) || (b[so] - a[so]) * (by[3] || 1));
  const C = D.bench ? [...L, D.bench] : L;
  return box("Every measure", `<div class="tblw"><table class="sdt"><thead><tr><th>Press a measure to order by it</th>${C.map(x => `<th class="${x.me ? "me" : ""}">${x.bench ? "" : dot(x.i)}${esc(x.name)}${x.who ? `<small>${esc(x.who)}</small>` : x.bench ? `<small>${esc(x.full)}</small>` : x.seg && D.kind === "companies" ? `<small>${esc(x.seg)}</small>` : ""}</th>`).join("")}</tr></thead>${G.map(([t, R]) => { const K = R.filter(m => C.some(x => !none(x[m[0]]))); return K.length ? `<tbody><tr><th colspan="${C.length + 1}">${esc(t)}</th></tr>${K.map(m => { const b = lead(L, m); return `<tr><td><button type="button" class="link" data-act="sort" data-v="${m[0]}" aria-pressed="${so === m[0]}">${esc(m[1])}</button></td>${C.map(x => `<td class="${x.me ? "me" : ""}${b && x.id === b ? " best" : ""}">${m[2](x[m[0]])}</td>`).join("")}</tr>`; }).join("")}</tbody>` : ""; }).join("")}</table></div>`, "", "The best figure of a row is bold and green where more or less is clearly better. Other rows are choices, not scores.");
}

/* ---------- every pair ---------- */
const at = (x, j) => x[j], month = (v, n) => v.slice(-n - 1);
function grew(a, b, n) { const x = month(a, n), y = month(b, n); return x.length <= n || none(x[0]) || none(y[0]) || none(x[n]) || none(y[n]) ? null : 100 * ((x[n] / x[0]) ** (12 / n) - (y[n] / y[0]) ** (12 / n)); }
const steps = (a, b, n) => { const x = month(a, n), y = month(b, n), r = []; for (let j = 1; j < x.length; j++) if (![x[j], x[j - 1], y[j], y[j - 1]].some(none)) r.push([x[j] / x[j - 1] - 1, y[j] / y[j - 1] - 1]); return r.length >= 12 ? r : null; };
const ahead = (a, b) => { const r = steps(a, b, 36); return r && 100 * r.filter(([p, q]) => p > q).length / r.length; };
const together = (a, b) => { const r = steps(a, b, 36); if (!r) return null; const n = r.length, m = k => r.reduce((s, x) => s + x[k], 0) / n, p = m(0), q = m(1); let s = 0, u = 0, v = 0; for (const [x, y] of r) { s += (x - p) * (y - q); u += (x - p) ** 2; v += (y - q) ** 2; } return s / Math.sqrt(u * v); };
const same = (a, b) => { let s = 0; for (const i in a.w) s += Math.min(a.w[i], b.w[i] || 0); return s; };
const line = x => x.nav || x.px || [];
const gapof = n => (a, b) => grew(line(a), line(b), n), less = k => (a, b) => none(a[k]) || none(b[k]) ? null : a[k] - b[k];
const PAIRS = {funds: [["a12", "Return, one year", gapof(12), pts, 0, 15, "points the fund on the left returned more or less than the one on top"], ["a36", "Return a year, three years", gapof(36), pts, 0, 10, "points a year the fund on the left returned more or less than the one on top"], ["a60", "Return a year, five years", gapof(60), pts, 0, 8, "points a year the fund on the left returned more or less than the one on top"],
    ["win", "Months ahead", (a, b) => ahead(line(a), line(b)), v => none(v) ? "–" : `${num(v, 0)}%`, 50, 25, "how many of the last 36 months the fund on the left did better than the one on top"], ["same", "Money in the same shares", same, v => pc(v, 0), null, 100, "how much of the two funds is the same, share by share"]],
  companies: [["a12", "Share price, one year", gapof(12), pts, 0, 60, "points the share on the left rose more or less than the one on top"], ["a36", "Share price a year, three years", gapof(36), pts, 0, 40, "points a year the share on the left rose more or less than the one on top"], ["a60", "Share price a year, five years", gapof(60), pts, 0, 30, "points a year the share on the left rose more or less than the one on top"],
    ["pe", "Price to profit", (a, b) => a.pe && b.pe ? 100 * (a.pe / b.pe - 1) : null, v => none(v) ? "–" : `${sg(v, 0)}%`, 0, 100, "how much dearer or cheaper the share on the left is for each rupee of profit"], ["s3", "Sales growth, three years", less("s3"), pts, 0, 20, "points a year by which its sales grew faster or slower"], ["opm", "Operating margin", less("opm"), pts, 0, 15, "points of margin more or less"], ["roce", "Return on capital", less("roce"), pts, 0, 25, "points of return on capital more or less"],
    ["tog", "Move together", (a, b) => together(line(a), line(b)), v => none(v) ? "–" : num(v, 2), null, 1, "how closely the two shares moved month by month over three years. One is in step, nought is no link"]]};
function pairs(D) {
  const P = PAIRS[D.kind], k = S(`sd.pair.${D.kind}`, "a36"), p = P.find(x => x[0] === k) || P[1], L = VS(D), C = D.bench && p[0] !== "x" ? [...L, D.bench] : L; if (C.length < 2) return "";
  const bg = v => none(v) ? "" : p[4] === null ? `background:color-mix(in srgb,var(--k1) ${Math.round(Math.max(0, Math.min(1, v / p[5])) * 45)}%,transparent)` : Math.abs(v - p[4]) < p[5] / 40 || k === "pe" ? k === "pe" && v ? `background:color-mix(in srgb,var(--k1) ${Math.round(Math.min(1, Math.abs(v) / p[5]) * 35)}%,transparent)` : "" : `background:color-mix(in srgb,var(--${v > p[4] ? "good" : "bad"}) ${Math.round(8 + 36 * Math.min(1, Math.abs(v - p[4]) / p[5]))}%,transparent)`;
  const all = []; for (const a of C) for (const b of C) if (a !== b) { const v = p[2](a, b); if (!none(v)) all.push([v, a, b]); }
  const nm = x => x.me ? "your fund" : x.bench ? "your benchmark" : x.name, top = all.sort((a, b) => b[0] - a[0])[0], up = s => s[0].toUpperCase() + s.slice(1);
  const say = !top ? "" : p[0] === "same" ? `The two most alike are ${esc(nm(top[1]))} and ${esc(nm(top[2]))}: ${num(top[0], 0)}% of the money is in the same shares.` : p[0] === "tog" ? `${esc(top[1].name)} and ${esc(top[2].name)} moved most closely.` : `The widest gap is ${esc(nm(top[1]))} over ${esc(nm(top[2]))}: ${p[0] === "win" ? `ahead in ${num(top[0], 0)}% of months` : k === "pe" ? `${num(top[0], 0)}% dearer` : `${num(top[0], 1)} points`}.`;
  return box("Every pair", `<div class="aso">${pick(`sd.pair.${D.kind}`, P.map(x => [x[0], x[1]]), p[0], "Measure")}</div>${say ? `<p class="asay">${up(say)}</p>` : ""}<div class="tblw"><table class="sdt sdm"><thead><tr><th></th>${C.map(x => `<th>${esc(x.name)}</th>`).join("")}</tr></thead><tbody>${C.map(a => `<tr><td class="${a.me ? "me" : ""}">${a.bench ? "" : dot(a.i)}${esc(a.name)}</td>${C.map(b => { if (a === b) return `<td class="sdx"></td>`; const v = p[2](a, b); return `<td style="${bg(v)}" title="${esc(a.name)} against ${esc(b.name)}">${p[3](v)}</td>`; }).join("")}</tr>`).join("")}</tbody></table></div>`, "", `Read a row: ${p[6]}. A dash means one of the two has no figure that far back.`);
}

/* ---------- through time ---------- */
const SPN = [["12", "1 year"], ["36", "3 years"], ["60", "5 years"], ["999", "Longest"]], YR = [["px", "Share price"], ["0", "Sales"], ["1", "Operating profit"], ["2", "Net profit"], ["3", "Operating margin"], ["4", "Return on capital"]];
function time(D) {
  const co = D.kind === "companies", y = S("sd.yr", "px"), px = !co || y === "px";
  return box(co ? "Through the years" : "₹100 in each", `<div class="aso">${co ? chips("sd.yr", YR.map(x => [...x, null]), y) : ""}${px ? chips("sd.span", SPN.map(x => [...x, null]), S("sd.span", "36")) : ""}</div><p class="sdr" aria-live="polite"></p><div data-sdplot></div><p class="inote" data-sdn></p>`, "", px ? `Each starts at 100${co ? ". Month end prices, adjusted for splits and bonuses, dividends left out" : ". After costs, with the benchmark's dividends counted in"}.` : +y < 3 ? "The first year on file is set to 100, so a small company can be read beside a large one." : "Per cent, year to March.");
}
function draw(el, D) {
  const bx = $("[data-sdplot]", el); if (!bx) return; const co = D.kind === "companies", y = S("sd.yr", "px"), L = VS(D), note = $("[data-sdn]", el); let x, got, fmt, pane = {};
  if (!co || y === "px") {
    const n = +S("sd.span", "36"), A = D.bench?.nav ? [...L, {...D.bench, i: -1}] : L;
    const len = D.months.length, longest = Math.min(len - 1, ...[Math.max(...A.map(o => line(o).findIndex(v => !none(v)) < 0 ? 0 : len - 1 - line(o).findIndex(v => !none(v))))]), k = Math.min(n, longest);
    x = D.months.slice(-k - 1).map(m => m + "-28"); got = A.map(o => { const v = line(o).slice(-k - 1), f = v.findIndex(z => !none(z)); return {o, f, y: n === 999 || f === 0 ? v.map(z => none(z) || f < 0 ? null : 100 * z / v[f]) : []}; });
    const out = got.filter(g => !g.y.some(z => !none(z))); got = got.filter(g => !out.includes(g)); fmt = v => num(v, 0); pane = {log: k >= 60};
    note.textContent = out.length ? `Left out, too young or split up since: ${list(out.map(g => g.o.name))}.` : n === 999 ? "Each line starts when its record starts, so later starts are not a fair race." : "";
  } else {
    const ys = [...new Set(L.flatMap(o => Object.keys(o.years)))].sort(), c = +y; x = ys.map(v => v + "-03-31");
    const st = c < 3 ? ys.find(v => L.every(o => none(o.years[v]?.[c]) ? false : o.years[v][c] > 0)) || null : ys[0], from = c < 3 && st ? ys.indexOf(st) : 0; x = x.slice(from);
    got = L.map(o => { const v = ys.slice(from).map(z => o.years[z]?.[c] ?? null), b = c < 3 ? v.find(z => z > 0) : 1; return {o, y: c < 3 ? v.map(z => none(z) || !b ? null : 100 * z / b) : v}; });
    const out = got.filter(g => g.y.filter(z => !none(z)).length < 2); got = got.filter(g => !out.includes(g)); fmt = v => num(v, 0) + (c < 3 ? "" : "%"); note.textContent = out.length ? `Not enough years on file, or not a figure for a lender: ${list(out.map(g => g.o.name))}.` : "";
  }
  if (!got.length) { bx.innerHTML = empty("None of them has figures this far back. Choose a shorter time."); return; }
  const lines = got.map(({o, y}) => ({y, c: o.i < 0 ? "var(--dim)" : fc(o.i), w: o.me ? 3.5 : 1.9, dash: o.i < 0 ? "5 4" : o.i > 7 ? "2 3" : undefined, name: o.name})).sort((a, b) => a.w - b.w);
  const when = d => co && y !== "px" ? `Year to March ${d.slice(0, 4)}` : mon(d.slice(0, 7));
  plot(bx, {x, ends: 1, label: "Each of them through time", panes: [{h: 320, fmt, name: "", lines, ...pane}], read: j => `<b>${esc(when(x[j]))}</b>` + got.toSorted((a, b) => (b.y[j] ?? -1e9) - (a.y[j] ?? -1e9)).map(g => none(g.y[j]) ? "" : `<span>${g.o.i < 0 ? `<i class="sdd" style="background:var(--dim)"></i>` : dot(g.o.i)}${esc(g.o.name)} <b>${fmt(g.y[j])}</b></span>`).join("")});
}

/* ---------- inside the funds ---------- */
function inside(D) {
  const L = VS(D), C = [...L, D.bench], by = S("sd.in", "gap"), g = S("sd.seg", ""), n = S("sd.n", 20);
  const SG = Object.entries(C.reduce((a, x) => { for (const [k, v] of Object.entries(x.seg)) a[k] = Math.max(a[k] || 0, v); return a; }, {})).sort((a, b) => b[1] - a[1]), segs = S("sd.what", "share") === "seg";
  const val = (x, i) => segs ? x.seg[i] || 0 : x.w[i] || 0, K = segs ? SG.map(x => x[0]) : Object.keys(D.shares).filter(i => !g || D.shares[i][1] === g);
  const R = K.map(i => { const v = L.map(x => val(x, i)); return {i, v: C.map(x => val(x, i)), gap: Math.max(...v) - Math.min(...v), top: Math.max(...v), few: v.filter(z => z > .02).length}; }).filter(r => r.top > .02 || segs).filter(r => by !== "one" || r.few === 1).sort((a, b) => by === "gap" ? b.gap - a.gap : b.top - a.top), mx = Math.max(...R.map(r => r.top), 1);
  return box("What they own", `<div class="aso">${chips("sd.what", [["share", "Shares", null], ["seg", "Parts of the industry", null]], segs ? "seg" : "share")}${pick("sd.in", [["gap", "Widest differences"], ["top", "Largest holdings"], ["one", "Held by only one of them"]], by, "Order by")}${segs ? "" : pick("sd.seg", [["", "All"], ...SG.map(x => [x[0], x[0]])], g, "Part of the industry")}</div>${R.length ? `<div class="tblw"><table class="sdt sdm"><thead><tr><th></th>${C.map(x => `<th class="${x.me ? "me" : ""}">${esc(x.name)}</th>`).join("")}</tr></thead><tbody>${R.slice(0, n).map(r => `<tr><td>${segs ? esc(r.i) : `<a href="${FILE(r.i)}">${esc(D.shares[r.i][0])}</a>`}</td>${r.v.map(v => `<td style="${v >= .05 ? `background:color-mix(in srgb,var(--k1) ${Math.round(6 + 44 * Math.min(1, v / mx))}%,transparent)` : ""}">${v >= .02 ? pc(v, 1) : "–"}</td>`).join("")}</tr>`).join("")}</tbody></table></div>` : empty("Nothing fits this choice.")}${R.length > n ? `<button type="button" class="act" data-act="more">Show ${Math.min(40, R.length - n)} more of ${R.length - n}</button>` : ""}`, "", `Per cent of each fund, from its newest portfolio file${[...new Set(L.map(x => x.on))].length === 1 ? ` (${esc(L[0].on)})` : `: ${list(L.map(x => `${esc(x.name)} ${esc(x.on)}`))}`}.`);
}

const add = (D, B, id) => { const L = chosen(D); if (!L.includes(id)) { put(KEY(), [...L, id].slice(0, 30)); B.load(); } };
VIEW.sides = {
  again: /^sd\.kind$/, load: o => ask("f_sides", {f: o.f, a: kind(), who: S(KEY(), []).join(",")}),
  html(D, o) {
    if (!D.found) return `${asked(D, o)}${empty(esc(D.why))}`;
    full(D); const co = D.kind === "companies", cut = co ? D.items.filter(x => x.cut) : [];
    return `${asked(D, o)}${head(D)}${lead1(D)}${table1(D)}${pairs(D)}${time(D)}${co ? "" : inside(D)}${cut.length ? `<p class="inote">${list(cut.map(x => `${esc(x.name)} (${esc(x.cut)})`))} split off a part of the business. Figures that would cross that month are left out, because they compare two different companies.</p>` : ""}<details class="idet"><summary>How to read this</summary><ul class="ibl">${co ? `<li>A finance arm inside a company raises its borrowings and lowers the cash figure. Compare makers of vehicles with that in mind.</li><li>Price to profit is blank for a company with a loss. A one off gain or loss bends it.</li><li>Fund weights are of ${esc(D.rm)}.</li>` : `<li>Returns are for the direct plan to ${esc(D.on || "the newest day")}. The pairs and the chart use month ends, so they can differ a little.</li><li>A fund of another kind has another benchmark. Then the rows on being ahead of its own benchmark say more than the plain return.</li><li>An average of what it owns is shown only when at least 60% of its shares have the figure.</li>`}<li>Up to 30 can stand side by side.</li></ul></details>${srcs(D.src)}`;
  },
  run(el, D) { if (D.found) draw(el, D); },
  act: {
    add(b, B) { const t = b.value.trim().toLowerCase(), h = B.d.list.find(x => x[1].toLowerCase() === t || B.d.kind === "companies" && x[2].toLowerCase() === t) || (t.length > 2 && B.d.list.filter(x => x[1].toLowerCase().includes(t)).length === 1 && B.d.list.find(x => x[1].toLowerCase().includes(t))); if (h) add(B.d, B, h[0]); },
    drop(b, B) { put(KEY(), chosen(B.d).filter(x => x !== b.dataset.v)); B.load(); },
    seg(b, B) { const g = B.d.groups[b.value]; if (g) { put(KEY(), g[1].slice(0, 30)); B.load(); } },
    cat(b, B) { const me = B.d.items.find(x => x.me), L = B.d.list.filter(x => x[2] === b.value).sort((p, q) => (q[3] || 0) - (p[3] || 0)).slice(0, 10).map(x => x[0]); if (L.length) { put(KEY(), [...new Set([...me ? [me.id] : [], ...L])]); B.load(); } },
    back(b, B) { put(KEY(), []); B.load(); }, sort(b, B) { put("sd.sort", S("sd.sort", "") === b.dataset.v ? "" : b.dataset.v); B.draw(); }, more(b, B) { put("sd.n", S("sd.n", 20) + 40); B.draw(); },
  },
};
}
