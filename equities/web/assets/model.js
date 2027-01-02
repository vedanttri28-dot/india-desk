/* One company as a workbook: profit, balance sheet, cash flow and DCF, by year and by quarter, with a bar for every term. VIEW.model. Figures come from workbook.py.
   `run` does the sums. ROWS holds every line of the sheet once: its name, its value and its formula, so the page, the formula bar and the Excel file cannot disagree.
   With nothing moved, `run` gives the value of DCF.value and the statements of forward.js; tests/model.test.js holds both to it. */
"use strict";
{
const {$, $$, esc, none, num, sg, tone, link, srcs, seg, box, table, empty, ask, S, put, VIEW, heat} = INS, {cr, rs} = DCF;
const YQ = 5, NQ = 20, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), n0 = v => none(v) ? "" : (Math.round(v) < 0 ? "−" : "") + Math.abs(Math.round(v)).toLocaleString("en-IN");
const sumq = (Q, k, t) => Q[k][4 * t - 4] + Q[k][4 * t - 3] + Q[k][4 * t - 2] + Q[k][4 * t - 1];

/* ---------- every bar. key, name, least, most, step, unit, what it does. "one" = one number for the whole plan, otherwise a number for every year and quarter ---------- */
const BARS = {
  goods: [
    ["Sales", [["g", "Sales growth in a year", -40, 60, .5, "%"], ["dem", "Demand, more or less than planned", -60, 60, 1, "%", "Volume against the plan, in every year it is set."], ["pr", "Own price rise, beyond passing on costs", -20, 30, .5, "%", "Goes straight to profit, and loses some buyers."]]],
    ["Costs", [["m", "Operating margin in the plan", -20, 70, .1, "%", "Before any of the changes below."], ["mat", "Materials used, of ₹100 of sales", 0, 95, .1, "₹"], ["stf", "Staff, of ₹100 of sales", 0, 70, .1, "₹"], ["wage", "Pay rises beyond the plan", -10, 40, .5, "%"]]],
    ["Outside prices", [["raw", "Raw material prices, against today", -60, 120, 1, "%", "Metals, chemicals, cotton, whatever it buys."], ["oil", "Crude oil, against today", -60, 150, 1, "%"], ["fx", "Rupees for a dollar, against today", -15, 40, .5, "%", "Up means a weaker rupee."], ["rate", "Interest rates, against today", -4, 6, .25, "pts", "Moves its loans, its deposits and the return investors ask for."]]],
    ["Government and rules", [["tax", "Company tax rate", 0, 45, .5, "%"], ["gst", "GST, points added or cut", -18, 22, 1, "pts", "Buyers pay it, so it moves volume and not the price the company books."], ["duty", "Import duty, points added or cut", -20, 50, 1, "pts", "On the part of its costs paid in foreign money."], ["cap", "Price cut ordered by a regulator", 0, 50, .5, "%"], ["rule", "Cost of meeting new rules, of ₹100 of sales", 0, 15, .1, "₹"], ["sub", "Support from the government, of ₹100 of sales", 0, 20, .1, "₹"], ["stop", "Sales stopped by a ban or a shutdown", 0, 100, 1, "%"]]],
    ["Plant, cash and debt", [["capex", "Spent on plant, of ₹100 of sales", 0, 60, .1, "₹"], ["dep", "Wear of plant, of ₹100 of sales", 0, 40, .1, "₹"], ["wc", "Cash tied up by each extra ₹100 of sales", -40, 80, .5, "₹"], ["pay", "Profit paid out as dividend", 0, 100, 1, "%"], ["kd", "Interest on its debt", 0, 20, .1, "%"], ["oi", "Earned on its cash and investments", 0, 15, .1, "%"], ["rep", "Debt paid back each year, of today's", 0, 50, 1, "%"]]],
    ["How a shock reaches it", [["mat0", "Materials today, of ₹100 of sales", 0, 95, .1, "₹", "", "one"], ["stf0", "Staff today, of ₹100 of sales", 0, 70, .1, "₹", "", "one"], ["oilsh", "Costs that follow crude, of ₹100 of sales", 0, 80, .5, "₹", "", "one"], ["fxr", "Sales earned in foreign money", 0, 100, .5, "%", "", "one"], ["fxc", "Costs paid in foreign money, of ₹100 of sales", 0, 100, .5, "₹", "", "one"], ["pass", "Extra cost that customers pay for", 0, 100, 5, "%", "", "one"], ["el", "Volume lost when its price rises 1%", 0, 4, .1, "%", "", "one"], ["fix", "Staff and other costs that stay when volume falls", 0, 100, 5, "%", "", "one"]]],
    ["What it is worth", [["w", "Return investors ask for in a year", 6, 22, .1, "%", "", "one"], ["tg", "Growth for ever after the last year", 0, 8, .1, "%", "", "one"], ["tc", "Spent on plant after that, of ₹100 of sales", 0, 40, .1, "₹", "", "one"], ["pe", "Price for ₹1 of profit in year five", 2, 90, .5, "₹", "", "one"]]]],
  lender: [
    ["Growth", [["grow", "Assets grow in a year", -20, 50, .5, "%"], ["dem", "Loan demand, more or less than planned", -20, 20, .5, "pts"]]],
    ["What it earns and pays", [["yld", "Interest earned on ₹100 of assets", 2, 25, .05, "₹"], ["cof", "Interest paid for ₹100 of assets", 0, 15, .05, "₹"], ["oth", "Fees and other income on ₹100 of assets", -2, 12, .05, "₹"], ["exp", "Costs and bad loans for ₹100 of assets", 0, 18, .05, "₹"]]],
    ["Outside forces and rules", [["repo", "RBI policy rate, against today", -3, 4, .25, "pts"], ["bad", "Extra bad loans, of ₹100 of assets", -1, 8, .05, "₹"], ["crr", "Money that must lie idle with the RBI, points added", -4, 10, .25, "pts"], ["fee", "Fees cut by a rule", 0, 100, 1, "%"], ["tax", "Company tax rate", 0, 45, .5, "%"], ["pay", "Profit paid out as dividend", 0, 100, 1, "%"]]],
    ["How a shock reaches it", [["fl", "Loans whose rate follows the RBI", 0, 100, 5, "%", "", "one"], ["fd", "Deposits and loans taken whose rate follows", 0, 100, 5, "%", "", "one"]]],
    ["What it is worth", [["w", "Return its owners ask for in a year", 6, 22, .1, "%", "", "one"], ["tg", "Growth for ever after the last year", 0, 8, .1, "%", "", "one"], ["tr", "Earned on ₹100 of net worth after that", 4, 25, .1, "₹", "", "one"], ["pe", "Price for ₹1 of profit in year five", 2, 60, .5, "₹", "", "one"]]]]};
const LIST = k => BARS[k].flatMap(g => g[1]), DEF = {goods: Object.fromEntries(LIST("goods").map(b => [b[0], b])), lender: Object.fromEntries(LIST("lender").map(b => [b[0], b]))};
const ZERO = new Set(["dem", "pr", "wage", "raw", "oil", "fx", "rate", "gst", "duty", "cap", "rule", "sub", "stop", "repo", "bad", "crr", "fee"]), ONE = (kind, k) => DEF[kind][k][7] === "one";

/* ---------- the plan under the bars ---------- */
function plans(d) {
  const L = d.like, own = (d.kind === "goods" ? DCF.cases(d) : d.cases).map(c => ({...c, set: c.set})), out = [...own];
  if (L?.g5) {
    const G = d.kind === "goods", mk = (id, name, j, say) => ({id, name, say, set: G ? {g: L.g5[j], m: +(d.base.m + (j === 1 ? 0 : L.m5?.[j] ?? 0)).toFixed(1), mr: 5} : {grow: L.g5[j], ...(j === 1 || !L.m5 ? {} : {exp: +(d.terms.exp - L.m5[j]).toFixed(2)})}, why: {}});
    out.unshift(mk("h1", "What history suggests", 1, `It grows at the middle pace of the company years most like it, ${num(L.g5[1])}% a year, and ${G ? "keeps the margin of its last four quarters" : "earns and pays what it does today"}.`), mk("h0", "History, weaker quarter", 0, "The weaker quarter of those years, in growth and in margin together. Both at once is rarer than one in four."), mk("h2", "History, better quarter", 2, "The better quarter of those years, in growth and in margin together. Both at once is rarer than one in four."));
  }
  return out;
}
const K0 = () => ({plan: "past", mix: 0, all: {}, y: {}, q: {}, n: 10});
const state = d => { const s = {...K0(), ...(S("mdl.on", {})[d.isin] || {})}; if (!plans(d).some(p => p.id === s.plan)) s.plan = plans(d).find(p => p.id === "past")?.id || plans(d)[0].id; return s; };
const keep = (d, s) => put("mdl.on", {...S("mdl.on", {}), [d.isin]: s});
const moved = s => s.mix || s.n !== 10 || [s.all, s.y, s.q].some(o => Object.keys(o).length);

/* the number of one term in year t (1 to n), before quarters are looked at */
function terms(d, s) {
  const P = plans(d), p = P.find(x => x.id === s.plan) || P[0], by = id => P.find(x => x.id === id)?.set || {}, G = d.kind === "goods", T = {...d.terms, ...(d.x || {}), ...p.set}, N = p.set.n && s.n === 10 ? p.set.n : s.n, x = s.mix / 100;
  const lean = k => { if (!x) return 0; const mid = d.terms[k], a = by(x > 0 ? "good" : "hard")[k]; return none(a) ? 0 : Math.abs(x) * (a - mid); };      // the overall bar: all the way is the company's own good or hard years
  const c = {...T, tg: s.all.tg ?? T.tg ?? d.dcf.tg, w: s.all.w ?? (G ? T.w : d.dcf.ke), tc: s.all.tc ?? T.tc, tr: s.all.tr ?? d.dcf?.tr, pe: s.all.pe ?? T.pe, n: N};
  const cost = d.cost, E = d.ex || {}, first = {mat0: cost ? cost.mat : E.raw ? Math.min(95, E.raw.v) : 0, stf0: cost ? cost.staff : 0, oilsh: E.fuel?.v ?? 0, fxr: Math.min(100, E.fxr?.v ?? 0), fxc: Math.min(100, E.fxc?.v ?? 0), pass: 50, el: 1, fix: 50, fl: 60, fd: 40};
  for (const k in first) c[k] = s.all[k] ?? first[k];
  const base = (k, t) => {
    if (k === "g") { const y = c.y || [], a = (t <= y.length && !x ? y[t - 1] : c.g + lean("g")), e = s.all.g ?? a; if (t <= 5) return s.all.g ?? a; const g5 = val("g", 5); return N > 5 ? g5 + (c.tg - g5) * (t - 5) / (N - 5) : e; }
    if (k === "grow") { if (t <= 5) return s.all.grow ?? c.grow + (x ? 3 * x : 0); const g5 = val("grow", 5); return g5 + (c.tg - g5) * (t - 5) / (N - 5); }
    if (k in s.all) return s.all[k];
    if (k === "m") { const z = c.m + lean("m"), r = c.mr || 1; return t >= r ? z : d.base.m + (z - d.base.m) * t / r; }
    if (k === "mat") return c.mat0; if (k === "stf") return c.stf0; if (ZERO.has(k)) return 0;
    return c[k] + (G ? 0 : lean(k));
  };
  const val = (k, t) => s.y[k]?.[t] ?? base(k, t), q = (k, j) => s.q[k]?.[j];
  return {c, val, q, base, name: p.name, p};
}

