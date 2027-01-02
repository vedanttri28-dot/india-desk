/* What is it worth? VIEW.dcf = one company under any case, VIEW.dcfs = every company of the category. Figures and cases come from dcf.py; `value` and `lend` are the twins of the same functions there. */
"use strict";
{
const {$, $$, esc, none, num, sg, tone, link, FILE, sh, srcs, more, chips, seg, box, table, empty, asked, ask, S, put, VIEW, heat} = INS;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), cr = v => `${v < 0 ? "−" : ""}₹${Math.round(Math.abs(v)).toLocaleString("en-IN")} crore`, rs = v => none(v) || !isFinite(v) ? "–" : `${v < 0 ? "−" : ""}₹${Math.abs(v) < 100 ? num(Math.abs(v), 1) : Math.round(Math.abs(v)).toLocaleString("en-IN")}`;

/* ---------- the sums ---------- */
const flow = (s0, s1, m, capex, c) => { const e = s1 * m / 100, tax = Math.max(0, e - s1 * c.dep / 100) * c.tax / 100, cap = s1 * capex / 100, wc = (s1 - s0) * c.wc / 100; return {s: s1, e, tax, cap, wc, f: e - tax - cap - wc}; };
function value(b, c) {
  const w = c.w / 100, rows = []; let s0 = b.s;
  for (let t = 1; t <= c.n; t++) {
    const y = c.y || [], g = t <= y.length ? y[t - 1] : t <= 5 ? c.g : c.g + (c.tg - c.g) * (t - 5) / (c.n - 5), m = t >= c.mr ? c.m : b.m + (c.m - b.m) * t / c.mr, s1 = s0 * (1 + g / 100);
    rows.push({...flow(s0, s1, m, c.capex, c), g, m}); s0 = s1;
  }
  if (c.w <= c.tg) return {rows, v: null};
  const last = flow(s0, s0 * (1 + c.tg / 100), c.m, c.tc, c), pv = rows.reduce((a, r, i) => a + r.f / (1 + w) ** (i + 1), 0), tv = last.f / (w - c.tg / 100) / (1 + w) ** c.n, eq = pv + tv + b.cash - b.debt - b.minor;
  return {rows, last, pv, tv, ev: pv + tv, eq, v: eq / b.n};
}
function lend(b, c) {
  const k = c.ke / 100, rows = []; let v = b.bv, pv = 0;
  for (let t = 1; t <= c.n; t++) { const p = v * c.roe / 100, x = p - v * k; pv += x / (1 + k) ** t; rows.push({bv: v, p, x}); v += p * (1 - c.pay / 100); }
  if (c.ke <= c.tg) return {rows, v: null};
  const tv = v * (c.tr / 100 - k) / (k - c.tg / 100) / (1 + k) ** c.n, eq = b.bv + pv + tv;
  return {rows, pv, tv, eq, v: eq / b.n};
}
const calc = (d, c) => (d.kind === "goods" ? value : lend)(d.base, c);

/* ---------- the terms a reader can move: key, name, least, most, step, what it means ---------- */
const TERMS = {
  goods: [["g", "Sales grow each year by", -10, 40, .5, "%"], ["m", "Margin before interest, wear and tax", 0, 60, .1, "%"], ["capex", "Spent on plant, of every ₹100 of sales", 0, 40, .1, "₹"], ["w", "Return investors ask for, a year", 7, 22, .1, "%"], ["tg", "Growth for ever after", 0, 8, .1, "%"],
    ["tax", "Tax rate", 0, 40, 1, "%"], ["wc", "Cash tied up by each extra ₹100 of sales", 0, 60, .5, "₹"], ["dep", "Wear, of every ₹100 of sales", 0, 30, .1, "₹"], ["tc", "Plant spending after the last year, of ₹100", 0, 30, .1, "₹"], ["mr", "Years until that margin is reached", 1, 5, 1, " years"]],
  lender: [["roe", "Earned on every ₹100 of net worth", 0, 40, .1, "₹"], ["pay", "Share of profit paid out as dividend", 0, 90, 1, "%"], ["ke", "Return owners ask for, a year", 7, 22, .1, "%"], ["tg", "Growth for ever after", 0, 8, .1, "%"], ["tr", "Earned on ₹100 of net worth after the last year", 0, 30, .1, "₹"]]};
