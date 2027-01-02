/* Three statements carried forward. VIEW.forward = one company, VIEW.forwards = every company of the category. Figures come from forward.py; `goods` and `bank` are the twins of the same functions there.
   Goods companies share their case and terms with the DCF page, so both pages always show the same plan. LINES holds each line once: its name, and its formula for the Excel file. */
"use strict";
{
const {$, $$, esc, none, num, sg, tone, link, srcs, more, chips, seg, box, table, empty, asked, ask, S, put, VIEW, heat} = INS, {cr, rs, pickr} = DCF;
const YEARS = 5, n0 = v => none(v) ? "–" : (Math.round(v) < 0 ? "−" : "") + Math.abs(Math.round(v)).toLocaleString("en-IN"), sum = (r, k, t = YEARS) => r.slice(0, t).reduce((a, x) => a + x[k], 0);

/* ---------- the sums ---------- */
function goods(b, o, c) {
  const rows = []; let s = b.s, q = {...o};
  for (let t = 1; t <= YEARS; t++) {
    const y = c.y || [], g = t <= y.length ? y[t - 1] : c.g, m = t >= c.mr ? c.m : b.m + (c.m - b.m) * t / c.mr, f = DCF.flow(s, s * (1 + g / 100), m, c.capex, c);
    const dep = f.s * c.dep / 100, oi = (q.inv + q.cash) * c.oi / 100, int = q.debt * c.kd / 100, pbt = f.e - dep + oi - int, tax = Math.max(0, pbt) * c.tax / 100, np = pbt - tax, own = np * o.own;
    const div = Math.max(0, own) * c.pay / 100, rep = Math.min(q.debt, o.debt * c.rep / 100), ocf = np + dep + int - oi - f.wc, left = q.cash + ocf - f.cap + oi - int - div - rep, nw = Math.max(0, -left), was = q.cash;
    q = {...q, fa: q.fa + f.cap - dep, net: q.net + f.wc, cash: left + nw, debt: q.debt - rep + nw, eq: q.eq + np - div};
    rows.push({s: f.s, g, m, e: f.e, dep, oi, int, pbt, tax, np, own, eps: own / b.n, div, wc: f.wc, ocf, cap: f.cap, rep, new: nw, f: f.f, fa: q.fa, inv: q.inv, cash: q.cash, net: q.net, debt: q.debt, eq: q.eq, dc: q.cash - was, work: q.cash + q.net, left: q.fa + q.inv + q.cash + q.net, right: q.debt + q.eq});
    s = f.s;
  }
  return rows;
}
function bank(b, o, c) {
  const rows = []; let a = o.a, eq = o.eq, due0 = o.due, fund0 = o.fund;
  for (let t = 1; t <= YEARS; t++) {
    const z = a * (1 + c.grow / 100), v = (a + z) / 2, s = v * c.yld / 100, int = v * c.cof / 100, oi = v * c.oth / 100, ex = v * c.exp / 100, pbt = s - int + oi - ex, tax = Math.max(0, pbt) * c.tax / 100, np = pbt - tax, own = np * o.own, div = Math.max(0, own) * c.pay / 100;
    const e1 = eq + np - div, due = z * o.due / o.a, fund = z - e1 - due;
    rows.push({v, s, int, oi, ex, pbt, tax, np, own, eps: own / b.n, div, a: z, eq: e1, due, fund, roe: eq + e1 > 0 ? 200 * np / (eq + e1) : null, roa: 100 * np / v, safe: 100 * e1 / z, da: z - a, kept: np - div, ddue: due - due0, dfund: fund - fund0, left: z, right: e1 + due + fund});
    a = z; eq = e1; due0 = due; fund0 = fund;
  }
  return rows;
}
const calc = (d, t) => (d.kind === "goods" ? goods : bank)(d.base, d.open, t);
const back = (r, pe, d, t) => { const v = Math.max(0, pe * r[t - 1].eps) + sum(r, "div", t) / d.base.n; return v > 0 ? 100 * ((v / d.price) ** (1 / t) - 1) : -100; };

/* ---------- each line once: name, formula for Excel. R(k) this year, R(k, 1) the year before, O(k) the opening column, T(k) a term ---------- */
const LINES = {
  goods: {
    g: ["Sales growth, %", null], s: ["Sales", (R, T) => `${R("s", 1)}*(1+${R("g")}/100)`], m: ["Margin, %", (R, T, O, Y) => `IF(${Y}>=${T("mr")},${T("m")},${O("m")}+(${T("m")}-${O("m")})*${Y}/${T("mr")})`], e: ["Operating profit", (R, T) => `${R("s")}*${R("m")}/100`],
    dep: ["Wear of plant", (R, T) => `${R("s")}*${T("dep")}/100`], oi: ["Earned on cash and investments", (R, T) => `(${R("inv", 1)}+${R("cash", 1)})*${T("oi")}/100`], int: ["Interest", (R, T) => `${R("debt", 1)}*${T("kd")}/100`], pbt: ["Profit before tax", R => `${R("e")}-${R("dep")}+${R("oi")}-${R("int")}`],
    tax: ["Tax", (R, T) => `MAX(0,${R("pbt")})*${T("tax")}/100`], np: ["Profit after tax", R => `${R("pbt")}-${R("tax")}`], own: ["Of that, for this company's shareholders", (R, T) => `${R("np")}*${T("own")}`], eps: ["Profit for each share, ₹", (R, T) => `${R("own")}/${T("n")}`], div: ["Dividends", (R, T) => `MAX(0,${R("own")})*${T("pay")}/100`],
    wc: ["Tied up in stock and unpaid bills", (R, T) => `(${R("s")}-${R("s", 1)})*${T("wc")}/100`], ocf: ["Cash from the business", R => `${R("np")}+${R("dep")}+${R("int")}-${R("oi")}-${R("wc")}`], cap: ["Spent on plant", (R, T) => `${R("s")}*${T("capex")}/100`], rep: ["Debt paid back", (R, T, O) => `MIN(${R("debt", 1)},${O("debt")}*${T("rep")}/100)`],
    new: ["Newly borrowed, only when cash would run out", R => `MAX(0,-(${R("cash", 1)}+${R("ocf")}-${R("cap")}+${R("oi")}-${R("int")}-${R("div")}-${R("rep")}))`],
    fa: ["Plant and work in progress", R => `${R("fa", 1)}+${R("cap")}-${R("dep")}`], inv: ["Investments", R => R("inv", 1)], cash: ["Cash", R => `${R("cash", 1)}+${R("ocf")}-${R("cap")}+${R("oi")}-${R("int")}-${R("div")}-${R("rep")}+${R("new")}`], net: ["Stock, bills and other assets, less what it owes on them", R => `${R("net", 1)}+${R("wc")}`],
    debt: ["Debt", R => `${R("debt", 1)}-${R("rep")}+${R("new")}`], eq: ["Net worth", R => `${R("eq", 1)}+${R("np")}-${R("div")}`], chk: ["Check: the two sides differ by", R => `${R("fa")}+${R("inv")}+${R("cash")}+${R("net")}-${R("debt")}-${R("eq")}`],
    f: ["Free cash, as the DCF page counts it", (R, T) => `${R("e")}-MAX(0,${R("e")}-${R("dep")})*${T("tax")}/100-${R("cap")}-${R("wc")}`]},
  lender: {
    a: ["Total assets", (R, T) => `${R("a", 1)}*(1+${T("grow")}/100)`], v: ["Average assets of the year", R => `(${R("a", 1)}+${R("a")})/2`], s: ["Interest earned", (R, T) => `${R("v")}*${T("yld")}/100`], int: ["Interest paid", (R, T) => `${R("v")}*${T("cof")}/100`], oi: ["Fees and other income", (R, T) => `${R("v")}*${T("oth")}/100`], ex: ["Costs and bad loans", (R, T) => `${R("v")}*${T("exp")}/100`],
    pbt: ["Profit before tax", R => `${R("s")}-${R("int")}+${R("oi")}-${R("ex")}`], tax: ["Tax", (R, T) => `MAX(0,${R("pbt")})*${T("tax")}/100`], np: ["Profit after tax", R => `${R("pbt")}-${R("tax")}`], own: ["Of that, for this company's shareholders", (R, T) => `${R("np")}*${T("own")}`], eps: ["Profit for each share, ₹", (R, T) => `${R("own")}/${T("n")}`], div: ["Dividends", (R, T) => `MAX(0,${R("own")})*${T("pay")}/100`],
    eq: ["Net worth", R => `${R("eq", 1)}+${R("np")}-${R("div")}`], due: ["Other dues", (R, T, O) => `${R("a")}*${O("due")}/${O("a")}`], fund: ["Deposits and borrowings", R => `${R("a")}-${R("eq")}-${R("due")}`], chk: ["Check: the two sides differ by", R => `${R("a")}-${R("eq")}-${R("due")}-${R("fund")}`],
    roe: ["Earned on ₹100 of net worth", R => `200*${R("np")}/(${R("eq", 1)}+${R("eq")})`], roa: ["Earned on ₹100 of assets", R => `100*${R("np")}/${R("v")}`], safe: ["Own money behind ₹100 of assets", R => `100*${R("eq")}/${R("a")}`]}};
/* what each tab shows: key, name when it differs, -1 when the money goes out, "b" for a total */
const TABS = {
  goods: {pl: [["s", 0, 1, "b"], ["g"], ["e"], ["m"], ["dep", 0, -1], ["oi"], ["int", 0, -1], ["pbt", 0, 1, "b"], ["tax", 0, -1], ["np", 0, 1, "b"], ["eps"]],
    bs: [["fa"], ["inv"], ["cash"], ["net"], ["work", "Those two together"], ["left", "All it has", 1, "b"], ["debt"], ["eq"], ["right", "Who paid for it", 1, "b"]],
    cf: [["np"], ["dep", "Wear, which takes no cash"], ["int", "Interest, counted further down"], ["oi", "Earned on cash, counted further down", -1], ["wc", 0, -1], ["ocf", 0, 1, "b"], ["cap", 0, -1], ["oi"], ["int", 0, -1], ["div", 0, -1], ["rep", 0, -1], ["new"], ["dc", "Change in cash", 1, "b"], ["cash", "Cash at the end"], ["f"]]},
  lender: {pl: [["s", 0, 1, "b"], ["int", 0, -1], ["oi"], ["ex", 0, -1], ["pbt", 0, 1, "b"], ["tax", 0, -1], ["np", 0, 1, "b"], ["eps"], ["roe"], ["roa"]],
    bs: [["a", "Loans, bonds and everything else it has", 1, "b"], ["fund"], ["due"], ["eq"], ["right", "Who paid for it", 1, "b"], ["safe"]], cf: [["da", "More assets than a year before", 1, "b"], ["kept", "Paid for by profit it kept"], ["ddue", "By other dues"], ["dfund", "By new deposits and borrowings"]]}};
const DEC = {g: 1, m: 1, eps: 1, roe: 1, roa: 2, safe: 1}, HOW = {pl: "Profit", bs: "Balance sheet", cf: "Cash flow"};

/* ---------- the terms: key, name, least, most, step, unit ---------- */
const FT = {
  goods: [["g", "Sales grow each year by", -10, 40, .5, "%"], ["m", "Margin before interest, wear and tax", 0, 60, .1, "%"], ["capex", "Spent on plant, of every ₹100 of sales", 0, 40, .1, "₹"], ["pay", "Share of profit paid out as dividend", 0, 90, 1, "%"], ["pe", "Price for ₹1 of profit in the last year", 2, 80, .5, "₹"],
    ["wc", "Cash tied up by each extra ₹100 of sales", 0, 60, .5, "₹"], ["dep", "Wear, of every ₹100 of sales", 0, 30, .1, "₹"], ["tax", "Tax rate", 0, 40, 1, "%"], ["kd", "Interest on its debt, a year", 0, 20, .1, "%"], ["oi", "Earned on its cash and investments, a year", 0, 15, .1, "%"], ["rep", "Debt paid back each year, of ₹100 owed today", 0, 20, 1, "₹"], ["mr", "Years until that margin is reached", 1, 5, 1, " years"]],
  lender: [["grow", "Assets grow each year by", 0, 35, .5, "%"], ["yld", "Interest earned on ₹100 of assets", 2, 25, .05, "₹"], ["cof", "Interest paid for ₹100 of assets", 0, 15, .05, "₹"], ["exp", "Costs and bad loans for ₹100 of assets", 0, 15, .05, "₹"], ["pe", "Price for ₹1 of profit in the last year", 2, 80, .5, "₹"],
    ["oth", "Fees and other income on ₹100 of assets", 0, 10, .05, "₹"], ["pay", "Share of profit paid out as dividend", 0, 90, 1, "%"], ["tax", "Tax rate", 0, 40, 1, "%"]]};
const show = (d, k, v) => { const t = FT[d.kind].find(t => t[0] === k), p = t[4] < .1 ? 2 : 1; return t[5] === "₹" ? `₹${num(v, p)}` : t[5] === "%" ? `${num(v, p)}%` : `${v}${v === 1 ? " year" : t[5]}`; };

/* ---------- which case is on ---------- */
const isX = (d, k) => d.kind === "goods" && k in d.x, xs = d => S("fwd.x", {})[d.isin] || {};
const cases = d => d.kind !== "goods" ? d.cases : DCF.cases(d).filter(c => c.mine || !Object.keys(c.set).length || c.id === DCF.state(d).c.id || Object.keys(c.set).some(k => k === "y" || FT.goods.some(t => t[0] === k)));      // a case that only changes the return asked for changes nothing here
const full = (d, c) => ({...d.terms, ...(d.x || {}), ...c.set});
function state(d) {
  if (d.kind === "goods") { const s = DCF.state(d), mod = {...s.mod, ...xs(d)}; delete mod.n; return {c: s.c, mod, t: {...d.x, ...s.t, ...xs(d)}, moved: Object.values(mod).some(v => v !== null)}; }
  const a = S("fwd.on", {})[d.isin] || {id: "past", mod: {}}, c = d.cases.find(x => x.id === a.id) || d.cases[0]; return {c, mod: a.mod, t: {...full(d, c), ...a.mod}, moved: Object.keys(a.mod).length > 0};
}
function keep(d, id, mod) {
  if (d.kind === "goods") { const x = {}, m = {}; for (const [k, v] of Object.entries(mod)) (isX(d, k) ? x : m)[k] = v; put("fwd.x", {...S("fwd.x", {}), [d.isin]: x}); DCF.keep(d, id, m); }
  else put("fwd.on", {...S("fwd.on", {}), [d.isin]: {id, mod}});
}
const src1 = (d, st, k) => k in st.mod ? `You set this. ${st.c.name} uses ${show(d, k, full(d, st.c)[k])}` : st.c.why[k] || (k in st.c.set && st.c.mine ? "From the case you saved" : d.why[k] || d.xwhy?.[k] || "");
const ends = d => { const [m, y] = d.to.split(" "); return Array.from({length: YEARS}, (_, t) => `${m} ${+y + t + 1}`); };

/* ---------- the answer ---------- */
const eps0 = d => d.h.np.at(-1) * d.open.own / d.base.n, pace = (a, b) => a > 0 && b > 0 ? 100 * ((b / a) ** (1 / YEARS) - 1) : null;
function bars(d, r) {
  const E = ends(d), L = [...d.cols.map((c, i) => [c === "now" ? "Latest year" : c, d.h.eps[i], ""]), ...r.map((x, t) => [E[t], x.eps, "f"])].filter(x => !none(x[1])), top = Math.max(...L.map(x => x[1]), .01);
  return `<figure class="fwb"><figcaption>Profit for each share, ₹</figcaption><ol>${L.map(([n, v, c]) => `<li class="${c}"><b class="${v < 0 ? "neg" : ""}">${num(v, Math.abs(v) < 100 ? 1 : 0)}</b><i style="height:${Math.max(1, 110 * Math.max(0, v) / top).toFixed(1)}px"></i><span>${n.replace(" ", "<br>")}</span></li>`).join("")}</ol><p class="mut"><i class="k"></i> Filed <i class="k f"></i> On these terms</p></figure>`;
}
function answer(d) {
  const st = state(d), r = calc(d, st.t), z = r.at(-1), nm = st.moved ? "On your terms" : `On “${esc(st.c.name)}”`, e0 = eps0(d), p = pace(e0, z.eps), ret = back(r, st.t.pe, d, YEARS), bond = d.rate.bond, borrowed = sum(r, "new");
  const need = z.eps > 0 ? (d.price * (1 + bond / 100) ** YEARS - sum(r, "div") / d.base.n) / z.eps : null, L = [];
  L.push(z.eps <= 0 ? `If the company still loses money in five years, a price for ₹1 of profit says nothing about the share.` : `If the share then trades at ${rs(st.t.pe)} for ₹1 of profit, somebody who buys at ${rs(d.price)} today gets <b class="${tone(ret)}">${sg(ret)}% a year</b>, dividends included.`);
  if (!none(need) && need > 0) L.push(`To match the ${num(bond, 2)}% a government bond pays, it must still trade at ${rs(need)} for ₹1 of profit.`);
  if (d.kind === "goods") L.push(borrowed > 1 ? `Its own cash does not pay for this plan. It has to borrow ${cr(borrowed)} on the way and owes ${cr(z.debt)} at the end.` : `The plan pays for itself. At the end it owes ${cr(z.debt)} and holds ${cr(z.cash + z.inv)} of cash and investments.`);
  else { const s0 = 100 * d.open.eq / d.open.a; L.push(`Its own money goes from ${rs(s0)} to ${rs(z.safe)} behind every ₹100 of assets.${z.safe < s0 - .5 ? " Lending that grows faster than its own money usually ends in a sale of new shares, which this sum leaves out." : ""}`); }
  return `<p class="asay">${nm}, profit for each share goes from ${rs(e0)} to <b>${rs(z.eps)}</b> in five years${none(p) ? "" : `, <b class="${tone(p)}">${sg(p)}% a year</b>`}.</p>${bars(d, r)}<ul class="ibl">${L.map(x => `<li>${x}</li>`).join("")}</ul>`;
}

/* ---------- the three statements ---------- */
function books(d) {
  const t = S("fwd.tab", "pl"), r = calc(d, state(d).t), E = ends(d), bal = t === "bs", h = d.h, o = d.open, at = d.cols.length - 1;
  const now = k => k === "work" ? o.cash + o.net : k === "left" ? o.fa + o.inv + o.cash + o.net : k === "right" ? (d.kind === "goods" ? o.debt + o.eq : o.eq + o.due + o.fund) : o[k];
  const was = (k, i) => {
    if (bal && i === at) return k === "safe" ? 100 * o.eq / o.a : now(k);
    if (t === "cf") return d.kind === "goods" ? k === "ocf" ? h.ocf[i] : null : null;
    if (k === "g") return i && i < at && h.s[i - 1] > 0 ? 100 * (h.s[i] / h.s[i - 1] - 1) : null;
    if (k === "m") return h.s[i] ? 100 * h.e[i] / h.s[i] : null; if (k === "work") return none(h.oa[i]) ? null : h.oa[i] - h.ol[i]; if (k === "safe") return h.a[i] ? 100 * h.eq[i] / h.a[i] : null; if (k === "tax") return none(h.pbt[i]) || none(h.np[i]) ? null : h.pbt[i] - h.np[i];
    if (k === "left") return none(h.oa?.[i]) ? null : h.fa[i] + h.inv[i] + h.oa[i] - h.ol[i]; if (k === "right") return d.kind === "goods" ? h.debt[i] + h.eq[i] : h.fund[i] + h.due[i] + h.eq[i];
    if (k === "roe" || k === "roa") { const q = h[k === "roe" ? "eq" : "a"]; return i && i < at && q[i] + q[i - 1] > 0 ? 200 * h.np[i] / (q[i] + q[i - 1]) : null; }
    return h[k]?.[i];
  };
  const cell = (v, k, sign, c) => `<td class="dr${c}">${none(v) ? "–" : k in DEC ? num(v, DEC[k]) : n0(v * sign)}</td>`, cols = d.cols.map((c, i) => [i, c === "now" ? bal ? d.last : "Last 4 quarters" : c]).filter(([i]) => t !== "cf" || d.kind === "goods" && i < at);
  const gap = Math.max(...r.map(x => Math.abs(x.left - x.right))), all = Math.max(...r.map(x => x.left));
  return `${table(`<th>₹ crore</th>${cols.map(c => `<th class="dr">${c[1]}</th>`).join("")}${E.map(e => `<th class="dr fw">${e}</th>`).join("")}`, TABS[d.kind][t].map(([k, n, sign = 1, b]) => `<tr class="${b ? "dct" : ""}"><td>${n || LINES[d.kind][k][0]}</td>${cols.map(([i]) => cell(was(k, i), k, sign, "")).join("")}${r.map(x => cell(x[k], k, sign, " fw")).join("")}</tr>`).join(""))}
    <p class="mut">${t === "bs" ? gap < .5 ? "Both sides agree in every year." : gap < Math.max(3, .002 * all) ? `Both sides agree in every year to within ${cr(gap)}, which is rounding in the filed accounts.` : `The two sides differ by ${cr(gap)}, which is already so in the sheet it opens from.` : t === "cf" ? d.kind === "goods" ? "A minus is money that leaves. The filed cash flow is not split the same way, so only its total is shown." : "A lender's filed cash flow moves with every deposit and loan and says little, so this shows who pays for its growth instead." : "Shaded years are sums on the terms above, not a forecast."}</p>`;
}

/* ---------- every case, and the grid of returns ---------- */
function beside(d) {
  const st = state(d), C = cases(d).map(c => [c.name, {...full(d, c), ...xs(d)}, c.id === st.c.id && !st.moved]); if (st.moved) C.push(["Your terms", st.t, true]); const R = C.map(c => calc(d, c[1])), G = d.kind === "goods";
  const row = (n, f) => `<tr><td>${n}</td>${R.map((r, i) => `<td class="dr${C[i][2] ? " dch" : ""}">${f(r, C[i][1])}</td>`).join("")}</tr>`, z = r => r.at(-1);
  return table(`<th>In five years</th>${C.map(c => `<th class="dr">${esc(c[0])}</th>`).join("")}`, [row(G ? "Sales, ₹ crore" : "Assets, ₹ crore", r => n0(G ? z(r).s : z(r).a)), row(G ? "Margin" : "Earned on ₹100 of net worth", r => G ? `${num(z(r).m)}%` : rs(z(r).roe)), row("Profit for each share", r => rs(z(r).eps)), row("Its growth a year", r => { const p = pace(eps0(d), z(r).eps); return none(p) ? "–" : `<span class="${tone(p)}">${sg(p)}%</span>`; }),
    ...(G ? [row("Debt, ₹ crore", r => n0(z(r).debt)), row("Cash and investments, ₹ crore", r => n0(z(r).cash + z(r).inv)), row("Borrowed on the way, ₹ crore", r => n0(sum(r, "new")))] : [row("Own money behind ₹100 of assets", r => rs(z(r).safe))]), row("Return a year at today's price", (r, t) => { const v = back(r, t.pe, d, YEARS); return `<b class="${tone(v)}">${sg(v)}%</b>`; })].join(""));
}
function grid(d) {
  const st = state(d), r = calc(d, st.t), E = ends(d), P = [1.4, 1.2, 1, .8, .6].map(x => +(st.t.pe * x).toFixed(1));
  return table(`<th>Price for ₹1 of profit</th>${E.map(e => `<th class="dr">${e}</th>`).join("")}`, P.map(p => `<tr><th>₹${num(p)}</th>${r.map((x, t) => { const v = back(r, p, d, t + 1); return `<td class="dr${p === +st.t.pe.toFixed(1) && t === YEARS - 1 ? " dcc" : ""}" style="${heat(v - d.rate.bond, 30)}">${x.eps <= 0 ? "–" : sg(v, 0) + "%"}</td>`; }).join("")}</tr>`).join(""));
}
const terms = d => { const st = state(d); return table(`<th>Term</th><th class="dr">This case</th><th>Where it comes from</th>`, FT[d.kind].map(t => `<tr><td>${t[1]}</td><td class="dr">${t[0] === "g" && st.t.y ? `${num(st.t.y[0])}% for ${st.t.y.length} years, then ${num(st.t.g)}%` : show(d, t[0], st.t[t[0]])}</td><td class="wrap">${esc(t[0] === "g" && st.t.y ? `${st.c.why.y}. Then: ${d.why.g}` : src1(d, st, t[0]))}</td></tr>`).join("")); };

/* ---------- the Excel file: a zip written by hand, every future year a live formula ---------- */
const CRC = Array.from({length: 256}, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ n >>> 1 : n >>> 1; return n >>> 0; });
function zip(files) {
  const te = new TextEncoder(), out = [], dir = []; let at = 0, size = 0;
  for (const [name, text] of files) {
    const n = te.encode(name), b = te.encode(text); let c = ~0; for (const x of b) c = CRC[(c ^ x) & 255] ^ c >>> 8; c = ~c >>> 0;
    const head = (sig, more) => { const v = new DataView(new ArrayBuffer(sig === 0x04034b50 ? 30 : 46)); v.setUint32(0, sig, true); let p = 4; if (more) { v.setUint16(p, 20, true); p += 2; } [20, 0x800, 0, 0, 0x5a21].forEach(x => { v.setUint16(p, x, true); p += 2; }); v.setUint32(p, c, true); v.setUint32(p + 4, b.length, true); v.setUint32(p + 8, b.length, true); v.setUint16(p + 12, n.length, true); if (more) v.setUint32(42, at, true); return new Uint8Array(v.buffer); };
    const a = head(0x04034b50), z = head(0x02014b50, true); out.push(a, n, b); dir.push(z, n); at += a.length + n.length + b.length; size += z.length + n.length;
  }
  const e = new DataView(new ArrayBuffer(22)); e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, size, true); e.setUint32(16, at, true); return new Blob([...out, ...dir, new Uint8Array(e.buffer)], {type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"});
}
const ABC = Array.from({length: 78}, (_, i) => (i > 25 ? String.fromCharCode(64 + Math.floor(i / 26)) : "") + String.fromCharCode(65 + i % 26)), X = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c])).replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g, "");
/* a cell is null, [text, style] or [number, style, formula]. Styles: 0 plain, 1 bold, 2 a number to change, 3 whole, 4 whole bold, 5 one decimal, 6 header, 7 wrapped, 8 two decimals */
const sheet = (rows, widths) => `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0" showGridLines="0"><pane xSplit="1" ySplit="4" topLeftCell="B5" activePane="bottomRight" state="frozen"/></sheetView></sheetViews><cols>${widths.map((w, i) => `<col min="${i + 1}" max="${i + 1}" width="${w}" customWidth="1"/>`).join("")}</cols><sheetData>${rows.map((r, y) => `<row r="${y + 1}">${r.map((c, x) => !c || none(c[0]) ? "" : typeof c[0] === "string" ? `<c r="${ABC[x]}${y + 1}" s="${c[1] || 0}" t="inlineStr"><is><t xml:space="preserve">${X(c[0])}</t></is></c>` : `<c r="${ABC[x]}${y + 1}" s="${c[1] || 0}">${c[2] ? `<f>${X(c[2])}</f>` : ""}<v>${c[0]}</v></c>`).join("")}</row>`).join("")}</sheetData></worksheet>`;
function excel(d) {
  const st = state(d), t = st.t, r = calc(d, t), E = ends(d), G = d.kind === "goods", o = d.open, L = LINES[d.kind], K = Object.keys(L), head = [[[`${d.name}: three statements carried forward`, 1]], [[`${st.moved ? "Your terms" : st.c.name}. ₹ crore unless it says otherwise. Sums on stated terms, not a forecast.`]], []];
  const TR = [...FT[d.kind].map(x => [x[0], `${x[1]}${x[5] === "%" ? ", %" : x[5] === "₹" ? ", ₹" : ""}`, t[x[0]], src1(d, st, x[0])]), ["price", "Price of one share today, ₹", d.price, `Close of ${d.on}`], ["n", "Shares, crore", d.base.n, "Market value over price"], ["own", "Part of the profit that is for this company's own shareholders", o.own, "Profit for each share times shares, against the whole profit"]], tat = Object.fromEntries(TR.map((x, i) => [x[0], i + 5])), T = k => `Terms!$B$${tat[k]}`;
  const one = [...head, [["Term", 6], ["Change these", 6], ["Where it comes from", 6]], ...TR.map(x => [[x[1]], [x[2], 2], [x[3] || "", 7]])];
  const all = [...K, "ret"], row = Object.fromEntries(all.map((k, i) => [k, i + 6])), sty = k => k in DEC ? k === "roa" ? 8 : 5 : ["s", "np", "ocf", "eq", "a"].includes(k) ? 4 : 3, first = G ? {s: d.base.s, m: d.base.m, ...o, own: null} : {...o, own: null};
  const two = [...head, [["₹ crore", 6], [`Opens from, ${d.last}`, 6], ...E.map(e => [`To ${e}`, 6])], [["Year"], null, ...E.map((_, i) => [i + 1, 3])],
    ...K.map(k => [[L[k][0], sty(k) === 4 ? 1 : 0], k in first && !none(first[k]) ? [first[k], 2] : null, ...r.map((x, i) => { const c = ABC[i + 2], R = (q, b = 0) => `${ABC[i + 2 - b]}${row[q]}`, v = k === "chk" ? x.left - x.right : x[k]; if (k === "g") { const y = t.y && i < t.y.length; return y ? [t.y[i], 2] : [x.g, 5, T("g")]; } return [v, sty(k), L[k][1](R, T, q => `$B$${row[q]}`, `${c}$5`)]; })]),
    [["Return a year to a buyer at today's price, %", 1], null, ...r.map((x, i) => { const c = ABC[i + 2], v = `(MAX(0,${T("pe")}*${c}${row.eps})+SUM($C$${row.div}:${c}$${row.div})/${T("n")})`; return [back(r, t.pe, d, i + 1), 5, `IF(${v}>0,100*((${v}/${T("price")})^(1/${c}$5)-1),-100)`]; })]];
  const H = d.h, names = G ? [["s", "Sales"], ["e", "Operating profit"], ["dep", "Wear of plant"], ["oi", "Other income"], ["int", "Interest"], ["pbt", "Profit before tax"], ["np", "Profit after tax"], ["eps", "Profit for each share, ₹"], ["fa", "Plant and work in progress"], ["inv", "Investments"], ["oa", "Other assets"], ["ol", "Other liabilities"], ["debt", "Debt"], ["eq", "Net worth"], ["ocf", "Cash from the business"], ["icf", "Cash from investing"], ["ccf", "Cash from lenders and owners"]] : [["s", "Interest earned"], ["int", "Interest paid"], ["oi", "Other income"], ["ex", "Costs, bad loans and wear"], ["pbt", "Profit before tax"], ["np", "Profit after tax"], ["eps", "Profit for each share, ₹"], ["a", "Total assets"], ["fund", "Deposits and borrowings"], ["due", "Other dues"], ["eq", "Net worth"]];
  const three = [...head.slice(0, 1), [[`Yearly accounts as collected by Screener, ${d.url}`]], [], [["₹ crore", 6], ...d.cols.map(c => [c === "now" ? `Last 4 quarters, balance sheet of ${d.last}` : c, 6])], ...names.map(([k, n]) => [[n], ...H[k].map(v => none(v) ? null : [v, k === "eps" ? 5 : 3])])];
  return book([["Terms", sheet(one, [52, 16, 90])], ["Statements", sheet(two, [56, 18, 14, 14, 14, 14, 14])], ["Filed", sheet(three, [34, 14, 14, 14, 22])]]);
}
function book(sheets) {                                                          // a whole .xlsx from sheets already written: [[name, xml]]
  const N = sheets.map((_, i) => i + 1);
  const fonts = '<fonts count="4"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font><font><sz val="11"/><color rgb="FF0000FF"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts>', xf = (n, f, fill = 0, al = "") => `<xf numFmtId="${n}" fontId="${f}" fillId="${fill}" borderId="0" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1"${al ? ' applyAlignment="1"' : ""}>${al}</xf>`, wrap = '<alignment wrapText="1" vertical="top"/>';
  const main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main", rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships", ct = "application/vnd.openxmlformats-officedocument.spreadsheetml.", decl = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';
  return zip([["[Content_Types].xml", `${decl}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="${ct}sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="${ct}styles+xml"/>${N.map(i => `<Override PartName="/xl/worksheets/sheet${i}.xml" ContentType="${ct}worksheet+xml"/>`).join("")}</Types>`],
    ["_rels/.rels", `${decl}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="${rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>`],
    ["xl/workbook.xml", `${decl}<workbook xmlns="${main}" xmlns:r="${rel}"><sheets>${sheets.map((x, i) => `<sheet name="${x[0]}" sheetId="${i + 1}" r:id="rId${i + 1}"/>`).join("")}</sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>`],
    ["xl/_rels/workbook.xml.rels", `${decl}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">${N.map(i => `<Relationship Id="rId${i}" Type="${rel}/worksheet" Target="worksheets/sheet${i}.xml"/>`).join("")}<Relationship Id="rId${N.length + 1}" Type="${rel}/styles" Target="styles.xml"/></Relationships>`],
    ["xl/styles.xml", `${decl}<styleSheet xmlns="${main}"><numFmts count="1"><numFmt numFmtId="164" formatCode="#,##0.0"/></numFmts>${fonts}<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF1F2A5C"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="9">${xf(0, 0)}${xf(0, 1)}${xf(4, 2)}${xf(3, 0)}${xf(3, 1)}${xf(164, 0)}${xf(0, 3, 2, wrap)}${xf(0, 0, 0, wrap)}${xf(4, 0)}</cellXfs></styleSheet>`],
    ...sheets.map((x, i) => [`xl/worksheets/sheet${i + 1}.xml`, x[1]])]);
}