/* ---------- the sums ---------- */
function shop(B, v, c) {                                                        // one stretch of time of a company that sells things: B is the sales the plan had
  const extra = (c.oilsh * v.oil + c.fxc * (v.fx + v.duty)) / 100, all = v.mat * v.raw / 100 + extra + v.stf * v.wage / 100, px = c.pass * all / 100 + v.pr - v.cap;
  const vol = Math.max(-100, -c.el * (px + v.gst) + v.dem - v.stop), a = 1 + vol / 100, f = 1 + (1 - c.fix / 100) * vol / 100, u = B / 100;
  const s = B * a * (1 + (px + c.fxr * v.fx / 100) / 100), mats = u * v.mat * (1 + v.raw / 100) * a, ext = u * extra * a, staff = u * v.stf * (1 + v.wage / 100) * f, oth = u * (100 - v.m - c.mat0 - c.stf0) * f, rule = u * v.rule * a, sub = u * v.sub * a;
  return {plan: B, px, vol, s, mats, ext, staff, oth, rule, sub, e: s - mats - ext - staff - oth - rule + sub};
}
const OPS = ["plan", "s", "mats", "ext", "staff", "oth", "rule", "sub", "e"], VG = ["m", "mat", "stf", "wage", "raw", "oil", "fx", "duty", "gst", "pr", "cap", "dem", "stop", "rule", "sub"];
function run(d, s) {
  const X = terms(d, s), {c, val, q} = X, N = c.n, Y = {}, Q = {}, push = (O, r) => { for (const k in r) (O[k] = O[k] || []).push(r[k]); };
  if (d.kind !== "goods") return bank(d, s, X);
  const o = d.open, was = d.share.map(h => h * d.base.s);
  for (let j = 0; j < NQ && j < 4 * N; j++) {
    const t = Math.floor(j / 4) + 1, v = {}; for (const k of VG) v[k] = q(k, j) ?? val(k, t) + (k === "m" ? d.sea[j % 4] : 0);
    const g = q("g", j) ?? val("g", t), B = (j < 4 ? was[j] : Q.plan[j - 4]) * (1 + g / 100); push(Q, {g, ...v, ...shop(B, v, c)});
  }
  let Z = {...o}, s0 = d.base.s, df = 1, pv = 0;
  for (let t = 1; t <= N; t++) {
    const v = {}; for (const k of [...VG, "tax", "rate", "capex", "dep", "wc", "pay", "kd", "oi", "rep"]) v[k] = val(k, t);
    let r; if (t <= YQ) { r = {}; for (const k of OPS) r[k] = sumq(Q, k, t); } else r = shop(Y.plan[t - 2] * (1 + val("g", t) / 100), v, c);
    const e = r.e, dep = r.s * v.dep / 100, oi = (Z.inv + Z.cash) * Math.max(0, v.oi + v.rate) / 100, int = Z.debt * Math.max(0, v.kd + v.rate) / 100, pbt = e - dep + oi - int, tx = Math.max(0, pbt) * v.tax / 100, np = pbt - tx, own = np * o.own, div = Math.max(0, own) * v.pay / 100;
    const cap = r.s * v.capex / 100, wcf = (r.s - s0) * v.wc / 100, rep = Math.min(Z.debt, o.debt * v.rep / 100), ocf = np + dep + int - oi - wcf, left = Z.cash + ocf - cap + oi - int - div - rep, nw = Math.max(0, -left), c0 = Z.cash;
    Z = {...Z, fa: Z.fa + cap - dep, net: Z.net + wcf, cash: left + nw, debt: Z.debt - rep + nw, eq: Z.eq + np - div};
    const dt = Math.max(0, e - dep) * v.tax / 100, f = e - dt - cap - wcf, ask_ = c.w + v.rate; df /= 1 + ask_ / 100; pv += f * df;
    push(Y, {g: val("g", t), ...v, ...Object.fromEntries(OPS.map(k => [k, r[k]])), sg: 100 * (r.s / s0 - 1), em: 100 * e / r.s, deps: dep, ois: oi, ints: int, pbt, taxs: tx, np, own, eps: own / d.base.n, div, caps: cap, wcf, reps: rep, nw, ocf, dc: Z.cash - c0, fa: Z.fa, inv: Z.inv, cash: Z.cash, net: Z.net, debt: Z.debt, eq: Z.eq, as: Z.fa + Z.inv + Z.cash + Z.net, li: Z.debt + Z.eq, dt, f, ask: ask_, df, pvf: f * df});
    s0 = r.s;
  }
  const z = N - 1, s1 = s0 * (1 + c.tg / 100), m = Y.e[z] / s0, el = s1 * m, dl = s1 * Y.dep[z] / 100, fl = el - Math.max(0, el - dl) * Y.tax[z] / 100 - s1 * c.tc / 100 - (s1 - s0) * Y.wc[z] / 100, k = Y.ask[z];
  const tv = k > c.tg && s0 > 0 ? fl / ((k - c.tg) / 100) * df : null, b = d.base, eq = none(tv) ? null : pv + tv + b.cash - b.debt - b.minor;
  spread(Y, Q, o, d, Math.min(N, YQ)); return done(d, {Y, Q, c, X, N, pv, tv, fl, eqv: eq, v: none(eq) ? null : eq / b.n});
}
function spread(Y, Q, o, d, n) {                                                // wear, interest, plant and dividends are spread evenly over the quarters of their year
  const B = {fa: o.fa, inv: o.inv, cash: o.cash, net: o.net, debt: o.debt, eq: o.eq}; for (const k of ["deps", "ois", "ints", "pbt", "taxs", "np", "own", "eps", "div", "caps", "wcf", "reps", "nw", "ocf", "dc", "fa", "inv", "cash", "net", "debt", "eq", "as", "li", "em"]) Q[k] = [];
  for (let j = 0; j < 4 * n; j++) {
    const i = Math.floor(j / 4), y = k => Y[k][i] / 4, pbt = Q.e[j] - y("deps") + y("ois") - y("ints"), tx = Y.pbt[i] > 0 ? Y.taxs[i] * pbt / Y.pbt[i] : 0, np = pbt - tx, ocf = np + y("deps") + y("ints") - y("ois") - y("wcf"), dc = ocf - y("caps") + y("ois") - y("ints") - y("div") - y("reps") + y("nw");
    B.fa += y("caps") - y("deps"); B.net += y("wcf"); B.cash += dc; B.debt += y("nw") - y("reps"); B.eq += np - y("div");
    const r = {deps: y("deps"), ois: y("ois"), ints: y("ints"), pbt, taxs: tx, np, own: np * o.own, eps: np * o.own / d.base.n, div: y("div"), caps: y("caps"), wcf: y("wcf"), reps: y("reps"), nw: y("nw"), ocf, dc, ...B, as: B.fa + B.inv + B.cash + B.net, li: B.debt + B.eq, em: Q.s[j] ? 100 * Q.e[j] / Q.s[j] : null}; for (const k in r) Q[k].push(r[k]);
  }
}
const LV = ["yld", "cof", "oth", "exp", "repo", "bad", "crr", "fee"];
function bank(d, s, X) {
  const {c, val, q} = X, N = c.n, Y = {}, Q = {}, o = d.open, push = (O, r) => { for (const k in r) (O[k] = O[k] || []).push(r[k]); };
  const rates = v => ({ry: (v.yld + v.repo * c.fl / 100) * (1 - v.crr / 100), rc: v.cof + v.repo * c.fd / 100, ro: v.oth * (1 - v.fee / 100), rx: v.exp + v.bad});
  let a = o.a, eq = o.eq, df = 1, pv = 0, due0 = o.due, fund0 = o.fund;
  for (let t = 1; t <= N; t++) {
    const v = {}; for (const k of [...LV, "tax", "pay", "grow", "dem"]) v[k] = val(k, t);
    let z = a, line, V;
    if (t <= YQ) {
      const J = [0, 1, 2, 3].map(i => 4 * t - 4 + i), gq = J.map(j => [q("grow", j) ?? v.grow, q("dem", j) ?? v.dem]), A = []; for (const g of gq) { z *= Math.max(.01, 1 + (g[0] + g[1]) / 100) ** .25; A.push(z); }
      V = (a + z) / 2; line = {s: 0, ints: 0, ois: 0, exs: 0};
      J.forEach((j, i) => { const u = {}; for (const k of LV) u[k] = q(k, j) ?? v[k]; const r = rates(u), x = {s: V * r.ry / 400, ints: V * r.rc / 400, ois: V * r.ro / 400, exs: V * r.rx / 400}; for (const k in x) line[k] += x[k]; push(Q, {grow: gq[i][0], dem: gq[i][1], ...u, ...x, a: A[i], pbt: x.s - x.ints + x.ois - x.exs}); });
    } else { z = a * (1 + (v.grow + v.dem) / 100); V = (a + z) / 2; const r = rates(v); line = {s: V * r.ry / 100, ints: V * r.rc / 100, ois: V * r.ro / 100, exs: V * r.rx / 100}; }
    const pbt = line.s - line.ints + line.ois - line.exs, tx = Math.max(0, pbt) * v.tax / 100, np = pbt - tx, own = np * o.own, div = Math.max(0, own) * v.pay / 100, e1 = eq + np - div, due = z * o.due / o.a, fund = z - e1 - due, ask_ = c.w + v.repo, ch = eq * ask_ / 100;
    df /= 1 + ask_ / 100; pv += (own - ch) * df;
    push(Y, {...v, ...line, v: V, pbt, taxs: tx, np, own, eps: own / d.base.n, div, a: z, eq: e1, due, fund, as: z, li: fund + due + e1, da: z - a, kept: np - div, ddue: due - due0, dfund: fund - fund0, roe: eq + e1 > 0 ? 200 * np / (eq + e1) : null, roa: 100 * np / V, safe: 100 * e1 / z, ask: ask_, charge: ch, extra: own - ch, df, pvf: (own - ch) * df});
    if (t <= YQ) for (let i = 0; i < 4; i++) { const pb = Q.pbt[4 * t - 4 + i], n = pb - (pbt > 0 ? tx * pb / pbt : 0); push(Q, {taxs: pb - n, np: n, own: n * o.own, eps: n * o.own / d.base.n}); }
    a = z; eq = e1; due0 = due; fund0 = fund;
  }
  const k = Y.ask[N - 1], tv = k > c.tg ? eq * (c.tr - k) / (k - c.tg) * df : null, val_ = none(tv) ? null : o.eq + pv + tv;
  return done(d, {Y, Q, c, X, N, pv, tv, eqv: val_, v: none(val_) ? null : val_ / d.base.n});
}
function done(d, R) { const e = R.Y.eps[4], v = Math.max(0, R.c.pe * e) + R.Y.div.slice(0, 5).reduce((a, b) => a + b, 0) / d.base.n; R.ret = v > 0 ? 100 * ((v / d.price) ** .2 - 1) : -100; return R; }

/* ---------- every line of the sheet. key, name, style, then the formula: y(key, back) a cell of the year, T(key) a fixed term, O(key) the opening column, Q(key) the sum of its four quarters ----------
   styles: in = a number you can change, b = a total, p = a percentage, 2 = two decimals, - = shown as money that leaves */
const F5 = (k, f) => (A, t) => t <= YQ ? A.Q(k) : f(A, t), U = A => `${A.y("plan")}/100`;
const volume = A => `MAX(-100,-${A.T("el")}*(${A.y("px")}+${A.y("gst")})+${A.y("dem")}-${A.y("stop")})`, ALLC = A => `(${A.y("mat")}*${A.y("raw")}/100+(${A.T("oilsh")}*${A.y("oil")}+${A.T("fxc")}*(${A.y("fx")}+${A.y("duty")}))/100+${A.y("stf")}*${A.y("wage")}/100)`;
const IN = (kind, L) => L.map(k => [k, DEF[kind][k][1] + (DEF[kind][k][5] === "%" ? ", %" : DEF[kind][k][5] === "pts" ? ", points" : ", ₹"), "in"]);
const OPSF = {
  px: A => `${A.T("pass")}*${ALLC(A)}/100+${A.y("pr")}-${A.y("cap")}`, vol: volume,
  s: A => `${A.y("plan")}*(1+${A.y("vol")}/100)*(1+(${A.y("px")}+${A.T("fxr")}*${A.y("fx")}/100)/100)`, mats: A => `${U(A)}*${A.y("mat")}*(1+${A.y("raw")}/100)*(1+${A.y("vol")}/100)`,
  ext: A => `${U(A)}*(${A.T("oilsh")}*${A.y("oil")}+${A.T("fxc")}*(${A.y("fx")}+${A.y("duty")}))/100*(1+${A.y("vol")}/100)`, staff: A => `${U(A)}*${A.y("stf")}*(1+${A.y("wage")}/100)*(1+(1-${A.T("fix")}/100)*${A.y("vol")}/100)`,
  oth: A => `${U(A)}*(100-${A.y("m")}-${A.T("mat0")}-${A.T("stf0")})*(1+(1-${A.T("fix")}/100)*${A.y("vol")}/100)`, rule: A => `${U(A)}*${A.y("rule")}*(1+${A.y("vol")}/100)`, sub: A => `${U(A)}*${A.y("sub")}*(1+${A.y("vol")}/100)`, e: A => `${A.y("s")}-${A.y("mats")}-${A.y("ext")}-${A.y("staff")}-${A.y("oth")}-${A.y("rulec")}+${A.y("subc")}`};