const MAIN = {goods: 5, lender: 5}, show = (k, v, d) => { const t = TERMS[d.kind].find(t => t[0] === k); return !t ? v : t[5] === "₹" ? `₹${num(v, 1)}` : t[5] === "%" ? `${num(v, 1)}%` : `${v}${v === 1 ? " year" : t[5]}`; };
const rk = d => d.kind === "goods" ? "w" : "ke", mk = d => d.kind === "goods" ? "m" : "roe";

/* ---------- which case is on, and the reader's own ---------- */
const ALL = () => S("dcf.on", {}), KEPT = () => S("dcf.kept", {});
const own = d => KEPT()[d.isin] || [];
const cases = d => [...d.cases, ...own(d).map((k, i) => ({id: "k" + i, name: k.name, say: "A case you saved in this browser.", set: k.set, why: {}, mine: true}))];
const state = d => { const a = ALL()[d.isin] || {id: "past", mod: {}}, c = cases(d).find(x => x.id === a.id) || d.cases[0]; return {c, mod: a.mod || {}, t: {...d.terms, ...c.set, ...(a.mod || {})}, moved: Object.keys(a.mod || {}).length > 0}; };
const keep = (d, id, mod) => put("dcf.on", {...ALL(), [d.isin]: {id, mod}});
const src1 = (d, st, k) => k in st.mod ? `You set this. ${st.c.name} uses ${show(k, {...d.terms, ...st.c.set}[k], d)}` : st.c.why[k] || (k in st.c.set && st.c.mine ? "From the case you saved" : d.why[k] || "");

/* ---------- find the one number that gives today's price ---------- */
function solve(d, t, k, lo, hi) {
  const f = x => calc(d, {...t, [k]: x, ...(k === "g" ? {y: null} : {})}).v - d.price, a = f(lo), b = f(hi); if (!isFinite(a) || !isFinite(b) || a * b > 0) return null;
  let l = lo, h = hi; for (let i = 0; i < 60; i++) { const m = (l + h) / 2; f(m) * a > 0 ? l = m : h = m; } return (l + h) / 2;
}
function need(d, t) {
  const H = d.hist.slice(-10), L = [], past = (k, r) => { const v = H.map(h => h[k]).filter(x => !none(x)); return `Its best of ${v.length} years was ${num(Math.max(...v))}%, its average ${num(v.reduce((a, b) => a + b, 0) / v.length)}%.`; };
  if (d.kind === "goods") {
    const m = solve(d, t, "m", .1, 90), g = solve(d, t, "g", -15, 60), w = solve(d, t, "w", t.tg + .3, 40);
    L.push(["Margin it would have to keep", m, t.m, past("m")], ["Growth it would have to keep for five years", g, t.g, past("g")], ["Or the yearly return a buyer gets at today's price", w, t.w, `This case asks for ${num(t.w)}%.`]);
  } else { const m = solve(d, t, "roe", 1, 60), w = solve(d, {...t}, "ke", t.tg + .3, 40); L.push(["Return on net worth it would have to keep", m, t.roe, past("roe")], ["Or the yearly return a buyer gets at today's price", w, t.ke, `This case asks for ${num(t.ke)}%.`]); }
  return `<dl class="dcn">${L.map(([n, v, was, say]) => `<div><dt>${n}</dt><dd>${none(v) ? "No number does it" : `${num(v)}%`}</dd><p>${none(v) ? "With the other terms of this case, this one alone cannot reach today's price." : `${say} This case uses ${num(was)}%.`}</p></div>`).join("")}</dl>`;
}