/* ---------- drawing ---------- */
const PART = {answer, books, beside, grid, terms};
function paint(B, only) {
  const d = B.d.one, st = state(d); for (const [k, f] of Object.entries(PART)) { const e = $(`[data-p=${k}]`, B.el); if (e && (!only || only === k)) e.innerHTML = f(d); }
  for (const [k] of FT[d.kind]) { const v = $(`[data-lv=${k}]`, B.el), a = $("#fw-" + k, B.el), w = $(`[data-wy=${k}]`, B.el); if (v) v.textContent = show(d, k, st.t[k]); if (a) a.value = st.t[k]; if (w) w.textContent = k === "g" && st.t.y ? `After ${st.t.y.length} years at ${num(st.t.y[0])}%, which brokers expect` : src1(d, st, k); }
  $$("[data-act=case]", B.el).forEach(b => b.setAttribute("aria-pressed", b.dataset.v === st.c.id && !st.moved)); const s = $("[data-p=say]", B.el), b = $("[data-act=back]", B.el); if (s) s.textContent = st.moved ? `You changed some terms of “${st.c.name}”.` : st.c.say; if (b) b.hidden = !st.moved;
}
const slide = (d, st, [k, n, a, b, s]) => `<div class="islide"><label for="fw-${k}">${n}</label><b data-lv="${k}"></b><input id="fw-${k}" type="range" min="${Math.min(a, Math.floor(st.t[k]))}" max="${Math.max(b, Math.ceil(st.t[k] * 1.5))}" step="${s}" value="${st.t[k]}" data-in="lv" data-k="${k}"><p class="mut" data-wy="${k}"></p></div>`;
const notes = `<details class="idet"><summary>How the three statements are tied, and what they leave out</summary><ul class="ibl"><li>Year one is the twelve months after the newest four quarters. The balance sheet opens from the newest one filed.</li><li>A company that sells goods: sales give profit, wear and plant. Interest is charged on the debt at the start of the year, and its cash earns a return too. What is left after plant, dividends and debt paid back is added to cash. If cash would run out, it borrows exactly what is missing.</li><li>A lender: everything is counted for ₹100 of assets. Deposits and borrowings fill what its own money does not.</li><li>The free cash here is the same as on the DCF page, because both use the same case.</li><li>Left out: new shares issued or bought back, purchases of other companies, one off gains and losses, and a change in the tax law.</li></ul></details>`;