const pl = k => F5(k, OPSF[k]);
const ROWS = {
  goods: [
    ["Terms", "in", IN("goods", BARS.goods.slice(0, 5).flatMap(g => g[1].map(b => b[0])))],
    ["Profit and loss", "pl", [["plan", "Sales in the plan, before shocks", "", F5("plan", A => `${A.y("plan", 1)}*(1+${A.y("g")}/100)`)], ["px", "Change in its price, %", "p", A => OPSF.px(A)], ["vol", "Change in its volume, %", "p", A => OPSF.vol(A)], ["s", "Sales", "b", pl("s")], ["sg", "Growth, %", "p", A => `100*(${A.y("s")}/${A.y("s", 1)}-1)`], ["mats", "Materials", "-", pl("mats")], ["ext", "Extra for crude, the rupee and duty", "-", pl("ext")], ["staff", "Staff", "-", pl("staff")], ["oth", "Every other cost", "-", pl("oth")], ["rulec", "Cost of new rules", "-", pl("rule")], ["subc", "Support received", "", pl("sub")], ["e", "Operating profit", "b", pl("e")], ["em", "Margin, %", "p", A => `100*${A.y("e")}/${A.y("s")}`],
      ["deps", "Wear of plant", "-", A => `${A.y("s")}*${A.y("dep")}/100`], ["ois", "Earned on cash and investments", "", A => `(${A.y("inv", 1)}+${A.y("cash", 1)})*MAX(0,${A.y("oi")}+${A.y("rate")})/100`], ["ints", "Interest", "-", A => `${A.y("debt", 1)}*MAX(0,${A.y("kd")}+${A.y("rate")})/100`], ["pbt", "Profit before tax", "b", A => `${A.y("e")}-${A.y("deps")}+${A.y("ois")}-${A.y("ints")}`], ["taxs", "Tax", "-", A => `MAX(0,${A.y("pbt")})*${A.y("tax")}/100`], ["np", "Profit after tax", "b", A => `${A.y("pbt")}-${A.y("taxs")}`], ["own", "Of that, for its own shareholders", "", A => `${A.y("np")}*${A.T("own")}`], ["eps", "Profit for each share, ₹", "2", A => `${A.y("own")}/${A.T("nsh")}`], ["div", "Dividends", "-", A => `MAX(0,${A.y("own")})*${A.y("pay")}/100`]]],
    ["Balance sheet", "bs", [["fa", "Plant and work in progress", "", A => `${A.y("fa", 1)}+${A.y("caps")}-${A.y("deps")}`], ["inv", "Investments", "", A => A.y("inv", 1)], ["cash", "Cash", "", A => `${A.y("cash", 1)}+${A.y("dc")}`], ["net", "Stock and unpaid bills, less what it owes", "", A => `${A.y("net", 1)}+${A.y("wcf")}`], ["as", "All it has", "b", A => `${A.y("fa")}+${A.y("inv")}+${A.y("cash")}+${A.y("net")}`], ["debt", "Debt", "", A => `${A.y("debt", 1)}-${A.y("reps")}+${A.y("nw")}`], ["eq", "Net worth", "", A => `${A.y("eq", 1)}+${A.y("np")}-${A.y("div")}`], ["li", "Who paid for it", "b", A => `${A.y("debt")}+${A.y("eq")}`], ["chk", "Check, must be nothing more than the opening gap", "", A => `${A.y("as")}-${A.y("li")}`]]],
    ["Cash flow", "cf", [["np_", "Profit after tax", "", A => A.y("np")], ["dep_", "Wear, which takes no cash", "", A => A.y("deps")], ["int_", "Interest, counted further down", "", A => A.y("ints")], ["oi_", "Earned on cash, counted further down", "-", A => A.y("ois")], ["wcf", "Tied up in stock and unpaid bills", "-", A => `(${A.y("s")}-${A.y("s", 1)})*${A.y("wc")}/100`], ["ocf", "Cash from the business", "b", A => `${A.y("np")}+${A.y("deps")}+${A.y("ints")}-${A.y("ois")}-${A.y("wcf")}`], ["caps", "Spent on plant", "-", A => `${A.y("s")}*${A.y("capex")}/100`], ["oi2", "Earned on cash and investments", "", A => A.y("ois")], ["int2", "Interest paid", "-", A => A.y("ints")], ["div2", "Dividends", "-", A => A.y("div")], ["reps", "Debt paid back", "-", A => `MIN(${A.y("debt", 1)},${A.O("debt")}*${A.y("rep")}/100)`], ["nw", "Newly borrowed, only when cash would run out", "", A => `MAX(0,-(${A.y("cash", 1)}+${A.y("ocf")}-${A.y("caps")}+${A.y("ois")}-${A.y("ints")}-${A.y("div")}-${A.y("reps")}))`], ["dc", "Change in cash", "b", A => `${A.y("ocf")}-${A.y("caps")}+${A.y("ois")}-${A.y("ints")}-${A.y("div")}-${A.y("reps")}+${A.y("nw")}`]]],
    ["DCF", "dcf", [["e_", "Operating profit", "", A => A.y("e")], ["dt", "Tax on it, as if it had no debt", "-", A => `MAX(0,${A.y("e")}-${A.y("deps")})*${A.y("tax")}/100`], ["cap_", "Spent on plant", "-", A => A.y("caps")], ["wc_", "Tied up in stock and unpaid bills", "-", A => A.y("wcf")], ["f", "Free cash", "b", A => `${A.y("e")}-${A.y("dt")}-${A.y("caps")}-${A.y("wcf")}`], ["ask", "Return asked for, %", "p", A => `${A.T("w")}+${A.y("rate")}`], ["df", "What ₹1 of that year is worth today, ₹", "3", (A, t) => t === 1 ? `1/(1+${A.y("ask")}/100)` : `${A.y("df", 1)}/(1+${A.y("ask")}/100)`], ["pvf", "Free cash in today's money", "b", A => `${A.y("f")}*${A.y("df")}`]]]],
  lender: [
    ["Terms", "in", IN("lender", BARS.lender.slice(0, 3).flatMap(g => g[1].map(b => b[0])))],
    ["Profit and loss", "pl", [["v", "Average assets of the year", "", A => `(${A.y("a", 1)}+${A.y("a")})/2`], ["s", "Interest earned", "b", F5("s", A => `${A.y("v")}*(${A.y("yld")}+${A.y("repo")}*${A.T("fl")}/100)*(1-${A.y("crr")}/100)/100`)], ["ints", "Interest paid", "-", F5("ints", A => `${A.y("v")}*(${A.y("cof")}+${A.y("repo")}*${A.T("fd")}/100)/100`)], ["ois", "Fees and other income", "", F5("ois", A => `${A.y("v")}*${A.y("oth")}*(1-${A.y("fee")}/100)/100`)], ["exs", "Costs, bad loans and wear", "-", F5("exs", A => `${A.y("v")}*(${A.y("exp")}+${A.y("bad")})/100`)], ["pbt", "Profit before tax", "b", A => `${A.y("s")}-${A.y("ints")}+${A.y("ois")}-${A.y("exs")}`], ["taxs", "Tax", "-", A => `MAX(0,${A.y("pbt")})*${A.y("tax")}/100`], ["np", "Profit after tax", "b", A => `${A.y("pbt")}-${A.y("taxs")}`], ["own", "Of that, for its own shareholders", "", A => `${A.y("np")}*${A.T("own")}`], ["eps", "Profit for each share, ₹", "2", A => `${A.y("own")}/${A.T("nsh")}`], ["div", "Dividends", "-", A => `MAX(0,${A.y("own")})*${A.y("pay")}/100`], ["roe", "Earned on ₹100 of net worth, ₹", "p", A => `200*${A.y("np")}/(${A.y("eq", 1)}+${A.y("eq")})`], ["roa", "Earned on ₹100 of assets, ₹", "2", A => `100*${A.y("np")}/${A.y("v")}`]]],
    ["Balance sheet", "bs", [["a", "Loans, bonds and everything else it has", "b", (A, t) => t <= YQ ? A.end("a") : `${A.y("a", 1)}*(1+(${A.y("grow")}+${A.y("dem")})/100)`], ["fund", "Deposits and borrowings", "", A => `${A.y("a")}-${A.y("eq")}-${A.y("due")}`], ["due", "Other dues", "", A => `${A.y("a")}*${A.O("due")}/${A.O("a")}`], ["eq", "Net worth", "", A => `${A.y("eq", 1)}+${A.y("np")}-${A.y("div")}`], ["li", "Who paid for it", "b", A => `${A.y("fund")}+${A.y("due")}+${A.y("eq")}`], ["safe", "Own money behind ₹100 of assets, ₹", "p", A => `100*${A.y("eq")}/${A.y("a")}`]]],
    ["Who pays for growth", "cf", [["da", "More assets than a year before", "b", A => `${A.y("a")}-${A.y("a", 1)}`], ["kept", "Paid for by profit it kept", "", A => `${A.y("np")}-${A.y("div")}`], ["ddue", "By other dues", "", A => `${A.y("due")}-${A.y("due", 1)}`], ["dfund", "By new deposits and borrowings", "", A => `${A.y("fund")}-${A.y("fund", 1)}`]]],
    ["Value", "dcf", [["own_", "Profit for its own shareholders", "", A => A.y("own")], ["ask", "Return asked for, %", "p", A => `${A.T("w")}+${A.y("repo")}`], ["charge", "What owners ask for on its net worth", "-", A => `${A.y("eq", 1)}*${A.y("ask")}/100`], ["extra", "Earned above that", "b", A => `${A.y("own")}-${A.y("charge")}`], ["df", "What ₹1 of that year is worth today, ₹", "3", (A, t) => t === 1 ? `1/(1+${A.y("ask")}/100)` : `${A.y("df", 1)}/(1+${A.y("ask")}/100)`], ["pvf", "In today's money", "b", A => `${A.y("extra")}*${A.y("df")}`]]]]};
/* the quarter sheet: the terms that can differ by quarter, then the same lines */
const BQ = ["rate", "tax", "capex", "dep", "wc", "pay", "kd", "oi", "rep"], QIN = {goods: LIST("goods").filter(b => b[7] !== "one" && !BQ.includes(b[0])).map(b => b[0]), lender: [...LV, "grow", "dem"]};
const SAME = {np_: "np", dep_: "deps", int_: "ints", oi_: "ois", oi2: "ois", int2: "ints", div2: "div", e_: "e", cap_: "caps", wc_: "wcf", own_: "own"};