/* ---------- the answer ---------- */
function parts(d, r) {
  const P = d.kind === "goods" ? [[`Cash of the next ${r.rows.length} years`, r.pv], ["Cash of all later years", r.tv], ["Cash and investments it holds", d.base.cash], ["Debt", -d.base.debt], ...(d.base.minor ? [["Share of other owners in its subsidiaries", -d.base.minor]] : [])] : [["Net worth today", d.base.bv], [`Earned above what owners ask, next ${r.rows.length} years`, r.pv], ["The same, all later years", r.tv]];
  const pts = [0], ends = P.map(p => { const a = pts.at(-1), b = a + p[1]; pts.push(b); return [a, b]; }), lo = Math.min(...pts), hi = Math.max(...pts), X = x => 100 * (x - lo) / (hi - lo || 1);
  return `<ol class="asw dcw">${P.map((p, i) => `<li class="${p[1] >= 0 ? "g" : "b"}"><span>${p[0]}</span><span class="ct"><i style="left:${X(Math.min(...ends[i])).toFixed(2)}%;width:${Math.max(.6, X(Math.max(...ends[i])) - X(Math.min(...ends[i]))).toFixed(2)}%"></i></span><b>${cr(p[1])}</b></li>`).join("")}<li class="t"><span>Left for its owners</span><span class="ct"><i style="left:${X(Math.min(0, r.eq)).toFixed(2)}%;width:${Math.max(.6, X(Math.max(0, r.eq)) - X(Math.min(0, r.eq))).toFixed(2)}%"></i></span><b>${cr(r.eq)}</b></li></ol>`;
}
function answer(d) {
  const st = state(d), r = calc(d, st.t), nm = st.moved ? "On your terms" : `On “${esc(st.c.name)}”`;
  if (none(r.v)) return `<p class="asay">The return asked for has to be above the growth for ever after, or the sum has no end.</p>`;
  const gap = 100 * (r.v / d.price - 1), ev = d.kind === "goods" ? r.ev : r.eq, share = d.kind === "goods" ? 100 * r.tv / r.ev : null;
  const say = r.v <= 0 ? `${nm}, its debt is larger than what its future cash is worth, so nothing is left for a share.` : `${nm}, a share is worth <b>${rs(r.v)}</b>, ${Math.abs(gap) < 1 ? "the same as" : `<b class="${tone(gap)}">${num(Math.abs(gap), 0)}% ${gap > 0 ? "above" : "below"}</b>`} today's ${rs(d.price)}.`;
  return `<p class="asay">${say}</p>${parts(d, r)}<p class="mut">${d.kind === "goods" ? `${rs(r.eq / d.base.n)} a share is ${cr(r.eq)} over ${num(d.base.n, 2)} crore shares. ${share > 0 && share < 100 ? `${num(share, 0)}% of the business value comes from the years after year ${r.rows.length}, so the last two terms matter most.` : ""}` : `${rs(r.v)} is ${num(r.eq / d.base.bv, 1)} times net worth. The market pays ${num(d.cap / d.base.bv, 1)} times.`}</p>${d.w || d.b ? `<p class="asf">${d.w ? `You hold ${num(d.w, 2)}%${INS.fw()}` : "You hold none"}${d.b ? `, the benchmark ${num(d.b, 2)}%` : ""}.</p>` : ""}`;
}

/* ---------- every case beside the price ---------- */
function side(d) {
  const st = state(d), R = cases(d).map(c => ({c, v: calc(d, {...d.terms, ...c.set}).v})); if (st.moved) R.push({c: {id: "", name: "Your terms"}, v: calc(d, st.t).v});
  const pub = d.pub.reduce((a, p) => a.some(q => q.broker === p.broker) ? a : [...a, p], []), top = Math.max(d.price, ...R.map(r => r.v || 0), ...pub.map(p => p.target)) * 1.03, X = v => clamp(100 * v / top, 0, 100);
  const li = (n, v, cls, attr, tag = "button") => `<li class="${cls}"><${tag} ${attr}><span>${esc(n)}</span><span class="ct"><i style="left:0;width:${Math.max(.5, X(v || 0))}%"></i><u style="left:${X(d.price)}%"></u></span><b>${none(v) ? "–" : v <= 0 ? "Nothing" : rs(v)}</b><em class="${tone(v - d.price, d.price * .01)}">${none(v) ? "" : v <= 0 ? "" : `${sg(100 * (v / d.price - 1), 0)}%`}</em></${tag}></li>`;
  return `<ol class="dcs">${R.map(r => li(r.c.name, r.v, (r.c.id ? r.c.id === st.c.id && !st.moved : st.moved) ? "on" : "", r.c.id ? `type="button" data-act="case" data-v="${r.c.id}"` : 'type="button" disabled')).join("")}${pub.map(p => li(`${p.broker}'s target, ${p.on}`, p.target, "pub", `href="${esc(p.url)}#page=${p.page}" target="_blank" rel="noopener noreferrer"`, "a")).join("")}</ol><p class="mut">The upright line is today's price, ${rs(d.price)} at the close of ${esc(d.on)}. Click a case to open it.</p>`;
}
function beside(d) {
  const st = state(d), C = cases(d), K = [...TERMS[d.kind].map(t => t[0]), "n"], nm = {n: "Years counted one by one"}, T = C.map(c => ({...d.terms, ...c.set})); if (st.moved) { C.push({name: "Your terms", set: st.mod}); T.push(st.t); }
  const val = T.map(t => calc(d, t).v), cellv = (k, t) => k === "n" ? t.n : k === "g" && t.y ? `${num(t.y[0])}%, then ${num(t.g)}%` : show(k, t[k], d);
  return table(`<th>Term</th>${C.map(c => `<th class="dr">${esc(c.name)}</th>`).join("")}`, K.map(k => `<tr><td>${nm[k] || TERMS[d.kind].find(t => t[0] === k)[1]}</td>${T.map((t, i) => `<td class="dr${i && (k in C[i].set || k === "g" && C[i].set.y) ? " dch" : ""}">${cellv(k, t)}</td>`).join("")}</tr>`).join("") + `<tr class="dct"><td>Worth of one share</td>${val.map(v => `<td class="dr">${none(v) ? "–" : v <= 0 ? "Nothing" : rs(v)}</td>`).join("")}</tr><tr class="dct"><td>Against today's price</td>${val.map(v => `<td class="dr ${tone(v - d.price, d.price * .01)}">${v > 0 ? sg(100 * (v / d.price - 1), 0) + "%" : "–"}</td>`).join("")}</tr>`);
}