VIEW.forward = {
  load: o => ask("f_forward", {f: o.f, isin: o.a[0]}),
  html(D, o) {
    if (!D.found) return empty(esc(D.why)); const d = D.one; if (d.miss) return `${empty(`${esc(d.miss)}.`)}${srcs(D.src)}`;
    const st = state(d), T = FT[d.kind];
    return `<div class="ichips dcc0" role="group" aria-label="Case">${cases(d).map(c => `<button type="button" class="chip" data-act="case" data-v="${c.id}">${esc(c.name)}</button>`).join("")}</div><p class="lead2"><span data-p="say"></span> <button type="button" class="link" data-act="back" hidden>Undo my changes</button></p>
      <div class="asg"><section class="asc"><div class="wis one">${T.slice(0, 5).map(t => slide(d, st, t)).join("")}</div><details class="idet"><summary>${T.length - 5} more terms</summary><div class="wis one">${T.slice(5).map(t => slide(d, st, t)).join("")}</div></details></section><div><section class="asx" data-p="answer" aria-live="polite"></section></div></div>
      ${box("The three statements", `<div data-p="books"></div>`, `${seg("fwd.tab", Object.entries(HOW).map(([k, v]) => [k, d.kind === "lender" && k === "cf" ? "Who pays for growth" : v]), S("fwd.tab", "pl"))}<button type="button" class="chip" data-act="xl">Excel with live formulas</button>`)}
      ${box("All cases side by side", `<div data-p="beside"></div>`)}
      ${box("What a buyer at today's price would get", `<div data-p="grid"></div>`, "", `Return a year, dividends included, by what the share trades at and when. Green is above the ${num(d.rate.bond, 2)}% a government bond pays, red is below.`)}
      ${box("The terms used, and where each comes from", `<div data-p="terms"></div>`)}${d.kind === "goods" ? `<p>${more("#/dcf/" + d.isin, "What these years are worth today, on the same case")}</p>` : `<p>${more("#/dcf/" + d.isin, "What the share is worth on its net worth and what it earns")}</p>`}${notes}${srcs(D.src)}`;
  },
  run(el, D, o, B) { if (D.one && !D.one.miss) paint(B); },
  act: {
    lv(a, B) { const d = B.d.one, st = state(d), m = {...st.mod, [a.dataset.k]: +a.value}; if (a.dataset.k === "g" && st.t.y) m.y = null; keep(d, st.c.id, m); paint(B); },
    case(b, B) { keep(B.d.one, b.dataset.v, {}); paint(B); },
    back(b, B) { const d = B.d.one; keep(d, state(d).c.id, {}); paint(B); },
    xl(b, B) { const d = B.d.one, a = document.createElement("a"); a.href = URL.createObjectURL(excel(d)); a.download = `${(d.sym || d.isin).replace(/[^\w-]+/g, "")}-three-statements.xlsx`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); },
  },
};