/* ---------- the sheet ---------- */
const ABC = n => { let s = ""; for (n++; n > 0; n = Math.floor((n - 1) / 26)) s = String.fromCharCode(65 + (n - 1) % 26) + s; return s; };
function lay(kind) {                                                            // row numbers of the two sheets, the same on the page and in the Excel file
  const y = {}, q = {}; let r = 5, j = 5;
  for (const [, , L] of ROWS[kind]) { r++; for (const l of L) y[l[0]] = r++; r++; }
  for (const k of QIN[kind]) q["in." + k] = j++; j++;
  for (const k of kind === "goods" ? ["plan", "px", "vol", "s", "mats", "ext", "staff", "oth", "rulec", "subc", "e"] : ["a", "v", "s", "ints", "ois", "exs", "pbt"]) q[k] = j++;
  return {y, q, foot: r + 1};
}
const LAY = {goods: lay("goods"), lender: lay("lender")}, TROW = {};
for (const kind of ["goods", "lender"]) { TROW[kind] = {}; LIST(kind).filter(b => b[7] === "one").forEach((b, i) => TROW[kind][b[0]] = i + 5); const n = Object.keys(TROW[kind]).length + 5; ["nsh", "own", "price", "cash", "debt", "minor", "base"].forEach((k, i) => TROW[kind][k] = n + i); [0, 1, 2, 3].forEach(i => { TROW[kind]["sh" + i] = n + 7 + i; TROW[kind]["sea" + i] = n + 11 + i; }); }
const T = (kind, k) => `Fixed!$B$${TROW[kind][k]}`;
function yearCell(d, k, t) {                                                    // the formula of line k in year t. Column: A name, then the filed years, then the plan
  const kind = d.kind, L = LAY[kind], h = d.hcols.length, C = x => ABC(h + x), y = (q, b = 0) => `${C(t - b)}${L.y[q]}`, fq = q => `Quarters!${ABC(d.Q.cols.length + 4 * t - 3)}${L.q[q]}`, lq = q => `Quarters!${ABC(d.Q.cols.length + 4 * t)}${L.q[q]}`;
  const row = ROWS[kind].flatMap(s => s[2]).find(l => l[0] === k); if (!row || !row[3]) return null;
  return "=" + row[3]({y, T: q => T(kind, q), O: q => `$${C(0)}$${L.y[q]}`, Q: q => { const a = {rule: "rulec", sub: "subc"}[q] || q; return `SUM(${fq(a)}:${lq(a).split("!")[1]})`; }, end: q => lq(q)}, t);
}
function quarterCell(d, k, j, s) {                                              // the same for one quarter
  const kind = d.kind, L = LAY[kind], h = d.Q.cols.length, C = x => ABC(h + x), t = Math.floor(j / 4) + 1, yc = `Years!${ABC(d.hcols.length + t)}`;
  if (k.startsWith("in.")) { const a = k.slice(3); return s.q[a]?.[j] != null ? null : "=" + yc + "$" + L.y[a] + (a === "m" ? "+" + T(kind, "sea" + j % 4) : ""); }
  const here = q => `${C(j + 1)}${L.q[q]}`, A = {y: (q, b = 0) => q in L.q && !QIN[kind].includes(q) ? here(q) : `${C(j + 1)}${L.q["in." + q]}`, T: q => T(kind, q)};
  if (kind === "goods") { if (k === "plan") return "=" + (j < 4 ? `${T(kind, "base")}*${T(kind, "sh" + j)}` : `${C(j - 3)}${L.q.plan}`) + `*(1+${C(j + 1)}${L.q["in.g"]}/100)`; const f = OPSF[{rulec: "rule", subc: "sub"}[k] || k]; return "=" + f(A); }
  const V = here("v"), i = q => A.y(q); return "=" + {a: `${j ? `${C(j)}${L.q.a}` : `Years!$${ABC(d.hcols.length)}$${L.y.a}`}*MAX(0.01,1+(${C(j + 1)}${L.q["in.grow"]}+${C(j + 1)}${L.q["in.dem"]})/100)^0.25`, v: `${yc}$${L.y.v}`, s: `${V}*(${i("yld")}+${i("repo")}*${A.T("fl")}/100)*(1-${i("crr")}/100)/400`, ints: `${V}*(${i("cof")}+${i("repo")}*${A.T("fd")}/100)/400`, ois: `${V}*${i("oth")}*(1-${i("fee")}/100)/400`, exs: `${V}*(${i("exp")}+${i("bad")})/400`, pbt: `${here("s")}-${here("ints")}+${here("ois")}-${here("exs")}`}[k];
}
/* rule and sub are at once terms and lines of money. The money is kept under rulec and subc, the terms under their own name */
function money(d, R) {
  if (d.kind !== "goods" || R.Y.rulec) return R; const {Y, Q, X, N} = R; Y.rulec = Y.rule; Y.subc = Y.sub; Q.rulec = Q.rule; Q.subc = Q.sub;
  for (const k of ["rule", "sub"]) { Y[k] = Array.from({length: N}, (_, i) => X.val(k, i + 1)); Q[k] = Q.plan.map((_, j) => X.q(k, j) ?? X.val(k, Math.floor(j / 4) + 1)); }
  Y.chk = Y.as.map((v, i) => v - Y.li[i]); Y.px = []; Y.vol = []; for (let i = 0; i < N; i++) { const v = {}; for (const k of VG) v[k] = X.val(k, i + 1); const r = shop(100, v, R.c); Y.px.push(r.px); Y.vol.push(r.vol); } return R;
}

const worth = v => none(v) ? "–" : v <= 0 ? "nothing" : rs(v), off = (d, v) => none(v) ? null : 100 * (Math.max(0, v) / d.price - 1);
const go = (d, s) => money(d, run(d, s));