/* ---------- year by year, and the grid ---------- */
function years(d) {
  const st = state(d), r = calc(d, st.t), w = st.t[rk(d)] / 100, n = v => Math.round(v).toLocaleString("en-IN").replace("-", "−");
  if (d.kind === "lender") return table(`<th>Year</th><th class="dr">Net worth at the start</th><th class="dr">Profit</th><th class="dr">Above what owners ask</th><th class="dr">In today's money</th>`, r.rows.map((x, i) => `<tr><td>${i + 1}</td><td class="dr">${n(x.bv)}</td><td class="dr">${n(x.p)}</td><td class="dr ${tone(x.x)}">${n(x.x)}</td><td class="dr">${n(x.x / (1 + w) ** (i + 1))}</td></tr>`).join(""));
  const row = (a, x, pv) => `<tr><td>${a}</td><td class="dr">${n(x.s)}</td><td class="dr">${none(x.g) ? `${num(st.t.tg)}%` : `${num(x.g)}%`}</td><td class="dr">${n(x.e)}</td><td class="dr">${n(-x.tax)}</td><td class="dr">${n(-x.cap)}</td><td class="dr">${n(-x.wc)}</td><td class="dr ${tone(x.f)}"><b>${n(x.f)}</b></td><td class="dr">${pv}</td></tr>`;
  return table(`<th>Year</th><th class="dr">Sales</th><th class="dr">Growth</th><th class="dr">Operating profit</th><th class="dr">Tax</th><th class="dr">Plant</th><th class="dr">Working capital</th><th class="dr">Free cash</th><th class="dr">In today's money</th>`, r.rows.map((x, i) => row(i + 1, x, n(x.f / (1 + w) ** (i + 1)))).join("") + (r.last ? row("After", r.last, `${n(r.tv)} for all of them`) : ""));
}
function grid(d) {
  const st = state(d), by = S("dcf.grid", "m"), k = d.kind === "lender" ? "roe" : by, a = st.t[rk(d)], step = k === "g" ? 2.5 : k === "tg" ? .5 : Math.max(.5, Math.round(st.t[k] * .1 * 2) / 2), C = [-2, -1, 0, 1, 2].map(x => +(a + x).toFixed(1)), R = [2, 1, 0, -1, -2].map(x => +(st.t[k] + x * step).toFixed(1));
  const nm = {m: "Margin", g: "Growth", tg: "Growth for ever", roe: "Return on net worth"}[k];
  return table(`<th>${nm} down, return asked across</th>${C.map(c => `<th class="dr">${num(c)}%</th>`).join("")}`, R.map(y => `<tr><th>${num(y)}%</th>${C.map(x => { const v = calc(d, {...st.t, [k]: y, [rk(d)]: x, ...(k === "g" ? {y: null} : {})}).v, g = none(v) ? null : 100 * (v / d.price - 1); return `<td class="dr${y === +st.t[k].toFixed(1) && x === +a.toFixed(1) ? " dcc" : ""}" style="${heat(g, 100)}">${none(v) ? "–" : v <= 0 ? "Nothing" : rs(v)}</td>`; }).join("")}</tr>`).join(""), "dcg");
}

