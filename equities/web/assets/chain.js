/* How it all connects: one company as a chain whose links are tested, and two years of it on one line. Parts and links come from chain.py. */
"use strict";
{
const {$, $$, esc, none, num, sg, tone, FILE, srcs, chips, pick, box, empty, asked, ask, S, put, VIEW, mon, day} = INS;
const MARK = v => none(v) ? `<span class="chu" title="Not known">?</span>` : `<span class="${v > 0 ? "cha" : v < 0 ? "chb" : "chc"}" title="${v > 0 ? "Points up" : v < 0 ? "Points down" : "Neither"}">${v > 0 ? "▲" : v < 0 ? "▼" : "●"}</span>`;
const GO = (i, t) => t === "you" ? "#/marks" : `${FILE(i)}/${t}`, FIT = {1: "Fits", "-1": "Clashes", 0: "Note"};

/* ---------- the chain ---------- */
const SPOT = {world: [1, 1], firm: [2, 1], words: [3, 1], inside: [4, 1], funds: [1, 2], share: [2, 2], need: [3, 2], you: [4, 2]};
function chain(D) {
  const P = Object.fromEntries(D.parts.map(p => [p.k, p])), L = [...D.links].sort((a, b) => (a.v === 0) - (b.v === 0) || a.v - b.v); L.forEach((l, n) => l.n = n + 1);
  const card = p => `<li data-part="${p.k}" class="${none(p.v) ? "cnno" : ""}" style="grid-column:${SPOT[p.k][0]};grid-row:${SPOT[p.k][1]}"><small>${esc(p.name)}</small><b>${MARK(p.v)}${esc(p.big)}</b><p>${esc(p.line)}</p>${p.tab ? `<a href="${GO(D.isin, p.tab)}">Open</a>` : ""}</li>`;
  return `<div class="cnmap"><svg aria-hidden="true"></svg><ol>${D.parts.map(card).join("")}</ol></div><p class="cnkey">${MARK(1)} points up ${MARK(-1)} points down ${MARK(0)} neither ${MARK(null)} not known <i class="f"></i>fits <i class="c"></i>clashes <i class="n"></i>a note</p>`
    + box("Where the parts fit and where they clash", `<ul class="chl">${L.map(l => `<li class="${l.v < 0 ? "c" : l.v > 0 ? "f" : "n"}"><span class="nb">${l.n}</span><span><b>${FIT[l.v]}</b><small>${esc(P[l.a].name)} and ${l.b === "you" ? "your fund" : esc(P[l.b].name[0].toLowerCase() + P[l.b].name.slice(1))}</small></span><p>${esc(l.say)}</p><a href="${GO(D.isin, l.go)}">Look closer</a></li>`).join("")}</ul>${L.length ? "" : empty("Too little is known about it to join any two parts.")}`, "", "A clash does not say who is right. It says one of the two is early or wrong, and which page would settle it.");
}
function wires(el, D) {                                 // lines between the cards, drawn from where the cards really are
  const m = $(".cnmap", el), svg = m && $("svg", m); if (!svg) return;
  const go = () => {
    const R = m.getBoundingClientRect(); if (!R.width) return; svg.setAttribute("viewBox", `0 0 ${R.width} ${R.height}`); const at = {}; $$("[data-part]", m).forEach(c => { const r = c.getBoundingClientRect(); at[c.dataset.part] = {l: r.left - R.left, r: r.right - R.left, t: r.top - R.top, b: r.bottom - R.top, x: (r.left + r.right) / 2 - R.left, y: (r.top + r.bottom) / 2 - R.top}; });
    const seen = {}; svg.innerHTML = D.links.filter(l => l.b !== "you" || l.a === "need").map(l => {
      const a = at[l.a], b = at[l.b], k = l.a + l.b, s = (seen[k] = (seen[k] || 0) + 1) - 1, c = l.v < 0 ? "c" : l.v > 0 ? "f" : "n"; let d, x, y;
      if (Math.abs(a.t - b.t) < 30) { const q = a.r < b.l ? [a.r, b.l] : [a.l, b.r]; y = a.t + 46 + 40 * s; if (q[1] - q[0] > 200) { y = a.t - 2; d = `M${a.x},${a.t} C${a.x},${a.t - 26} ${b.x},${b.t - 26} ${b.x},${b.t}`; x = (a.x + b.x) / 2; y = a.t - 18; } else { d = `M${q[0]},${y} L${q[1]},${y}`; x = (q[0] + q[1]) / 2; } }
      else if (Math.abs(a.x - b.x) < 30) { x = a.x + 34 * s; d = `M${x},${a.b} L${x},${b.t}`; y = (a.b + b.t) / 2; }
      else { const x0 = a.l + 46, x1 = b.r - 46; d = `M${x0},${a.b} C${x0},${(a.b + b.t) / 2} ${x1},${(a.b + b.t) / 2} ${x1},${b.t}`; x = (x0 + x1) / 2; y = (a.b + b.t) / 2; }
      return `<g class="${c}"><path d="${d}"/><circle cx="${x}" cy="${y}" r="11"/><text x="${x}" y="${y + 4}">${l.n}</text></g>`; }).join("");
  };
  go(); document.fonts?.ready.then(go); new ResizeObserver(go).observe(m);
}

/* ---------- one line through time ---------- */
function time(D) {
  const M = D.months, n = M.length; if (n < 6 || D.px.filter(v => !none(v)).length < 6) return "";
  const X = d => { const k = M.indexOf(d.slice(0, 7)); return k < 0 ? null : 100 * Math.max(0, Math.min(1, (k - 1 + Math.min(30, +d.slice(8, 10) || 28) / 30) / (n - 1))); };
  const P = D.px, ok = P.filter(v => !none(v)), lo = Math.min(...ok), hi = Math.max(...ok), y = v => 96 - 92 * (v - lo) / (hi - lo || 1), pts = P.map((v, j) => none(v) ? null : `${(1000 * j / (n - 1)).toFixed(1)},${y(v).toFixed(1)}`).filter(Boolean).join(" ");
  const fl = D.flow.filter(v => !none(v)), mx = Math.max(...fl.map(Math.abs), 1);
  const dots = (L, c = "") => L.map(e => { const x = X(e.at); return none(x) ? "" : `<button type="button" class="${none(e.v) ? "u" : e.v > 0 ? "a" : e.v < 0 ? "b" : "n"} ${c}" style="left:${x}%" data-tip="${esc(mon(e.at.slice(0, 7)))}: ${esc(e.t)}" aria-label="${esc(mon(e.at.slice(0, 7)))}: ${esc(e.t)}"></button>`; }).join("");
  const lane = (name, sub, inner, c = "") => `<div class="chr ${c}"><span>${name}<small>${sub}</small></span><div>${inner}</div></div>`;
  const ev = D.ev, yr = M.map((m, j) => j % 6 === 0 ? `<i style="left:${100 * j / (n - 1)}%">${esc(mon(m))}</i>` : "").join(""), rules = ev.res.map(e => X(e.at)).filter(x => !none(x)).map(x => `<i style="left:${x}%"></i>`).join("");
  return box("Two years on one line", `<div class="cht"><div class="chv" aria-hidden="true">${rules}</div>
    ${lane("The share", `₹${num(lo, 0)} to ₹${num(hi, 0)}`, `<svg viewBox="0 0 1000 100" preserveAspectRatio="none" role="img" aria-label="Month end price of ${esc(D.name)}"><polyline points="${pts}"/></svg>`, "p")}
    ${lane("Results", "sales on a year before", dots(ev.res))}${ev.call.length ? lane("Calls", "how the chief sounded", dots(ev.call)) : ""}${ev.deed.length ? lane("Company and promoters", "shares issued, bought, sold", dots(ev.deed, "d")) : ""}
    ${fl.length ? lane("Other funds", "₹ crore bought less sold", D.flow.map((v, j) => none(v) ? "" : `<button type="button" class="bar ${v > 0 ? "a" : "b"}" style="left:${100 * (j - .5) / (n - 1)}%;height:${Math.max(2, 46 * Math.abs(v) / mx)}%;${v > 0 ? "bottom:50%" : "top:50%"}" data-tip="${esc(mon(M[j]))}: ${sg(v, 0)} crore" aria-label="${esc(mon(M[j]))}: ${sg(v, 0)} crore"></button>`).join(""), "f") : ""}${lane("Your trades", ev.mine.length ? "choices, not new money" : "none in two years", dots(ev.mine))}<div class="chr cnax"><span></span><div>${yr}</div></div></div>
    <p class="cnkey"><i class="g1"></i>better, surer or bought <i class="g2"></i>worse, less sure or sold <i class="g3"></i>neither</p>`, "", "Everything stands at its own date, so you can see what came first. Hold the pointer on a mark to read it. The faint lines are results days. Fund files start fourteen months ago.");
}
/* private companies that touch this one: those it owned, and newcomers that name it as a rival (ties.py) */
const newco = D => { const p = D.private; if (!p?.own.length && !p?.rival.length) return ""; const C = v => `₹${v >= 100 ? Math.round(v).toLocaleString("en-IN") : num(v, 1)} crore`, L = S("cn.r", "0") === "1" ? p.rival : p.rival.slice(0, 6);
  return box("From private to public", `<div class="ih"><div><h3>Newcomers that name it as a rival</h3>${p.rival.length ? `<ul class="ibl">${L.map(z => `<li><a href="#/ipo/${z.id}">${esc(z.name)}</a>, ${day(z.on)}. ${z.fresh ? `It raised ${C(z.fresh)} of new money` : "It raised no new money"}${z.page ? ` (<a href="${esc(z.pdf)}#page=${z.page}" target="_blank" rel="noopener">page ${z.page}</a>)` : ""}.</li>`).join("")}</ul>${p.rival.length > 6 ? `<button type="button" class="link" data-set="cn.r" data-v="${S("cn.r", "0") === "1" ? 0 : 1}">${S("cn.r", "0") === "1" ? "Show fewer" : `Show all ${p.rival.length}`}</button>` : ""}` : `<p class="mut">No prospectus we read names it.</p>`}</div>
    <div><h3>Private companies it took public</h3>${p.own.length ? `<ul class="ibl">${p.own.map(z => `<li><a href="#/ipo/${z.id}">${esc(z.name)}</a>, ${day(z.on)}. ${z.sold ? `It sold ${C(z.sold)} of shares${none(z.times) ? "" : z.times >= 1000 ? ", over 1,000 times what it paid" : `, ${num(z.times, 1)} times what it paid`}.` : none(z.sold) ? "What it sold could not be read safely." : "It sold none of its own shares."}</li>`).join("")}</ul>` : `<p class="mut">None that we have read.</p>`}</div></div>`, "", "From prospectuses filed with SEBI. A newcomer picks its own rivals, so read this as a place to look."); };
VIEW.chain1 = {
  load: o => ask("f_chain", {f: o.f, isin: o.a[0]}),
  html: D => !D.found ? empty(esc(D.why)) : `<p class="lead2">${D.say.map(esc).join(" ")}</p>${chain(D)}${time(D)}${newco(D)}<details class="idet"><summary>How the parts are marked</summary><ul class="ibl"><li>The world outside: crude, copper, aluminium, gas and the dollar in the company's newest results quarter, against the same quarter a year before. Only those with a stated link to this company count.</li><li>The business: up when operating profit grew 10% or more, down when sales or profit fell.</li><li>The chief: counted words of doubt and straight answers, against the same person's earlier calls.</li><li>Promoters: 0.1% or more traded in the market in six months, or a stake that moved by a point in a year.</li><li>Funds: up when more funds bought than sold and money came in. Down when both were the other way.</li><li>The share: five points ahead of or behind the middle share of its sector over a year.</li><li>What the price needs: the cash growth that would justify today's price, against five years of sales growth.</li><li>These marks describe. Counting them has not been tested as a way to pick shares.</li></ul></details>${srcs(D.src)}`,
  run(el, D) { if (D.found) wires(el, D); },
};

/* ---------- the whole fund ---------- */
VIEW.chain = {
  load: o => ask("f_chain", {f: o.f}),
  html(D, o) {
    if (!D.found) return `${asked(D, o)}${empty(esc(D.why))}`;
    const s = S("ch.s", "mine"), by = S("ch.by", "w"), F = {mine: r => r.w >= .05, over: r => r.w - r.b >= .1, under: r => r.b - r.w >= .1, all: () => true}, K = Object.keys(D.parts).filter(k => k !== "you");
    const R = D.rows.filter(F[s]).sort((a, b) => by === "w" ? Math.max(b.w, b.b) - Math.max(a.w, a.b) : by === "clash" ? b.clash - a.clash || b.w - a.w : by === "up" ? (b.up - b.down) - (a.up - a.down) || b.w - a.w : (a.up - a.down) - (b.up - b.down) || b.w - a.w), cnt = k => D.rows.filter(F[k]).length;
    return `${asked(D, o)}<p class="lead2">${D.say.map(esc).join(" ")}</p><div class="aso">${chips("ch.s", [["mine", "You hold", cnt("mine")], ["over", "More than the benchmark", cnt("over")], ["under", "Less than the benchmark", cnt("under")], ["all", "All", cnt("all")]], s)}${pick("ch.by", [["w", "Largest first"], ["clash", "Most clashes first"], ["up", "Most pointing up"], ["down", "Most pointing down"]], by, "Order by")}</div>
      <div class="tblw"><table class="chx"><thead><tr><th>Company</th>${K.map(k => `<th>${esc(D.parts[k])}</th>`).join("")}<th>You and the benchmark</th><th>Where it clashes</th></tr></thead><tbody>${R.map(r => `<tr><td><a href="${FILE(r.isin)}">${esc(r.name)}</a></td>${K.map(k => `<td data-tip="${esc(r.big[k])}">${MARK(r.v[k])}</td>`).join("")}<td>${num(r.w, 1)}% and ${num(r.b, 1)}%</td><td>${r.say.length ? `${esc(r.say[0])}${r.say.length > 1 ? ` <a href="${FILE(r.isin)}">${r.say.length - 1} more</a>` : ""}` : `<span class="mut">Nowhere</span>`}</td></tr>`).join("")}</tbody></table></div>${R.length ? "" : empty("No company fits this choice.")}
      <p class="cnkey">${MARK(1)} points up ${MARK(-1)} points down ${MARK(0)} neither ${MARK(null)} not known</p>${srcs(D.src)}`;
  },
};
}