/* ---------- where a term comes from, and what the record suggests ---------- */
const pages = e => e ? ` (${link(e.url + (e.page ? "#page=" + e.page : ""), `its report${e.page ? `, page ${e.page}` : ""}`)})` : "";
function hint(d, k, s) {                                                         // {v: the number to use, t: why}. No v: we have nothing to suggest, and say so
  const L = d.like, W = d.world || {}, G = d.kind === "goods", t1 = L?.test?.find(t => t.h === 1), t3 = L?.test?.find(t => t.h === 3) || t1, c = d.cost, E = d.ex || {};
  const force = w => w && {v: 0, t: `No change. ${esc(w.name.split(",")[0])} a year later stood between ${sg(w.q[1], 0)}% and ${sg(w.q[3], 0)}% of where it was in the middle half of ${w.n} months on file since ${w.from.slice(0, 4)}. Guessing no change missed by ${num(w.stay, 0)}% on average, following its last year by ${num(w.goes, 0)}%.`};
  if ((k === "g" || k === "grow") && L?.g5) return {v: L.g5[1], t: `The middle pace over the next five years of the company years most like this one. The middle half ran from ${num(L.g5[0])}% to ${num(L.g5[2])}%.${t3 ? ` Tested on ${t3.n} past cases, this guess missed by ${num(t3.mine)} points a year the company's own pace by ${num(t3.own)} and one number for every company by ${num(t3.flat)}, so no guess is close.` : ""}`};
  if (k === "m") return {v: d.base.m, t: `What it kept over the last four quarters.${t1 ? " We tested guessing a change from similar companies, and it was no closer than guessing none." : ""}${L?.m5 ? ` Five years on, the middle half had moved between ${sg(L.m5[0], 1)} and ${sg(L.m5[2], 1)} points.` : ""}`};
  if (k === "oil") return force(W.oil); if (k === "fx") return force(W.fx);
  if (k === "raw") return W.cop && W.alu ? {v: 0, t: `No change. A year later copper stood between ${sg(W.cop.q[1], 0)}% and ${sg(W.cop.q[3], 0)}% of where it was, aluminium between ${sg(W.alu.q[1], 0)}% and ${sg(W.alu.q[3], 0)}%, in the middle half of the months on file.`} : null;
  if (k === "mat0" || k === "stf0") return c ? {v: k === "mat0" ? c.mat : c.staff, t: `${esc(c.from)} to ${esc(c.to)}, ${link(c.url, "its filed results")}.`} : k === "mat0" && E.raw ? {v: Math.min(95, E.raw.v), t: `Its annual report${pages(E.raw)}.`} : {t: "Its filed results do not split this, so it starts at nothing. Put in your own number."};
  if (k === "oilsh") return E.fuel ? {v: E.fuel.v, t: `Fuel in its annual report${pages(E.fuel)}. Materials made from crude are not in it.`} : {t: "It files no fuel cost we could read, so crude moves nothing until you put a number here."};
  if (k === "fxr" || k === "fxc") return E[k] ? {v: Math.min(100, E[k].v), t: `The parent company's own report${pages(E[k])}.`} : {t: "Not on file, so the rupee moves nothing here until you put a number in."};
  if (["pass", "el", "fix", "fl", "fd"].includes(k)) return {t: "Our starting number. No company files it, so change it if you know better. It does nothing until a shock is set."};
  const R = (d.rules || []).filter(r => r.k === k); if (R.length) return {t: R.map(r => `${esc(r.on)}: ${esc(r.what)} ${esc(r.size)}. ${link(r.url, esc(r.by))}`).join(" ")};
  if (k === "tc") return {t: esc(d.why?.tc || "")}; if (k === "w") return {v: +(G ? d.terms.w : d.dcf.ke).toFixed(1), t: `Built from the ${num(d.rate.bond, 2)}% a government bond pays and the swings of the share.`}; if (k === "tr") return {v: d.dcf.tr, t: "Kept within two points of what owners ask, because rivals catch up."}; if (k === "tg") return {v: 5, t: "Below the long run growth of the Indian economy before inflation is taken out."};
  const why = d.why?.[k] || d.xwhy?.[k]; return why ? {t: `${esc(why)}.`} : {t: ""};
}
const unit = (kind, k, v) => { const b = DEF[kind][k], p = b[4] < .1 ? 2 : b[4] < 1 ? 1 : 0; return b[5] === "₹" ? `₹${num(v, p)}` : b[5] === "pts" ? `${sg(v, 2)} pts` : ZERO.has(k) ? `${sg(v, p)}%` : `${num(v, p)}%`; };
const ends = d => { const [m, y] = d.to.split(" "); return Array.from({length: 10}, (_, t) => `${m} ${+y + t + 1}`); };
const QM = ["Mar", "Jun", "Sep", "Dec"], qends = d => { const [m, y] = (d.Q.cols.at(-1) || d.to).split(" "), at = QM.indexOf(m) + 4 * +y; return Array.from({length: NQ}, (_, j) => `${QM[(at + j + 1) % 4]} ${Math.floor((at + j + 1) / 4)}`); };

/* ---------- the bars ---------- */
const openB = {};                                                               // which bar is open by year or by quarter
const value = (d, s, k) => ONE(d.kind, k) ? terms(d, s).c[k] : terms(d, s).val(k, 1);
const rng = (b, v) => [Math.min(b[2], Math.floor(v)), Math.max(b[3], Math.ceil(v))];
function bar(d, s, b) {
  const k = b[0], v = value(d, s, k), [lo, hi] = rng(b, v), h = hint(d, k, s), one = ONE(d.kind, k), q = QIN[d.kind].includes(k);
  return `<div class="mr" data-bar="${k}"><label for="mb-${k}">${b[1]}</label><span class="mn"><input type="number" step="${b[4]}" value="${+v.toFixed(2)}" data-ch="num" data-k="${k}" aria-label="${b[1]}, number"><em>${b[5]}</em></span><input id="mb-${k}" type="range" min="${lo}" max="${hi}" step="${b[4]}" value="${v}" data-in="bar" data-k="${k}">
    <p class="mst" data-st="${k}"></p>${h?.t || b[6] ? `<details class="mwhy"><summary>${h && !none(h.v) ? `History suggests ${unit(d.kind, k, h.v)}` : "Where it comes from"}</summary><p>${b[6] ? `${b[6]} ` : ""}${h?.t || ""}</p>${h && !none(h.v) ? `<button type="button" class="chip" data-act="use" data-k="${k}" data-v="${h.v}">Use ${unit(d.kind, k, h.v)}</button>` : ""}</details>` : ""}
    ${one ? "" : `<div class="msc"><button type="button" data-act="open" data-k="${k}" data-v="y" aria-expanded="${openB[k] === "y"}">Each year</button>${q ? `<button type="button" data-act="open" data-k="${k}" data-v="q" aria-expanded="${openB[k] === "q"}">Each quarter</button>` : ""}<button type="button" data-act="clear" data-k="${k}" hidden>Undo</button></div><div class="mms" data-ms="${k}">${minis(d, s, k)}</div>`}</div>`;
}
function minis(d, s, k) {
  const how = openB[k]; if (!how) return ""; const b = DEF[d.kind][k], X = terms(d, s), N = X.c.n, E = how === "y" ? ends(d).slice(0, N) : qends(d);
  return E.map((e, i) => { const at = how === "y" ? i + 1 : i, v = how === "y" ? X.val(k, at) : X.q(k, i) ?? X.val(k, Math.floor(i / 4) + 1) + (k === "m" ? d.sea[i % 4] : 0), [lo, hi] = rng(b, v); return `<label><span>${how === "y" ? `To ${e}` : e}</span><input type="range" min="${lo}" max="${hi}" step="${b[4]}" value="${v}" data-in="part" data-k="${k}" data-h="${how}" data-t="${at}"><b>${unit(d.kind, k, v)}</b></label>`; }).join("");
}
function sync(B) {                                                              // numbers beside the bars, without touching the one in your hand
  const d = B.d.one, s = state(d), X = terms(d, s), hot = document.activeElement;
  for (const b of LIST(d.kind)) {
    const k = b[0], v = ONE(d.kind, k) ? X.c[k] : X.val(k, 1), e = $(`[data-bar="${k}"]`, B.el); if (!e) continue; const r = $(`#mb-${k}`, e), n = $("input[type=number]", e); if (r !== hot) { const [lo, hi] = rng(b, v); r.min = lo; r.max = hi; r.value = v; } if (n !== hot) n.value = +v.toFixed(2);
    const ys = Object.keys(s.y[k] || {}).length, qs = Object.keys(s.q[k] || {}).length, set = k in s.all, vs = ONE(d.kind, k) ? [] : Array.from({length: X.c.n}, (_, i) => X.val(k, i + 1)), same = vs.every(x => Math.abs(x - vs[0]) < .005);
    $(`[data-st="${k}"]`, e).textContent = [same || !vs.length ? "" : `${unit(d.kind, k, vs[0])} in year one, ${unit(d.kind, k, vs[Math.min(4, vs.length - 1)])} in year five`, [set ? "You set it" : "", ys ? `${ys} ${ys === 1 ? "year" : "years"} set apart` : "", qs ? `${qs} ${qs === 1 ? "quarter" : "quarters"} set apart` : ""].filter(Boolean).join(", ")].filter(Boolean).join(". ");
    e.classList.toggle("on", set || ys > 0 || qs > 0); const u = $("[data-act=clear]", e); if (u) u.hidden = !(set || ys || qs);
    for (const a of $$("[data-in=part]", e)) { const t = +a.dataset.t, x = a.dataset.h === "y" ? X.val(k, t) : X.q(k, t) ?? X.val(k, Math.floor(t / 4) + 1) + (k === "m" ? d.sea[t % 4] : 0); if (a !== hot) a.value = x; a.nextElementSibling.textContent = unit(d.kind, k, x); }
  }
  const m = $("#mb-mix", B.el); if (m && m !== hot) m.value = s.mix; const w = $("[data-mix]", B.el); if (w) w.textContent = s.mix ? `${Math.abs(s.mix)}% of the way to its own ${s.mix > 0 ? "good" : "hard"} years` : "The plan as it is";
  $$("[data-act=plan]", B.el).forEach(b => b.setAttribute("aria-pressed", b.dataset.v === s.plan)); const y = $("[data-say]", B.el); if (y) y.textContent = plans(d).find(p => p.id === s.plan).say; const z = $("[data-act=reset]", B.el); if (z) z.hidden = !moved(s);
  $$("[data-act=n]", B.el).forEach(b => b.setAttribute("aria-pressed", +b.dataset.v === s.n));
}

/* ---------- the answer on top ---------- */
function top(d) {
  const s = state(d), R = go(d, s), P = go(d, {...K0(), plan: s.plan}), e0 = d.h.np.at(-1) * d.open.own / d.base.n, e5 = R.Y.eps[4], p = e0 > 0 && e5 > 0 ? 100 * ((e5 / e0) ** .2 - 1) : null, gap = off(d, R.v), G = d.kind === "goods", sum = k => R.Y[k].slice(0, 5).reduce((a, b) => a + b, 0);
  const cell = (n, v, x = "") => `<div><dt>${n}</dt><dd>${v}</dd>${x ? `<p>${x}</p>` : ""}</div>`;
  return `<dl class="mtop">${cell("Worth of one share", none(R.v) ? "No answer" : R.v <= 0 ? "Nothing" : rs(R.v), none(R.v) ? "Growth for ever must stay below the return asked for" : `<span class="${tone(gap)}">${sg(gap, 0)}%</span> against ${rs(d.price)} today`)}${cell("Before your changes", none(P.v) ? "–" : rs(P.v), moved(s) && !none(R.v) && !none(P.v) ? `<span class="${tone(R.v - P.v)}">${R.v < P.v ? "−" : "+"}${rs(Math.abs(R.v - P.v))}</span> from your bars` : esc(R.X.name))}${cell("Profit for each share, year five", rs(e5), none(p) ? `${rs(e0)} now` : `${rs(e0)} now, <span class="${tone(p)}">${sg(p)}% a year</span>`)}${cell("Return a year for a buyer today", `<span class="${tone(R.ret)}">${sg(R.ret)}%</span>`, `Over five years, at ${rs(R.c.pe)} for ₹1 of profit`)}${G ? cell("Free cash, five years", cr(sum("f")), sum("nw") > 1 ? `It must borrow ${cr(sum("nw"))}` : `Debt ends at ${cr(R.Y.debt[4])}`) : cell("Own money behind ₹100 of assets", rs(R.Y.safe[4]), `${rs(100 * d.open.eq / d.open.a)} now`)}</dl>`;
}

/* what past cases make likely, in words, with the range and how far such a guess has missed */
function likely(d) {
  const L = d.like, P = ["h0", "h1", "h2"].map(id => plans(d).find(p => p.id === id)); if (!P[1] || !L?.g5) return ""; const G = d.kind === "goods", V = P.map(p => go(d, {...K0(), plan: p.id}).v), t = L.test?.find(x => x.h === 3) || L.test?.find(x => x.h === 1);
  return `<div class="mrec"><p><b>What we think is likely, from past cases.</b> ${G ? "Sales" : "Its assets"} grow about ${num(L.g5[1])}% a year, ${G ? `the margin stays near ${num(d.base.m)}%, and crude, metals and the rupee stay where they are` : "and it earns and pays what it does today"}. That makes a share worth <b>${worth(V[1])}</b>, against ${rs(d.price)} today. In the weaker quarter of past cases it is ${worth(V[0])}, in the better quarter ${worth(V[2])}.</p><button type="button" class="act" data-act="plan" data-v="h1">Load this plan</button><p class="mut">From the ${L.n} company years most like it.${t ? ` Tested ${t.h === 1 ? "one year" : "three years"} ahead, this kind of guess missed growth by ${num(t.mine)} points a year, so read the range and not only the middle.` : ""} <button type="button" class="link" data-act="hist">See the record</button></p></div>`;
}

/* ---------- the sheet ---------- */
const TABS = d => [["in", "Terms"], ["pl", "Profit and loss"], ["bs", "Balance sheet"], ["cf", d.kind === "goods" ? "Cash flow" : "Who pays for growth"], ["dcf", d.kind === "goods" ? "DCF" : "Value"], ["all", "Every combination"], ["move", "What matters most"], ["past", "History"]];
const fmt = (v, sty, k) => none(v) || !isFinite(v) ? "" : sty === "p" ? num(v, 1) : sty === "2" ? num(v, 2) : sty === "3" ? num(v, 4) : sty === "-" ? n0(-v) : n0(v);
function filed(d, k, i) {                                                        // what a filed year shows on line k; the last column is what the plan opens from
  const H = d.H, G = d.kind === "goods", z = d.hcols.length - 1, o = d.open, at = a => H[a]?.[i], p = a => i ? H[a]?.[i - 1] : null;
  if (i === z) { if (k === "net" || k === "cash" || k === "inv" || k === "fa" || k === "debt" || k === "eq" || k === "a" || k === "due" || k === "fund") return o[k]; if (k === "as") return G ? o.fa + o.inv + o.cash + o.net : o.a; if (k === "li") return G ? o.debt + o.eq : o.fund + o.due + o.eq; if (k === "chk") return o.fa + o.inv + o.cash + o.net - o.debt - o.eq; if (k === "s" && G) return d.base.s; }
  if (k === "sg" || k === "g") return i < z && p("s") > 0 ? 100 * (at("s") / p("s") - 1) : null; if (k === "em" || k === "m") return at("s") ? 100 * at("e") / at("s") : null; if (k === "grow") return i < z && p("a") > 0 ? 100 * (at("a") / p("a") - 1) : null; if (k === "taxs") return none(at("pbt")) || none(at("np")) ? null : at("pbt") - at("np");
  if (k === "dep" && G) return at("s") ? 100 * at("dep") / at("s") : null; if (k === "safe") return at("a") ? 100 * at("eq") / at("a") : null; if (k === "as") return G ? [at("fa"), at("inv"), at("net")].reduce((a, b) => none(a) || none(b) ? null : a + b) : at("a"); if (k === "li") return G ? none(at("debt")) ? null : at("debt") + at("eq") : none(at("fund")) ? null : at("fund") + at("due") + at("eq");
  const m = {s: "s", e: "e", deps: "dep", ois: "oi", ints: "int", pbt: "pbt", np: "np", eps: "eps", fa: "fa", inv: "inv", net: "net", debt: "debt", eq: "eq", exs: "ex", a: "a", fund: "fund", due: "due", pay: "pay", ocf: "ocf"}[k]; return m ? H[m]?.[i] : null;
}
const qfiled = (d, k, i) => { const Q = d.Q, a = k.replace("in.", ""); if (a === "g") return i >= 4 && Q.s[i - 4] > 0 ? 100 * (Q.s[i] / Q.s[i - 4] - 1) : null; if (a === "m" && d.kind === "goods" || a === "em") return Q.s[i] ? 100 * Q.e[i] / Q.s[i] : null; if (a === "taxs") return none(Q.pbt[i]) || none(Q.np[i]) ? null : Q.pbt[i] - Q.np[i]; const m = {s: "s", e: "e", deps: "dep", ois: "oi", ints: "int", exs: "ex", pbt: "pbt", np: "np", eps: "eps"}[a]; return m ? Q[m]?.[i] : null; };
let pick = null;                                                                 // the chosen cell: {k, t, q}
function sheet(B) {
  const d = B.d.one, s = state(d), tab = S("mdl.tab", "pl"), byq = S("mdl.time", "y") === "q", R = go(d, s), sec = ROWS[d.kind].find(x => x[1] === tab), L = LAY[d.kind], G = d.kind === "goods"; if (!sec) return "";
  const hist = byq ? d.Q.cols : d.hcols, N = byq ? Math.min(NQ, 4 * R.N) : R.N, E = byq ? qends(d) : ends(d), O = byq ? R.Q : R.Y, rows = byq ? sec[2].filter(r => tab === "in" ? QIN[d.kind].includes(r[0]) : O[SAME[r[0]] || r[0]] && !(G && (r[0] === "px" || r[0] === "vol") && false)) : sec[2];
  if (byq && tab === "dcf") return `<p class="mut">The value is counted year by year. Choose Years to see it.</p>`; if (!rows.length || byq && !G && tab !== "in" && tab !== "pl") return `<p class="mut">A lender's balance sheet is counted at the end of each year. Choose Years to see it.</p>`;
  const no = k => byq ? L.q[tab === "in" ? "in." + k : SAME[k] || k] ?? "" : L.y[k], X = R.X;
  const inp = (k, i) => { const v = byq ? O[k][i] : R.Y[k] ? X.val(k, i + 1) : X.val(k, i + 1), own = byq ? s.q[k]?.[i] != null : s.y[k]?.[i + 1] != null; return `<td class="mi${own ? " mown" : ""}"><input type="text" inputmode="decimal" value="${+(+v).toFixed(2)}" data-ch="cell" data-k="${k}" data-t="${byq ? i : i + 1}" aria-label="${esc(DEF[d.kind][k][1])}, ${E[i]}"></td>`; };
  const body = rows.map(([k, n, sty]) => `<tr class="${sty === "b" ? "mb" : ""}"><th class="rn">${no(k)}</th><th scope="row">${esc(n)}</th>${hist.map((_, i) => `<td class="mh" data-c="${k}" data-h="${i}">${fmt(byq ? qfiled(d, k, i) : filed(d, SAME[k] || k, i), sty === "in" ? "p" : sty)}</td>`).join("")}${Array.from({length: N}, (_, i) => { if (sty === "in") return inp(k, i); const v = O[SAME[k] || k]?.[i]; return `<td data-c="${k}" data-t="${i}" class="${v < 0 && sty !== "-" ? "neg" : ""}">${fmt(v, sty)}</td>`; }).join("")}</tr>`).join("");
  return `<div class="mfx"><b data-fx="at">${byq ? "Quarters" : "Years"}</b><output data-fx="f">Press any cell to see its formula.${tab === "in" ? " Blue cells are yours to change: type a number, or paste a row from Excel." : ""}</output></div><div class="mgw" tabindex="0" role="region" aria-label="${sec[0]}"><table class="mg"><thead><tr><td class="rn"></td><td></td>${[...hist, ...E.slice(0, N)].map((_, i) => `<td>${ABC(i + 1)}</td>`).join("")}</tr><tr><th class="rn">4</th><th>${sty4(tab)}</th>${hist.map(c => `<th class="mh">${esc(c)}</th>`).join("")}${E.slice(0, N).map(e => `<th class="mfw">${byq ? e : `To ${e}`}</th>`).join("")}</tr></thead><tbody>${body}</tbody></table></div>${tab === "dcf" ? foot(d, R) : ""}${note(tab, d, byq)}`;
}
const sty4 = t => t === "in" ? "Terms" : "₹ crore";
const note = (tab, d, byq) => `<p class="mut">${tab === "in" ? "A blue cell moves only its own period. A darker one is set apart from the bar." : tab === "pl" ? `Plain columns are filed, shaded ones are sums on your terms.${d.kind === "goods" && !d.cost ? " Its filed results do not split costs in a way that agrees with its margin, so all costs sit in one line until you set materials and staff." : ""}${byq ? " Wear, interest and other income are spread evenly over the four quarters of a year." : ""}` : tab === "bs" ? d.kind === "goods" ? "In filed years cash is counted inside the line below it, because the yearly table does not show it apart." : "Every year balances by itself: deposits and borrowings fill what its own money and other dues do not." : tab === "cf" ? "A minus is money that leaves." : ""}</p>`;
function foot(d, R) {
  const c = R.c, b = d.base, G = d.kind === "goods", L = LAY[d.kind], r = footRows(d, R);
  return `<table class="mg mf"><tbody>${r.map(([n, v, sty], i) => `<tr class="${sty === "b" ? "mb" : ""}"><th class="rn">${L.foot + i}</th><th scope="row">${n}</th><td data-foot="${i}">${sty === "2" || sty === "b2" ? num(v, 2) : sty === "p" ? `${num(v, 1)}%` : none(v) ? "–" : n0(v)}</td></tr>`).join("")}</tbody></table>${!none(R.tv) && R.eqv > 0 ? `<p class="mut">${num(100 * R.tv / (G ? R.pv + R.tv : R.eqv), 0)}% of ${G ? "the business value" : "the answer"} comes from the years after ${ends(d)[R.N - 1]}, which rest on ${num(c.tg)}% growth for ever and a ${num(R.Y.ask[R.N - 1])}% return asked for.</p>` : ""}`;
}
function footRows(d, R) {                                                       // the last sum, with its formulas: [name, value, style, formula]
  const k = d.kind, L = LAY[k], h = d.hcols.length, z = ABC(h + R.N), a = ABC(h + 1), f = L.foot, y = q => `${z}${L.y[q]}`, t = q => T(k, q), B = i => `B${f + i}`;
  if (k === "goods") { const s1 = `${y("s")}*(1+${t("tg")}/100)`, e = `${s1}*${y("e")}/${y("s")}`; return [["Free cash of the years above, in today's money", R.pv, "", `SUM(${a}${L.y.pvf}:${y("pvf")})`], ["Free cash in the year after", R.fl, "", `${e}-MAX(0,${e}-${s1}*${y("dep")}/100)*${y("tax")}/100-${s1}*${t("tc")}/100-${y("s")}*${t("tg")}/100*${y("wc")}/100`], ["Every year after that, in today's money", R.tv, "", `${B(1)}/((${y("ask")}-${t("tg")})/100)*${y("df")}`], ["Plus cash and investments", d.base.cash, "", t("cash")], ["Less debt", -d.base.debt, "", `-${t("debt")}`], ["Less what belongs to others in its subsidiaries", -d.base.minor, "", `-${t("minor")}`], ["Worth of the whole company to its shareholders", R.eqv, "b", `${B(0)}+${B(2)}+${B(3)}+${B(4)}+${B(5)}`], ["Shares, crore", d.base.n, "2", t("nsh")], ["Worth of one share, ₹", R.v, "b2", `${B(6)}/${B(7)}`], ["Price today, ₹", d.price, "2", t("price")], ["Above or below the price", none(R.v) ? null : 100 * (R.v / d.price - 1), "p", `100*(${B(8)}/${B(9)}-1)`]]; }
  return [["Net worth today", d.open.eq, "", `$${ABC(h)}$${L.y.eq}`], ["Earned above what owners ask, in today's money", R.pv, "", `SUM(${a}${L.y.pvf}:${y("pvf")})`], ["Every year after that, in today's money", R.tv, "", `${y("eq")}*(${t("tr")}-${y("ask")})/(${y("ask")}-${t("tg")})*${y("df")}`], ["Worth of the whole company to its shareholders", R.eqv, "b", `${B(0)}+${B(1)}+${B(2)}`], ["Shares, crore", d.base.n, "2", t("nsh")], ["Worth of one share, ₹", R.v, "b2", `${B(3)}/${B(4)}`], ["Price today, ₹", d.price, "2", t("price")], ["Above or below the price", none(R.v) ? null : 100 * (R.v / d.price - 1), "p", `100*(${B(5)}/${B(6)}-1)`]];
}

/* ---------- low, as it is and high of one bar ---------- */
function three(d, s, k) {
  const v = +value(d, s, k).toFixed(2), L = d.like, W = d.world || {}, b = DEF[d.kind][k], f = (a, z, why) => [+a.toFixed(2), v, +z.toFixed(2), why];
  if ((k === "g" || k === "grow") && L?.g5) return f(Math.min(L.g5[0], v), Math.max(L.g5[2], v), "the middle half of similar company years"); if (k === "m" && L?.m5) { const m = terms(d, s).val("m", 5); return [+(m + Math.min(0, L.m5[0])).toFixed(1), +m.toFixed(1), +(m + Math.max(0, L.m5[2])).toFixed(1), "the middle half of similar company years"]; }
  const w = k === "oil" ? W.oil : k === "fx" ? W.fx : k === "raw" ? W.cop : null; if (w) return f(v + w.q[1], v + w.q[3], k === "raw" ? "the middle half of copper's moves in a year" : "the middle half of its moves in a year");
  const step = {tax: 5, w: 1, tg: 1, tc: 2, pe: Math.max(2, .2 * v), dem: 10, pr: 2, wage: 5, gst: 10, duty: 10, cap: 5, rule: 1, sub: 1, stop: 10, rate: 1, repo: 1, bad: .5, crr: 1, fee: 10, tr: 2, yld: .5, cof: .5, oth: .25, exp: .5, pay: 20, capex: Math.max(1, .25 * v), dep: Math.max(.5, .25 * v), wc: 5, kd: 1, oi: 1, rep: 10, mat: 3, stf: 1, pass: 50, el: .5, fix: 25, fl: 20, fd: 20, mat0: 5, stf0: 2, oilsh: 5, fxr: 10, fxc: 10}[k] ?? (b[3] - b[2]) / 10;
  return f(["cap", "rule", "stop", "fee", "sub"].includes(k) ? Math.max(0, v - step) : v - step, v + step, "a round step we chose");
}
const withAll = (s, o) => { const y = {...s.y}, q = {...s.q}; for (const k in o) { delete y[k]; delete q[k]; } return {...s, all: {...s.all, ...o}, y, q}; };

/* ---------- every combination ---------- */
const MOST = 7, first = d => d.kind === "goods" ? ["g", "m", d.cost || d.ex.raw ? "raw" : "capex", d.ex.fuel ? "oil" : d.ex.fxr || d.ex.fxc ? "fx" : "tax", "w"] : ["grow", "yld", "cof", "exp", "w"];
const combo = d => S("mdl.combo", {})[d.isin] || {k: first(d), lv: {}}, putC = (d, c) => put("mdl.combo", {...S("mdl.combo", {}), [d.isin]: c});
let made = {key: "", rows: []}, sortC = ["v", -1], showC = 100;
function combos(d) {
  const s = state(d), c = combo(d), lv = Object.fromEntries(c.k.map(k => [k, c.lv[k] || three(d, s, k).slice(0, 3)])), key = JSON.stringify([d.isin, s, lv]); if (made.key === key) return {...made, lv, c};
  let L = [{}]; for (const k of c.k) L = L.flatMap(o => [...new Set(lv[k])].map(v => ({...o, [k]: v})));
  const rows = L.map(o => { const R = run(d, withAll(s, o)); return {o, v: R.v, eps: R.Y.eps[4], ret: R.ret, gap: off(d, R.v)}; }); made = {key, rows}; return {...made, lv, c};
}
function every(d) {
  const M = combos(d), K = M.c.k, ok = M.rows.filter(r => !none(r.v)), vs = ok.map(r => r.v).sort((a, b) => a - b), up = ok.filter(r => r.v > d.price).length, rest = LIST(d.kind).filter(b => !K.includes(b[0])), f = k => r => k in r.o ? r.o[k] : r[k], R = [...M.rows].sort((a, b) => sortC[1] * ((f(sortC[0])(a) ?? -1e12) - (f(sortC[0])(b) ?? -1e12)));
  return `<p class="asay">${up.toLocaleString("en-IN")} of ${ok.length.toLocaleString("en-IN")} combinations are worth more than today's ${rs(d.price)}. The lowest is worth ${worth(vs[0])} a share, the middle one ${worth(vs[vs.length >> 1])} and the highest ${worth(vs.at(-1))}.</p><p class="mut">This counts combinations. It is not a chance: some of them are far likelier than others.</p>
    <div class="mcl">${K.map(k => { const why = M.c.lv[k] ? "your numbers" : three(d, state(d), k)[3]; return `<div><b>${esc(DEF[d.kind][k][1])}</b><span>${M.lv[k].map((v, i) => `<input type="number" step="${DEF[d.kind][k][4]}" value="${v}" data-ch="lev" data-k="${k}" data-i="${i}" aria-label="${["Low", "Middle", "High"][i]}, ${esc(DEF[d.kind][k][1])}">`).join("")}</span><small>${why}</small><button type="button" class="link" data-act="less" data-k="${k}">Leave out</button></div>`; }).join("")}</div>
    <div class="aso">${K.length < MOST ? `<label class="ipick">Add a term <select data-ch="more"><option value="">Choose</option>${rest.map(b => `<option value="${b[0]}">${esc(b[1])}</option>`).join("")}</select></label>` : `<span class="mut">Seven terms make ${M.rows.length.toLocaleString("en-IN")} combinations, which is the most this page works out at once.</span>`}</div>
    <div class="mgw"><table class="mg mxc"><thead><tr>${[...K.map(k => [k, DEF[d.kind][k][1]]), ["v", "Worth of one share"], ["gap", "Against the price"], ["eps", "Profit a share, year five"], ["ret", "Return a year"]].map(([k, n]) => `<th${sortC[0] === k ? ` aria-sort="${sortC[1] > 0 ? "ascending" : "descending"}"` : ""}><button type="button" data-act="sortc" data-k="${k}">${esc(n)}</button></th>`).join("")}<th></th></tr></thead><tbody>${R.slice(0, showC).map(r => `<tr>${K.map(k => `<td>${unit(d.kind, k, r.o[k])}</td>`).join("")}<td><b>${none(r.v) ? "–" : r.v <= 0 ? "Nothing" : rs(r.v)}</b></td><td style="${heat(r.gap, 100)}">${none(r.gap) ? "–" : sg(r.gap, 0) + "%"}</td><td>${rs(r.eps)}</td><td>${sg(r.ret)}%</td><td><button type="button" class="link" data-act="load" data-v='${JSON.stringify(r.o)}'>Open</button></td></tr>`).join("")}</tbody></table></div>${R.length > showC ? `<button type="button" class="act" data-act="morec">Show ${Math.min(300, R.length - showC)} more of ${(R.length - showC).toLocaleString("en-IN")} left</button>` : ""}`;
}

/* ---------- what moves it most: every bar, one at a time ---------- */
function movers(d) {
  const s = state(d), v0 = run(d, s).v, lo = v => none(v) || !(v0 > 0) ? v : Math.max(0, v), R = LIST(d.kind).map(b => { const k = b[0], t = three(d, s, k), a = lo(run(d, withAll(s, {[k]: t[0]})).v), z = lo(run(d, withAll(s, {[k]: t[2]})).v); return {k, n: b[1], t, a, z, w: none(a) || none(z) || none(v0) ? 0 : Math.max(Math.abs(a - v0), Math.abs(z - v0))}; }).sort((a, b) => b.w - a.w), most = Math.max(R[0].w, .01);
  const x = v => 50 + 50 * clamp((v - v0) / most, -1, 1), cell = v => none(v) ? "–" : `${v <= 0 ? "Nothing" : rs(v)}<small class="${tone(v - v0)}">${Math.abs(v - v0) < .05 ? "no change" : `${v < v0 ? "−" : "+"}${rs(Math.abs(v - v0))}`}</small>`;
  return `<p class="asay">${R[0].w > .05 ? `What matters most here: ${esc(R[0].n[0].toLowerCase() + R[0].n.slice(1))}.` : "Nothing moves the answer."} Each line changes one term for every year and leaves the others where you have them, at ${worth(v0)} a share.</p><div class="mgw"><table class="mg mxv"><thead><tr><th>Term</th><th>Low</th><th>Worth then</th><th aria-hidden="true"></th><th>Worth then</th><th>High</th><th>The step is</th></tr></thead><tbody>${R.map(r => { const a = x(r.a ?? v0), z = x(r.z ?? v0); return `<tr><th scope="row">${esc(r.n)}</th><td>${unit(d.kind, r.k, r.t[0])}</td><td>${cell(r.a)}</td><td class="vb"><span><i class="${(r.a ?? v0) < v0 ? "neg" : "pos"}" style="left:${Math.min(a, 50)}%;width:${Math.abs(a - 50)}%"></i><i class="${(r.z ?? v0) < v0 ? "neg" : "pos"}" style="left:${Math.min(z, 50)}%;width:${Math.abs(z - 50)}%"></i></span></td><td>${cell(r.z)}</td><td>${unit(d.kind, r.k, r.t[2])}</td><td class="wy">${esc(r.t[3])}</td></tr>`; }).join("")}</tbody></table></div>`;
}

/* ---------- what happened before ---------- */
function before(d) {
  const G = d.kind === "goods", L = d.like, W = d.world || {}, H = d.H, y = d.hcols.map((c, i) => [c, i]).filter(([c, i]) => i && /^Mar \d{4}$/.test(c)), ch = (w, n) => w?.fy[n] && w.fy[n - 1] ? 100 * (w.fy[n] / w.fy[n - 1] - 1) : null, grow = i => { const a = H[G ? "s" : "a"]; return a[i - 1] > 0 ? 100 * (a[i] / a[i - 1] - 1) : null; }, mar = i => G ? 100 * H.e[i] / H.s[i] : 100 * H.np[i] / H.a[i], dm = i => none(mar(i)) || none(mar(i - 1)) ? null : mar(i) - mar(i - 1);
  const R = y.map(([c, i]) => ({c, g: grow(i), m: mar(i), dm: dm(i), oil: ch(W.oil, +c.slice(4)), fx: ch(W.fx, +c.slice(4)), cop: ch(W.cop, +c.slice(4)), alu: ch(W.alu, +c.slice(4))})).reverse(), t = (v, p = 0) => `<td class="${tone(v)}">${none(v) ? "–" : sg(v, p)}</td>`, avg = A => A.length ? A.reduce((a, b) => a + b, 0) / A.length : null;
  const say = (k, n, cut) => { const a = R.filter(r => !none(r[k]) && !none(r.dm)), u = a.filter(r => r[k] > cut), o = a.filter(r => r[k] <= cut); return u.length > 1 && o.length > 1 ? `<li>In the ${u.length} years when ${n} rose more than ${cut}%, its ${G ? "margin" : "profit on ₹100 of assets"} moved by ${sg(avg(u.map(r => r.dm)), G ? 1 : 2)} points on average. In the other ${o.length} it moved by ${sg(avg(o.map(r => r.dm)), G ? 1 : 2)}.</li>` : ""; };
  const rule = d.rules || [], tt = L?.test || [];
  return `<h3>Its own years, beside oil, the rupee and metals</h3><div class="mgw"><table class="mg mxc"><thead><tr><th>Year to</th><th>${G ? "Sales" : "Assets"} grew, %</th><th>${G ? "Margin" : "Profit on ₹100 of assets"}</th><th>Change, points</th><th>Crude, %</th><th>Dollar in rupees, %</th><th>Copper, %</th><th>Aluminium, %</th></tr></thead><tbody>${R.map(r => `<tr><th scope="row">${r.c}</th>${t(r.g)}<td>${none(r.m) ? "–" : num(r.m, G ? 1 : 2)}</td>${t(r.dm, G ? 1 : 2)}${t(r.oil)}${t(r.fx, 1)}${t(r.cop)}${t(r.alu)}</tr>`).join("")}</tbody></table></div><ul class="ibl">${say("oil", "crude", 10)}${say("fx", "the dollar", 4)}${say("cop", "copper", 10)}</ul><p class="mut">Prices are averages of the year to March, in dollars. A handful of years can show a link that is only chance.</p>
    ${L ? `<h3>The ${L.n} company years most like it</h3><p>We looked for companies with the same pace over one and three years, the same ${G ? "margin" : "profit on assets"} and a similar size, in accounts from ${L.span[0]} to ${L.span[1]}. They come from ${L.firms} companies. This is what followed.</p><div class="mgw"><table class="mg mxc"><thead><tr><th></th>${[1, 2, 3, 4, 5].map(n => `<th>Year ${n}</th>`).join("")}</tr></thead><tbody>${[["g", G ? "Sales growth, the middle one" : "Asset growth, the middle one", 0], ["g", "The middle half, from", 1], ["g", "to", 2], ["g", "Cases that far", 3], ["m", G ? "Margin against today, points" : "Profit on assets against today", 0], ["m", "The middle half, from", 1], ["m", "to", 2]].map(([a, n, j]) => `<tr><th scope="row">${n}</th>${L[a].map(x => `<td>${x ? j === 3 ? x[j] : a === "m" ? sg(x[j], 1) : num(x[j]) + "%" : "–"}</td>`).join("")}</tr>`).join("")}</tbody></table></div>${tt.length ? `<p>Would this have worked? For every year from 2019 we made the same guess using only what was known then.</p><ul class="ibl">${tt.map(x => `<li>${x.h === 1 ? "One year" : "Three years"} ahead, ${x.n.toLocaleString("en-IN")} cases: it missed growth by ${num(x.mine)} points a year. The company's own pace missed by ${num(x.own)}, and one middle number for everyone by ${num(x.flat)}.</li>`).join("")}</ul><p class="mut">So treat it as a place to start from. It was barely better than the company's own pace, and over three years one middle number for every company did as well. Nobody can read growth closely from the past. Companies that failed and left the market are missing, which makes the record look kinder than it was.</p>` : ""}` : ""}
    ${rule.length ? `<h3>When the rules changed</h3><ul class="ibl">${rule.map(r => `<li><b>${esc(r.on)}</b>. ${esc(r.what)} ${esc(r.size)}. ${link(r.url, esc(r.by))}</li>`).join("")}</ul><p class="mut">We do not guess the next rule or give odds on one. Set the bar to the size you want to be ready for.</p>` : ""}`;
}

/* ---------- the Excel file ---------- */
function excel(d) {
  const s = state(d), R = go(d, s), k = d.kind, L = LAY[k], E = ends(d), QE = qends(d), h = d.hcols.length, head = t => [[[`${d.name}: ${t}`, 1]], [[`${R.X.name}${moved(s) ? ", with your changes" : ""}. ₹ crore unless it says otherwise. Sums on stated terms, not a forecast.`]], []], st = x => ({b: 4, p: 5, 2: 8, 3: 8, in: 2}[x] || 3);
  const fx = [...head("fixed terms"), [["Term", 6], ["Change these", 6], ["Where it comes from", 6]]], plain = t => String(t || "").replace(/<[^>]+>/g, "").replace(/&#39;/g, "'").replace(/&amp;/g, "&");
  for (const [q, r] of Object.entries(TROW[k])) { const b = DEF[k][q], i = +q.slice(-1); fx[r - 1] = q in DEF[k] ? [[`${b[1]}${b[5] === "%" ? ", %" : ", ₹"}`], [R.c[q], 2], [q in s.all ? "You set it" : plain(hint(d, q, s)?.t), 7]] : [[{nsh: "Shares, crore", own: "Part of the profit for its own shareholders", price: "Price of one share today, ₹", cash: "Cash and investments", debt: "Debt", minor: "Owned by others in its subsidiaries", base: "Sales of the last four quarters"}[q] || (q.startsWith("sh") ? `Share of a year's sales in quarter ${i + 1} after today` : `Usual margin of that quarter against its year, points, quarter ${i + 1}`)], [{nsh: d.base.n, own: d.open.own, price: d.price, cash: d.base.cash ?? 0, debt: d.base.debt ?? 0, minor: d.base.minor ?? 0, base: d.base.s ?? 0}[q] ?? (q.startsWith("sh") ? d.share[i] : d.sea[i]), 2]]; }
  const yr = [...head("by year"), [["", 6], ...d.hcols.map(c => [c, 6]), ...E.slice(0, R.N).map(e => [`To ${e}`, 6])]];
  for (const [title, , rows] of ROWS[k]) { yr[L.y[rows[0][0]] - 2] = [[title, 1]]; for (const [q, n, sty] of rows) yr[L.y[q] - 1] = [[n, sty === "b" ? 1 : 0], ...d.hcols.map((_, i) => { const v = filed(d, SAME[q] || q, i); return none(v) ? null : [v, sty === "in" ? 5 : st(sty)]; }), ...Array.from({length: R.N}, (_, i) => sty === "in" ? [R.X.val(q, i + 1), 2] : [(R.Y[SAME[q] || q] || [])[i], st(sty), yearCell(d, q, i + 1)?.slice(1)])]; }
  footRows(d, R).forEach(([n, v, sty, f], i) => { yr[L.foot - 1 + i] = [[n, sty[0] === "b" ? 1 : 0], [v ?? 0, sty === "p" ? 5 : sty.includes("2") ? 8 : sty === "b" ? 4 : 3, f]]; });
  const qt = [...head("by quarter"), [["", 6], ...d.Q.cols.map(c => [c, 6]), ...QE.map(e => [e, 6])]], name = Object.fromEntries(ROWS[k].flatMap(x => x[2]).map(r => [r[0], r]));
  for (const [q, r] of Object.entries(L.q)) { const a = q.replace("in.", ""), I = q !== a, n = name[a]; qt[r - 1] = [[n ? n[1] : a, 0], ...d.Q.cols.map((_, i) => { const v = qfiled(d, I ? q : a, i); return none(v) ? null : [v, I ? 5 : 3]; }), ...Array.from({length: Math.min(NQ, 4 * R.N)}, (_, j) => { const v = a === "v" ? R.Y.v[Math.floor(j / 4)] : R.Q[a][j], f = quarterCell(d, q, j, s); return [v, I ? f ? 5 : 2 : n ? st(n[2]) : 3, f?.slice(1)]; })]; }
  for (const A of [fx, yr, qt]) for (let i = 0; i < A.length; i++) A[i] = A[i] || [];
  return {fx, yr, qt, file: () => FWD.book([["Years", FWD.sheet(yr, [46, ...Array(h + R.N).fill(13)])], ["Quarters", FWD.sheet(qt, [46, ...Array(d.Q.cols.length + NQ).fill(12)])], ["Fixed", FWD.sheet(fx, [56, 16, 100])]])};
}

/* ---------- the page ---------- */
const BODY = {all: every, move: movers, past: before};
function view(B) { const d = B.d.one, t = S("mdl.tab", "pl"), e = $("[data-sheet]", B.el), w = $(".mgw", e), x = w?.scrollLeft, yy = w?.scrollTop, f = document.activeElement?.closest?.("[data-sheet]") ? document.activeElement : null, at = f && [f.dataset.ch, f.dataset.k, f.dataset.t ?? f.dataset.i]; e.innerHTML = BODY[t] ? BODY[t](d) : sheet(B); const n = $(".mgw", e); if (n) { if (w && e.dataset.t === t + S("mdl.time", "y")) { n.scrollLeft = x; n.scrollTop = yy; } else if (!BODY[t]) { const c = $("thead th.mfw", n), a = $("thead th:nth-child(2)", n); if (c) n.scrollLeft += c.getBoundingClientRect().left - a.getBoundingClientRect().right - (n.clientWidth > 600 ? 2 * c.offsetWidth : 0); } } e.dataset.t = t + S("mdl.time", "y"); if (at) $(`[data-ch="${at[0]}"][data-k="${at[1]}"][data-${at[0] === "lev" ? "i" : "t"}="${at[2]}"]`, e)?.focus(); $("[data-time]", B.el).hidden = !!BODY[t] || t === "dcf"; }
let soon = 0;
function paint(B, all = true) { const d = B.d.one; $("[data-top]", B.el).innerHTML = top(d); sync(B); cancelAnimationFrame(soon); soon = requestAnimationFrame(() => view(B)); if (all) $$("[data-ms]", B.el).forEach(e => { if (!e.contains(document.activeElement)) e.innerHTML = minis(d, state(d), e.dataset.ms); }); }
function put1(B, k, how, t, v) {                                                 // one number: for the whole plan, one year or one quarter
  const d = B.d.one, s = structuredClone(state(d)), b = DEF[d.kind][k]; if (!isFinite(v)) return; v = clamp(v, -100, 500);
  if (how === "all") { s.all[k] = v; delete s.y[k]; delete s.q[k]; }
  else if (how === "y") { (s.y[k] = s.y[k] || {})[t] = v; if (s.q[k]) { for (let j = 4 * t - 4; j < 4 * t; j++) delete s.q[k][j]; if (!Object.keys(s.q[k]).length) delete s.q[k]; } }
  else (s.q[k] = s.q[k] || {})[t] = v;
  keep(d, s);
}
VIEW.model = {
  load: o => ask("f_model", {f: o.f, isin: o.a[0]}),
  html(D, o) {
    if (!D.found) return empty(esc(D.why)); const d = D.one; if (d.miss) return `${empty(`${esc(d.miss)}.`)}${srcs(D.src)}`; if (o.a[1] && S("mdl.came", "") !== location.hash) { put("mdl.came", location.hash); put("mdl.tab", o.a[1]); put("mdl.time", "y"); }
    const s = state(d), tab = S("mdl.tab", "pl"), G = BARS[d.kind];
    return `<div class="mbk"><div class="mhdr"><div class="ichips" role="group" aria-label="Plan">${plans(d).map(p => `<button type="button" class="chip" data-act="plan" data-v="${p.id}">${esc(p.name)}</button>`).join("")}</div><p class="lead2"><span data-say></span> <button type="button" class="link" data-act="reset" hidden>Undo all my changes</button></p></div>${likely(d)}<div data-top aria-live="polite"></div>
      <div class="mgrid"><section class="mbars" aria-label="Bars"><div class="mall"><label for="mb-mix">Overall</label><input id="mb-mix" type="range" min="-100" max="100" step="5" value="${s.mix}" data-in="mix"><p><span>Hard years</span><span data-mix></span><span>Good years</span></p></div><div class="aso"><span class="mut">Years counted one by one</span><div class="seg" role="group" aria-label="Years">${[5, 10].map(v => `<button type="button" data-act="n" data-v="${v}">${v}</button>`).join("")}</div></div>${G.map(([n, L], i) => `<details class="mgp"${S("mdl.open", {0: 1, 1: 1, 2: 1})[i] ? " open" : ""} data-g="${i}"><summary>${n}</summary>${L.map(b => bar(d, s, b)).join("")}</details>`).join("")}</section>
      <section class="mwork"><div class="mtabs" role="group" aria-label="Sheets">${TABS(d).map(([k, n]) => `<button type="button" data-act="tab" data-v="${k}" aria-pressed="${tab === k}">${n}</button>`).join("")}</div><div class="mbar"><span class="seg" data-time role="group" aria-label="Periods">${[["y", "Years"], ["q", "Quarters"]].map(([k, n]) => `<button type="button" data-act="time" data-v="${k}" aria-pressed="${S("mdl.time", "y") === k}">${n}</button>`).join("")}</span><button type="button" class="chip" data-act="xl">Excel with live formulas</button></div><div data-sheet></div></section></div></div>${srcs(D.src)}`;
  },
  run(el, D, o, B) {
    if (!D.one || D.one.miss) return; paint(B); if (el.dataset.mdl) return; el.dataset.mdl = 1;
    el.addEventListener("toggle", e => { const g = e.target.dataset?.g; if (g != null) put("mdl.open", {...S("mdl.open", {0: 1, 1: 1, 2: 1}), [g]: e.target.open ? 1 : 0}); }, true);
    el.addEventListener("click", e => {
      const c = e.target.closest("[data-sheet] td"), d = B.d?.one; if (!c || !d) return; const out = $("[data-fx=f]", el), at = $("[data-fx=at]", el); if (!out) return; $$(".mpick", el).forEach(x => x.classList.remove("mpick")); c.classList.add("mpick"); const s = state(d), byq = S("mdl.time", "y") === "q", i = $("input", c), k = i ? i.dataset.k : c.dataset.c, t = i ? +i.dataset.t : +c.dataset.t, h = byq ? d.Q.cols.length : d.hcols.length;
      if (c.dataset.foot) { const f = footRows(d, go(d, s))[+c.dataset.foot]; at.textContent = `B${LAY[d.kind].foot + +c.dataset.foot}`; out.textContent = "=" + f[3]; return; } if (!k) return;
      const r = byq ? LAY[d.kind].q[i ? "in." + k : SAME[k] || k] : LAY[d.kind].y[k]; if (c.dataset.h) { at.textContent = `${ABC(+c.dataset.h + 1)}${r || ""}`; out.textContent = c.textContent ? "Filed by the company" : "Not on file"; return; }
      at.textContent = `${ABC(h + (byq || !i ? t + 1 : t))}${r || ""}`; out.textContent = i ? byq ? quarterCell(d, "in." + k, t, s) || `${i.value}, set by you` : s.y[k]?.[t] != null ? `${i.value}, set by you` : k in s.all ? `${i.value}, from your bar` : `${i.value}, from the plan` : byq ? r ? quarterCell(d, k in LAY[d.kind].q ? k : SAME[k] || k, t, s) : "One quarter of the year's figure on the Years sheet" : yearCell(d, k, t + 1);
    });
    el.addEventListener("keydown", e => { const a = e.target; if (a.dataset?.ch !== "cell" || !["Enter", "ArrowDown", "ArrowUp"].includes(e.key)) return; e.preventDefault(); const A = $$("[data-ch=cell]", el).filter(x => x.dataset.t === a.dataset.t), n = A[A.indexOf(a) + (e.key === "ArrowUp" ? -1 : 1)]; if (n) { n.focus(); n.select(); } else a.blur(); });
    el.addEventListener("paste", e => { const a = e.target; if (a.dataset?.ch !== "cell") return; const v = (e.clipboardData.getData("text") || "").trim().split(/\r?\n/).map(r => r.split("\t")); if (v.length < 2 && v[0].length < 2) return; e.preventDefault(); const d = B.d.one, how = S("mdl.time", "y"), K = [...new Set($$("[data-ch=cell]", el).map(x => x.dataset.k))], k0 = K.indexOf(a.dataset.k), last = Math.max(...$$("[data-ch=cell]", el).map(x => +x.dataset.t)); v.forEach((r, i) => r.forEach((x, j) => { const k = K[k0 + i], t = +a.dataset.t + j, y = parseFloat(x.replace(/[,%₹\s]/g, "")); if (k && t <= last && isFinite(y)) put1(B, k, how, t, y); })); paint(B); });
  },
  act: {
    bar(a, B) { put1(B, a.dataset.k, "all", 0, +a.value); paint(B); }, num(a, B) { if (a.value !== "") put1(B, a.dataset.k, "all", 0, +a.value); paint(B); }, part(a, B) { put1(B, a.dataset.k, a.dataset.h, +a.dataset.t, +a.value); paint(B, false); },
    cell(a, B) { const v = parseFloat(a.value.replace(/[,%₹\s]/g, "")); if (isFinite(v)) put1(B, a.dataset.k, S("mdl.time", "y"), +a.dataset.t, v); paint(B); }, mix(a, B) { const d = B.d.one; keep(d, {...state(d), mix: +a.value}); paint(B); },
    use(b, B) { put1(B, b.dataset.k, "all", 0, +b.dataset.v); paint(B); }, clear(b, B) { const d = B.d.one, s = structuredClone(state(d)), k = b.dataset.k; delete s.all[k]; delete s.y[k]; delete s.q[k]; keep(d, s); paint(B); },
    open(b, B) { const k = b.dataset.k, d = B.d.one; openB[k] = openB[k] === b.dataset.v ? null : b.dataset.v; const e = b.closest("[data-bar]"); $$("[data-act=open]", e).forEach(x => x.setAttribute("aria-expanded", x.dataset.v === openB[k])); $("[data-ms]", e).innerHTML = minis(d, state(d), k); },
    plan(b, B) { const d = B.d.one; keep(d, {...K0(), plan: b.dataset.v, n: state(d).n}); paint(B); }, reset(b, B) { const d = B.d.one; keep(d, {...K0(), plan: state(d).plan}); paint(B); }, n(b, B) { const d = B.d.one; keep(d, {...state(d), n: +b.dataset.v}); paint(B); },
    tab(b, B) { put("mdl.tab", b.dataset.v); $$("[data-act=tab]", B.el).forEach(x => x.setAttribute("aria-pressed", x === b)); view(B); }, time(b, B) { put("mdl.time", b.dataset.v); $$("[data-act=time]", B.el).forEach(x => x.setAttribute("aria-pressed", x === b)); view(B); },
    lev(a, B) { const d = B.d.one, c = combo(d), k = a.dataset.k, v = [...(c.lv[k] || three(d, state(d), k).slice(0, 3))]; if (!isFinite(+a.value) || a.value === "") return; v[+a.dataset.i] = +a.value; putC(d, {...c, lv: {...c.lv, [k]: v}}); view(B); }, more(a, B) { const d = B.d.one, c = combo(d); if (a.value && c.k.length < MOST) putC(d, {...c, k: [...c.k, a.value]}); view(B); }, less(b, B) { const d = B.d.one, c = combo(d); if (c.k.length > 1) putC(d, {...c, k: c.k.filter(k => k !== b.dataset.k)}); view(B); },
    sortc(b, B) { sortC = [b.dataset.k, sortC[0] === b.dataset.k ? -sortC[1] : -1]; view(B); }, morec(b, B) { showC += 300; view(B); }, load(b, B) { const d = B.d.one; keep(d, withAll(state(d), JSON.parse(b.dataset.v))); paint(B); $("[data-top]", B.el).scrollIntoView({block: "center"}); },
    hist(b, B) { const t = $('[data-act=tab][data-v=past]', B.el); t.click(); t.scrollIntoView({block: "start"}); },
    xl(b, B) { const d = B.d.one, a = document.createElement("a"); a.href = URL.createObjectURL(excel(d).file()); a.download = `${(d.sym || d.isin).replace(/[^\w-]+/g, "")}-model.xlsx`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); },
  },
};
window.MDL = {run: (d, s) => go(d, {...K0(), ...s}), plans, state, terms, ROWS, LAY, TROW, QIN, LIST, yearCell, quarterCell, ABC, SAME, K0, excel, footRows, three, withAll, combos};

}