/* ---------- where each term comes from ---------- */
function terms(d) {
  const st = state(d);
  return table(`<th>Term</th><th class="dr">This case</th><th>Where it comes from</th>`, [...TERMS[d.kind], ["n", "Years counted one by one"]].map(t => `<tr><td>${t[1]}</td><td class="dr">${t[0] === "n" ? st.t.n : t[0] === "g" && st.t.y ? `${num(st.t.y[0])}% for two years, then ${num(st.t.g)}%` : show(t[0], st.t[t[0]], d)}</td><td class="wrap">${esc(t[0] === "g" && st.t.y ? `${st.c.why.y}. Then: ${d.why.g}` : src1(d, st, t[0]))}</td></tr>`).join(""));
}
const rate = d => { const r = d.rate; return `<ol class="dcr"><li><b>${num(r.bond, 2)}%</b> a ten year Indian government bond pays, ${esc(r.on)}</li><li><b>− ${num(r.spread, 2)}%</b> the part of that which pays for India's own credit risk, because the next line counts it again</li><li><b>+ ${num(r.beta, 2)} × ${num(r.prem, 2)}%</b> what owners ask on top for Indian shares (${link(r.url, `Damodaran, ${esc(r.premon)}`)}), times how hard this share swings with the Nifty 500${r.weeks >= 60 ? `, measured over ${r.weeks} weeks` : ", taken as 1 because it has traded too short a time"}</li><li><b>= ${num(r.ke)}%</b> what its owners ask for</li>${d.kind === "goods" ? r.wd ? `<li><b>${num(r.w)}%</b> after mixing in its lenders: debt is ${r.wd}% of the business and costs about ${num(r.kd)}% before tax</li>` : `<li>It has almost no debt, so the same ${num(r.w)}% is used</li>` : ""}</ol>`; };
function others(d) {
  const f = d.filed, L = [];
  if (f) L.push(`<div class="dcq"><p><b>Its own annual report, ${esc(f.year.replace("FY", "year to March "))}</b>: ${f.rate[0] === f.rate[1] ? num(f.rate[0], 2) : `${num(f.rate[0], 2)} to ${num(f.rate[1], 2)}`}% a year, and ${f.grow[0] === f.grow[1] ? num(f.grow[0], 2) : `${num(f.grow[0], 2)} to ${num(f.grow[1], 2)}`}% growth for ever. It used these to test what one of its businesses or investments is worth.</p><blockquote>${esc(f.text)}</blockquote><p>${link(f.url, `Page ${f.page}`)}</p></div>`);
  if (d.pub.length) L.push(table(`<th>Broker</th><th>Date</th><th class="dr">Return asked</th><th class="dr">Growth for ever</th><th class="dr">Target</th><th>What else it assumed</th>`, d.pub.map(p => `<tr><td>${link(`${p.url}#page=${p.page}`, esc(p.broker))}</td><td>${esc(p.on)}</td><td class="dr">${num(p.rate)}%</td><td class="dr">${num(p.grow)}%</td><td class="dr">${rs(p.target)}</td><td class="wrap">${esc(p.years)}</td></tr>`).join("")));
  return L.length ? L.join("") : `<p>We have not found a public broker note or an annual report that prints its DCF terms for this company. Most brokers give a target and keep the terms to clients.</p>`;
}
function start(d) {
  const s = d.sheet, H = d.hist.slice(-10);
  if (d.kind === "lender") return `${table(`<th>Year</th><th class="dr">Profit, ₹ crore</th><th class="dr">Net worth, ₹ crore</th><th class="dr">Earned on ₹100 of net worth</th><th class="dr">Paid out</th>`, [...H].reverse().map(h => `<tr><td>${h.y}</td><td class="dr">${num(h.p, 0)}</td><td class="dr">${num(h.bv, 0)}</td><td class="dr">₹${num(h.roe)}</td><td class="dr">${none(h.pay) ? "–" : num(h.pay, 0) + "%"}</td></tr>`).join(""))}`;
  return `${table(`<th>Year</th><th class="dr">Sales, ₹ crore</th><th class="dr">Growth</th><th class="dr">Margin</th><th class="dr">Operating cash, ₹ crore</th><th class="dr">Plant, of ₹100 of sales</th><th class="dr">Free cash, ₹ crore</th>`, [...H].reverse().map(h => `<tr><td>${h.y}</td><td class="dr">${num(h.s, 0)}</td><td class="dr ${tone(h.g)}">${none(h.g) ? "–" : sg(h.g) + "%"}</td><td class="dr">${num(h.m)}%</td><td class="dr">${num(h.ocf, 0)}</td><td class="dr">${none(h.cap) ? "–" : "₹" + num(h.cap)}</td><td class="dr ${tone(h.fcf)}">${num(h.fcf, 0)}</td></tr>`).join(""))}
    <p class="mut">The sum starts from sales of ${cr(d.base.s)} over ${d.ttm ? "the last four quarters" : "the last year"}, to ${esc(d.to)}. At ${esc(s.on)} it owed ${cr(s.debt)}${none(s.loans) ? "" : `. ${cr(s.loans)} of that stands against loans it has given, so only ${cr(d.base.debt)} is counted`}, and held ${cr(s.inv)} of investments${none(s.money) ? ". Its bank balance is not on file, so it is not counted" : ` and ${cr(s.money)} in the bank${s.url ? ` (${link(s.url, "filed balance sheet")})` : ""}`}.</p>`;
}

/* ---------- drawing ---------- */
const PART = {answer, side, need: d => need(d, state(d).t), beside, years, grid, terms};
const paint = B => { const d = B.d.one; for (const [k, f] of Object.entries(PART)) { const e = $(`[data-p=${k}]`, B.el); if (e) e.innerHTML = f(d); } label(B); };
function label(B) {
  const d = B.d.one, st = state(d);
  for (const [k] of TERMS[d.kind]) { const e = $(`[data-lv=${k}]`, B.el), a = $("#dc-" + k, B.el), w = $(`[data-wy=${k}]`, B.el); if (e) e.textContent = show(k, st.t[k], d); if (a) a.value = st.t[k]; if (w) w.textContent = k === "g" && st.t.y ? `After two years at ${num(st.t.y[0])}%, which brokers expect` : src1(d, st, k); }
  $$("[data-act=case]", B.el).forEach(b => b.setAttribute("aria-pressed", b.dataset.v === st.c.id && !st.moved)); const s = $("[data-p=say]", B.el); if (s) s.textContent = st.moved ? `You changed ${Object.keys(st.mod).length === 1 ? "one term" : `${Object.keys(st.mod).length} terms`} of “${st.c.name}”.` : st.c.say;
  $$("[data-act=n]", B.el).forEach(b => b.setAttribute("aria-pressed", +b.dataset.v === st.t.n)); const m = $(".dck", B.el); if (m) m.hidden = !st.moved; const x = $("[data-act=drop]", B.el); if (x) x.hidden = !st.c.mine || st.moved;
}
const slide = (d, st, [k, n, a, b, s]) => `<div class="islide"><label for="dc-${k}">${n}</label><b data-lv="${k}"></b><input id="dc-${k}" type="range" min="${Math.min(a, Math.floor(d.terms[k]))}" max="${Math.max(b, Math.ceil(d.terms[k] * 1.5))}" step="${s}" value="${st.t[k]}" data-in="lv" data-k="${k}"><p class="mut" data-wy="${k}"></p></div>`;
const pickr = (ph, to = "dcf") => `<span class="pk nar" x-data="picker('stocks', function(id) { this.to('${to}', id) })"><input type="search" class="mini" x-model="w" @input="shown = true; i = 0" @focus="shown = true" @blur.debounce.150ms="shown = false" @keydown="key($event)" placeholder="${ph}" aria-label="${ph}" role="combobox" :aria-expanded="shown && hits.length > 0"><div class="pop" x-show="shown && hits.length" role="listbox"><template x-for="(h, k) in hits" :key="h.id"><button type="button" role="option" :aria-selected="k === i" @mousedown.prevent="take(h)"><span x-text="h.name"></span></button></template></div></span>`;
const notes = `<details class="idet"><summary>How the sum works, and what it leaves out</summary><ul class="ibl"><li>Each year starts with sales. The margin gives operating profit. Tax, new plant and the cash tied up in stock and unpaid bills come off. What is left is free cash, before any interest, because the lenders' share is already in the return asked for.</li><li>A rupee that comes later is worth less today. Each year's cash is divided by the return asked for, once for every year of waiting. Year one is the next twelve months.</li><li>After the last year, cash is assumed to grow at one slow rate for ever. That one number often makes up more than half of the answer, so read the grid and not only the single value.</li><li>Investments are counted at what the company paid for them, which can be far below what listed stakes would fetch. Lease payments are counted as debt and not as a yearly cost, which flatters airlines and retailers.</li><li>A lender is valued on net worth plus what it earns above the return its owners ask for, because borrowing is its raw material. Insurers are left out.</li><li>More growth does not always add value. When a company earns less on new plant than investors ask for, faster growth lowers the answer.</li><li>None of this is a forecast. It shows what has to be true for a price to make sense.</li></ul></details>`;

VIEW.dcf = {
  load: o => ask("f_dcf", {f: o.f, isin: o.a[0]}),
  html(D, o) {
    if (!D.found) return empty(esc(D.why)); const d = D.one;
    if (d.miss) return `${empty(`${esc(d.miss)}.`)}${d.pub?.length || d.filed ? box("Terms others have published", others(d)) : ""}${srcs(D.src)}`;
    const st = state(d), T = TERMS[d.kind], n = MAIN[d.kind];
    return `<div class="ichips dcc0" role="group" aria-label="Case">${cases(d).map(c => `<button type="button" class="chip" data-act="case" data-v="${c.id}">${esc(c.name)}</button>`).join("")}</div><p class="lead2"><span data-p="say"></span> <button type="button" class="link" data-act="drop" hidden>Delete this case</button></p>
      <div class="dck" hidden><button type="button" class="link" data-act="back">Undo my changes</button><label class="ipick">Keep these terms as <input type="text" class="mini" maxlength="30" placeholder="Name of the case" data-name></label><button type="button" class="btn" data-act="save">Save</button></div>
      <div class="asg"><section class="asc"><div class="wis one">${T.slice(0, n).map(t => slide(d, st, t)).join("")}</div><div class="aso"><span class="mut">${d.kind === "goods" ? "Years counted one by one" : "Years its own return lasts"}</span><div class="seg" role="group" aria-label="Years">${[5, 10].map(v => `<button type="button" data-act="n" data-v="${v}">${v} years</button>`).join("")}</div></div>${T.length > n ? `<details class="idet"${S("dcf.more", "") ? " open" : ""}><summary>${T.length - n} more terms</summary><div class="wis one">${T.slice(n).map(t => slide(d, st, t)).join("")}</div></details>` : ""}</section>
      <div><section class="asx" data-p="answer" aria-live="polite"></section></div></div>
      ${box("Every case beside today's price", `<div data-p="side"></div>`)}
      ${box("What today's price already needs", `<div data-p="need"></div>`, "", "Each line changes one term of the case you have open and leaves the others alone.")}
      ${box("All cases side by side", `<div data-p="beside"></div>`, "", "Shaded terms are the ones a case changes.")}
      ${box("How far the answer moves", `<div data-p="grid"></div>`, d.kind === "goods" ? seg("dcf.grid", [["m", "Margin"], ["g", "Growth"], ["tg", "Growth for ever"]], S("dcf.grid", "m")) : "", "Worth of one share. Green is above today's price, red is below.")}
      ${box("The terms used, and where each comes from", `<div data-p="terms"></div><h3>The return investors ask for, built up</h3>${rate(d)}`)}
      ${box("Terms others have published", others(d))}
      ${box("The sum, year by year", `<div data-p="years"></div>`, link(`#/forward/${d.isin}`, "All three statements on this case"), "₹ crore.")}
      ${box("Its own record, which the cases start from", start(d), link(d.url, "Its yearly accounts"))}${notes}${srcs(D.src)}`;
  },
  run(el, D, o, B) { const h = location.hash.startsWith("#/dcf/") && D.one && el.closest(".page")?.querySelector("h1"); if (h) h.textContent = `What is ${D.one.name} worth?`; if (!D.one || D.one.miss) return; paint(B); },
  act: {
    lv(a, B) { const d = B.d.one, st = state(d), m = {...st.mod, [a.dataset.k]: +a.value}; if (a.dataset.k === "g" && st.t.y) m.y = null; keep(d, st.c.id, m); paint(B); },
    n(b, B) { const d = B.d.one, st = state(d); keep(d, st.c.id, {...st.mod, n: +b.dataset.v}); paint(B); },
    case(b, B) { keep(B.d.one, b.dataset.v, {}); paint(B); },
    back(b, B) { const d = B.d.one; keep(d, state(d).c.id, {}); paint(B); },
    save(b, B) { const d = B.d.one, st = state(d), i = $("[data-name]", B.el), L = own(d); put("dcf.kept", {...KEPT(), [d.isin]: [...L, {name: i.value.trim() || `My case ${L.length + 1}`, set: {...st.c.set, ...st.mod}}]}); keep(d, "k" + L.length, {}); B.draw(); },
    drop(b, B) { const d = B.d.one, i = +state(d).c.id.slice(1); put("dcf.kept", {...KEPT(), [d.isin]: own(d).filter((_, j) => j !== i)}); keep(d, "past", {}); B.draw(); },
  },
};

window.DCF = {flow, value, cases, state, keep, cr, rs, pickr};                          // forward.js carries the same case through all three statements

/* ---------- the whole category ---------- */
VIEW.dcfs = {
  load: o => ask("f_dcf", {f: o.f}),
  html(D, o) {
    if (!D.found) return `${asked(D, o)}${empty(esc(D.why))}`;
    const w = S("dcf.set", "own"), by = S("dcf.by", "w"), ok = r => w === "own" ? r.w > .02 : w === "bm" ? r.b > .02 : w === "pub" ? r.pub || r.own : true, gap = r => 100 * (r.past / r.price - 1), R = D.rows.filter(ok).sort((a, b) => by === "gap" ? gap(b) - gap(a) : Math.max(b.w, b.b) - Math.max(a.w, a.b));
    const li = r => { const v = [r.hard, r.past, r.good].map(x => 100 * x / r.price), lo = Math.min(...v), hi = Math.max(...v), X = x => clamp(x / 3, 0, 100); return `<a class="asr dcl" href="#/dcf/${r.isin}"><span>${esc(r.name)}<small>${r.w > .02 ? `You ${num(r.w, 2)}%` : "Not held"}${r.pub ? ", broker terms on file" : r.own ? ", its own rates on file" : ""}</small></span><span class="ct"><i style="left:${X(lo)}%;width:${Math.max(.8, X(hi) - X(lo))}%"></i><em style="left:${X(v[1])}%"></em><u style="left:${X(100)}%"></u></span><b>${r.past <= 0 ? "Nothing" : rs(r.past)}</b><small class="${tone(gap(r))}">${r.past <= 0 ? "" : sg(gap(r), 0) + "%"}</small></a>`; };
    const at = D.rows.filter(r => r.w > .02), in_ = at.filter(r => Math.min(r.hard, r.past, r.good) <= r.price && r.price <= Math.max(r.hard, r.past, r.good)), ab = at.filter(r => r.price > Math.max(r.hard, r.past, r.good));
    return `${asked(D, o)}<div class="asp"><p class="lead2">Open a company to switch cases and change its terms.</p><div class="asq">${pickr("Pick a company")}</div></div>
      ${box("Where today's price sits between hard and good years", `${at.length ? `<p class="asay">Of the ${at.length} companies you hold that the sum works for, ${in_.length} trade between their hard and good case. ${ab.length} trade above even the good one, so their price needs something their past has not shown.</p>` : ""}${chips("dcf.set", [["own", "You hold", at.length], ["bm", "In the benchmark", D.rows.filter(r => r.b > .02).length], ["pub", "Published terms on file", D.rows.filter(r => r.pub || r.own).length], ["all", "All", D.rows.length]], w)}<div class="aso"><span class="mut">Order by</span>${seg("dcf.by", [["w", "Weight"], ["gap", "Distance from price"]], by)}</div><div class="dcls">${R.map(li).join("") || empty("None in this list.")}</div><p class="mut">The bar runs from the hard to the good case, the dot is its own past, and the upright line is today's price. Bars stop at three times the price.</p>`)}
      ${D.no.length ? `<details class="idet"><summary>${D.no.length} companies the sum does not work for</summary><ul class="ibl">${D.no.map(x => `<li><b>${esc(x[0])}</b>: ${esc(x[1])}.</li>`).join("")}</ul></details>` : ""}${notes}${srcs(D.src)}`;
  },
};
}