VIEW.forwards = {
  load: o => ask("f_forward", {f: o.f}),
  html(D, o) {
    if (!D.found) return `${asked(D, o)}${empty(esc(D.why))}`;
    const w = S("fwd.set", "own"), by = S("fwd.by", "w"), ok = {own: r => r.w > .02, bm: r => r.b > .02, all: () => true}, R = D.rows.filter(ok[w]).sort((a, b) => by === "ret" ? (b.ret ?? -999) - (a.ret ?? -999) : by === "eg" ? (b.eg ?? -999) - (a.eg ?? -999) : Math.max(b.w, b.b) - Math.max(a.w, a.b)), own = D.rows.filter(ok.own), good = own.filter(r => r.low > 0);
    const lend = R.some(r => r.kind === "lender"), tr = r => `<tr><td><a href="#/forward/${r.isin}">${esc(r.name)}</a><small>${r.w > .02 ? `You ${num(r.w, 2)}%` : "Not held"}</small></td><td class="dr ${tone(r.eg)}">${none(r.eg) ? "–" : sg(r.eg) + "%"}</td><td class="dr">₹${num(r.pe)}</td><td class="dr" style="${heat(r.ret, 40)}">${sg(r.ret)}%</td><td class="dr" style="${heat(r.low, 40)}">${sg(r.low)}%</td><td class="dr">${none(r.d0) ? "–" : `${n0(r.d0)} → ${n0(r.d1)}`}</td>${lend ? `<td class="dr">${none(r.safe) ? "–" : rs(r.safe)}</td>` : ""}</tr>`;
    return `${asked(D, o)}<div class="asp"><p class="lead2">Open a company to change its terms, read the three statements and take them away in Excel.</p><div class="asq">${pickr("Pick a company", "forward")}</div></div>
      ${box("Five years on, if each goes on as in its own past", `${own.length ? `<p class="asay">Of the ${own.length} companies you hold that the sum works for, ${good.length} would still make money for a buyer today if they repeat their past and the market pays 30% less for each rupee of their profit.</p>` : ""}${chips("fwd.set", [["own", "You hold", own.length], ["bm", "In the benchmark", D.rows.filter(ok.bm).length], ["all", "All", D.rows.length]], w)}<div class="aso"><span class="mut">Order by</span>${seg("fwd.by", [["w", "Weight"], ["eg", "Profit growth"], ["ret", "Return"]], by)}</div>${R.length ? table(`<th>Company</th><th class="dr">Profit for each share, a year</th><th class="dr">Price for ₹1 of profit, at most ₹60</th><th class="dr">Return a year at that price</th><th class="dr">If it falls 30%</th><th class="dr">Debt now and then, ₹ crore</th>${lend ? '<th class="dr">Own money behind ₹100, lenders</th>' : ""}`, R.map(tr).join(""), "fwt") : empty("None in this list.")}`)}
      ${D.no.length ? `<details class="idet"><summary>${D.no.length} companies the sum does not work for</summary><ul class="ibl">${D.no.map(x => `<li><b>${esc(x[0])}</b>: ${esc(x[1])}.</li>`).join("")}</ul></details>` : ""}${notes}${srcs(D.src)}`;
  },
};
window.FWD = {calc, state, excel, full, back, book, sheet};                                     // for the test that reads the Excel file back
}
