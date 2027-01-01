/* My trades: were they right, and was it more than luck? Marks come from marks.py. */
"use strict";
{
const {$, esc, none, num, sg, tone, FILE, srcs, chips, pick, box, empty, asked, ask, S, put, VIEW, mon, plur} = INS;
const HZ = [["3", "After 3 months"], ["6", "After 6 months"], ["12", "After a year"]], V = m => none(m.right) ? null : m.right > m.luck[2] ? 1 : m.right < m.luck[0] ? -1 : 0, WORD = {1: "Better than luck", 0: "Can be luck", "-1": "Worse than luck"};
/* the bar: the grey band is what blind picks score, the mark is what the trades scored. 20 to 80 in 100 fills the width */
const X = v => Math.max(0, Math.min(100, (v - 20) / .6)), bar = m => none(m.right) ? `<span class="mut">Too few trades</span>` : `<span class="mkb" role="img" aria-label="${m.right} in 100 right, luck gives ${m.luck[0]} to ${m.luck[2]}"><i style="left:${X(m.luck[0])}%;width:${X(m.luck[2]) - X(m.luck[0])}%"></i><u style="left:${X(m.luck[1])}%"></u><b class="${V(m) > 0 ? "g" : V(m) < 0 ? "r" : ""}" style="left:${X(m.right)}%"></b></span>`;
const line = (name, m, note = "") => `<li><span>${name}${note ? `<small>${note}</small>` : ""}</span>${bar(m)}<span class="n">${none(m.right) ? "" : `<b>${m.right} in 100</b><small>${m.n} trades</small>`}</span><span class="v ${V(m) > 0 ? "pos" : V(m) < 0 ? "neg" : "mut"}">${none(m.right) ? "" : WORD[V(m)]}</span></li>`;
const KEY = `<p class="mkk"><i class="a"></i>What blind picks would score <i class="b"></i>What these trades scored</p>`;

function rivals(D, s) {
  const k = S("mk.side", "all"), R = [...s.funds].sort((a, b) => none(a[k].right) - none(b[k].right) || (b[k].right - b[k].luck?.[1]) - (a[k].right - a[k].luck?.[1]));
  return box("You beside your rivals", `${chips("mk.side", [["all", "All trades", null], ["buy", "Purchases", null], ["sell", "Sales", null]], k)}${KEY}<ul class="mkl">${R.map(f => line(f.me ? "<b>You</b>" : `<button type="button" class="link" data-set="mk.who" data-v="${esc(f.key)}">${esc(f.name)}</button>`, f[k], none(f.swap.won) ? "" : `bought beat sold in ${f.swap.won} of ${f.swap.n} months`)).join("")}</ul>`, "", "Ordered by how far each stands from its own luck. Sales are easier to get right than purchases, because in most months more shares trail the benchmark than beat it. So compare the mark with its band, not one mark with another.");
}
function parts(D, s) {
  const P = s.parts.filter(p => p[1].length), k = S("mk.part", P[0]?.[0]), p = P.find(x => x[0] === k) || P[0]; if (!p) return "";
  return box(D.me ? "Where you are right and wrong" : `Where ${esc(D.name)} is right and wrong`, `${chips("mk.part", P.map(x => [x[0], x[0], null]), p[0])}${KEY}<ul class="mkl">${p[1].map(([n, m]) => line(esc(n), m, `${sg(m.worth, 2)} points of the fund`)).join("")}</ul>`, "", "Only groups with 12 trades or more. Cut into this many groups, one or two will stand outside the band by chance alone.");
}
function swaps(D, s) {
  const W = s.swaps; if (W.length < 6) return ""; const mx = Math.max(...W.map(w => Math.abs(w[3])), 1), h = S("mk.h", "6");
  const won = W.filter(w => w[3] > 0).length;
  return box("Was it worth swapping?", `<p class="asay">In ${won} of ${W.length} months what ${D.me ? "you" : esc(D.name)} bought went on to beat what was sold.</p><div class="mks" role="img" aria-label="Difference by month">${W.map(w => `<span data-tip="${esc(mon(w[0]))}: bought ${sg(w[1], 1)}, sold ${sg(w[2], 1)}" tabindex="0"><i class="${w[3] > 0 ? "g" : "r"}" style="height:${Math.max(1, 48 * Math.abs(w[3]) / mx)}%;${w[3] > 0 ? "bottom:50%" : "top:50%"}"></i></span>`).join("")}</div><div class="mkx"><span>${esc(mon(W[0][0]))}</span><span>${esc(mon(W.at(-1)[0]))}</span></div>`, "", `One bar for each month with both a purchase and a sale. Up means the purchases did better over the next ${h === "12" ? "year" : h + " months"}, by up to ${num(mx, 0)} points.`);
}
function table(D) {
  const h = S("mk.h", "6"), f = S("mk.f", "all"), by = S("mk.by", "best"), n = S("mk.n", 20), good = r => none(r.a[h]) ? null : (r.buy ? 1 : -1) * r.a[h], F = {all: () => true, buy: r => r.buy, sell: r => !r.buy, old: r => !none(r.a[h])};
  const w = r => none(good(r)) ? null : Math.abs(r.bp) * good(r) / 100, R = D.rows.filter(F[f]).filter(r => by === "new" || !none(good(r))); if (by === "best") R.sort((a, b) => w(b) - w(a)); if (by === "worst") R.sort((a, b) => w(a) - w(b));
  const c = (r, k) => none(r.a[k]) ? `<span class="mut">–</span>` : `<span class="${(r.buy ? 1 : -1) * r.a[k] > 0 ? "pos" : "neg"}">${sg(r.a[k], 1)}</span>`, riv = r => [r.with ? `${r.with} did the same` : "", r.against ? `${r.against} did the opposite` : ""].filter(Boolean).join(", ") || "None traded it";
  return box("Every trade", `<div class="aso">${chips("mk.f", [["all", "All", D.rows.length], ["buy", "Purchases", D.rows.filter(F.buy).length], ["sell", "Sales", D.rows.filter(F.sell).length]], f)}${pick("mk.by", [["new", "Newest first"], ["best", "Helped the fund most"], ["worst", "Cost the fund most"]], by, "Order by")}</div><div class="tblw"><table class="mkt"><thead><tr><th>Month</th><th>Company</th><th>Trade</th><th>Part of the fund</th><th>3 months</th><th>6 months</th><th>1 year</th><th>To now</th><th>Right?</th><th>Rivals around then</th></tr></thead><tbody>${R.slice(0, n).map(r => `<tr><td>${esc(mon(r.p))}</td><td><a href="${FILE(r.isin)}">${esc(r.name)}</a><small>${esc(r.seg)}</small></td><td>${esc(r.what)}${none(r.ch) ? "" : ` ${sg(r.ch, 0)}%`}<small>₹${num(Math.abs(r.cr), r.cr > -10 && r.cr < 10 ? 1 : 0)} crore</small></td><td>${num(Math.abs(r.bp), 2)}%</td><td>${c(r, 3)}</td><td>${c(r, 6)}</td><td>${c(r, 12)}</td><td>${c(r, 0)}</td><td>${none(good(r)) ? `<span class="mut">Too new</span>` : good(r) > 0 ? "Right" : "Wrong"}</td><td>${riv(r)}</td></tr>`).join("")}</tbody></table></div>${R.length > n ? `<button type="button" class="act" data-act="more">Show ${Math.min(40, R.length - n)} more of ${R.length - n}</button>` : ""}`, "", `Points the share ran ahead of or behind ${esc(D.bench)} after the month of the trade. Green means the trade was right: a purchase that ran ahead, or a sale that fell behind.`);
}
VIEW.marks = {
  again: /^mk\.who$/, load: o => ask("f_marks", {f: o.f, who: S("mk.who", "")}),
  html(D, o) {
    if (!D.found) return `${asked(D, o)}${empty(esc(D.why))}`;
    const h = S("mk.h", "6"), s = D.spans[h], f = s.funds.find(x => x.who), all = f.all;
    return `${asked(D, o)}<div class="aso">${chips("mk.h", HZ.map(x => [...x, null]), h)}${pick("mk.who", D.funds.map(x => [x[2] ? "" : x[0], x[2] ? "Your fund" : x[1]]), D.me ? "" : D.key, "Whose trades")}</div><p class="lead2">${D.say[h].map(esc).join(" ")}</p>
      ${none(all.right) ? "" : `<ul class="mkl">${line("All trades", all, `worth ${sg(all.worth, 1)} points of the fund in all`)}${line("Purchases", f.buy)}${line("Sales", f.sell)}</ul>${KEY}`}
      ${rivals(D, s)}${swaps(D, s)}${parts(D, s)}${table(D)}
      <details class="idet"><summary>How a trade is marked</summary><ul class="ibl"><li>A trade is a change in the number of shares between two monthly files, from ${esc(D.from)} to ${esc(D.to)}. When new money comes in a fund buys a little of everything, so a change close to that month's usual change is not counted.</li><li>The mark starts at the end of the month of the file. The price really paid is not public, so a good or bad fill inside the month is not seen.</li><li>Blind picks: each share traded is swapped for another one drawn at random from all that the benchmark or any of these funds held that month, 300 times over. Nine in ten of those draws land in the band.</li><li>A sale can be right for other reasons, such as money leaving the fund or a limit on size. The files do not say why.</li><li>Costs and tax are left out.</li></ul></details>${srcs(D.src)}`;
  },
  act: {more(b, B) { put("mk.n", S("mk.n", 20) + 40); B.draw(); }},
};
}
