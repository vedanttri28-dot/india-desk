/* Results season. VIEW.results = the page; resPop(fund) = the pop up, shown once each time a company the fund holds reports. One company's card is the same in both. Figures come from results.py. */
"use strict";
{
const {$, esc, none, num, sg, pct, tone, fw, FILE, srcs, chips, pick, box, empty, asked, ask, S, put, VIEW} = INS;
const cr = v => none(v) ? "–" : `${v < 0 ? "−" : ""}₹${Math.round(Math.abs(v)).toLocaleString("en-IN")} crore`, rs = v => none(v) ? "–" : `₹${num(Math.abs(v), 1)}`;
const KIND = {both: ["Grew and kept more", "pos"], less: ["Grew but kept less", ""], fell: ["Sales fell", "neg"], other: ["Lenders and others", ""]};
const bars = (v, t, q) => { if (v.length < 3) return ""; const a = Math.min(0, ...v), b = Math.max(0, ...v), H = 84, y = x => H * (b - x) / (b - a || 1), W = 100 / v.length, yr = v.length - 5; return `<figure class="rsb"><figcaption>${t}</figcaption><svg viewBox="0 0 100 ${H}" preserveAspectRatio="none" role="img" aria-label="${t}, last ${v.length} quarters to ${q}: ${v.map(x => Math.round(x)).join(", ")} ₹ crore">${v.map((x, i) => `<rect class="${i === v.length - 1 ? "now" : i === yr ? "was" : ""}${x < 0 ? " dn" : ""}" x="${i * W + W * .14}" width="${W * .72}" y="${Math.min(y(x), y(0))}" height="${Math.max(.8, Math.abs(y(x) - y(0)))}"/>`).join("")}</svg></figure>`; };

/* ---------- one company ---------- */
const fact = (t, v, s = "") => `<div><dt>${t}</dt><dd>${v}</dd>${s ? `<p>${s}</p>` : ""}</div>`;
function card(r) {
  const e = r.exp, gap = e ? 100 * (r.s / e.s - 1) : null;
  return `<p class="asay">${esc(r.say)}</p><dl class="rsf">
    ${fact("Sales", cr(r.s), `${pct(r.sy, 0)} on a year before, ${pct(r.sq, 0)} on the quarter before`)}
    ${fact("Profit after tax", cr(r.np), none(r.ny) || r.np < 0 ? `${cr(r.npy)} a year before` : `${pct(r.ny, 0)} on a year before`)}
    ${none(r.m) ? "" : fact("Kept of every ₹100 of sales", rs(r.m), none(r.my) ? "" : Math.abs(r.my) < .05 ? "The same as a year before" : `<span class="${tone(r.my)}">${rs(r.my)} ${r.my > 0 ? "more" : "less"}</span> than a year before`)}
    ${fact("Against what brokers expected", e ? pct(gap, 1) : "No figure", e ? `Sales of ${cr(e.s)}, the average of ${e.n} on ${esc(e.on)}` : "We hold no estimate saved before this filing")}
    ${fact("The share after the filing", none(r.raw) ? "Not measured" : pct(r.raw, 1), none(r.raw) ? "" : `${r.two ? "Two sessions, as it was filed in trading hours" : "First session"}.${none(r.d1) ? "" : ` Against its industry ${pct(r.d1, 1)}${none(r.d5) ? "" : `, and ${pct(r.d5, 1)} after a week`}`}`)}
    ${fact("What that did to your fund", none(r.hit) ? "–" : `<span class="${tone(r.hit, .005)}">${sg(r.hit, 2)}</span> points`, r.w ? `You hold ${num(r.w, 2)}%${r.b ? `, the benchmark ${num(r.b, 2)}%` : ", not in the benchmark"}` : `Not held. The benchmark has ${num(r.b, 2)}%`)}</dl>
    <div class="rsbs">${bars(r.trend, "Sales by quarter", r.q)}${bars(r.ptrend, "Profit by quarter", r.q)}</div><p class="mut">The dark bar is ${esc(r.q)}. The outlined bar is the same quarter a year before.</p>
    <p class="rsl"><a href="${FILE(r.isin)}">Company page</a><a href="#/calls/${r.isin}">What the chief said</a><a href="#/dcf/${r.isin}">What it is worth</a></p>`;
}

/* ---------- the pop up: every company and every trade, never a shortened list ---------- */
let D0 = null, F0 = "", at = "", W0 = null, X0 = null, BY = {}, seq = 0;
const P = {t: "own", q: "", n: 120, side: "all", who: "all", by: {own: ["hit", -1], all: ["cap", -1], deals: ["cr", -1]}, back: "own"};
const held = D => D.rows.filter(r => r.w && r.q === D.season);
const TAB = {own: "Your companies", all: "Every company", deals: "Every buy and sell", next: "Who reports next"};
const gap = r => r.exp ? 100 * (r.s / r.exp.s - 1) : null, grew = r => none(r.ny) || r.np < 0 ? null : r.ny;
const CO = [["name", "Company", r => r.name, 1], ["s", "Sales, ₹ crore", r => r.s], ["sy", "Sales growth", r => r.sy], ["np", "Profit, ₹ crore", r => r.np], ["ny", "Profit growth", grew], ["m", "Kept of ₹100", r => r.m], ["my", "Change", r => r.my], ["exp", "Against brokers", gap], ["raw", "Share next day", r => r.raw], ["buy", "Funds that bought", r => r.buy], ["sell", "Funds that sold", r => r.sell], ["at", "Filed", r => r.at], ["hit", "Your fund, points", r => r.hit]];
const DL = [["fund", "Fund", r => r.fund, 1], ["co", "Company", r => r.co, 1], ["did", "What it did", r => r.did, 1], ["cr", "₹ crore", r => Math.abs(r.cr ?? 0)], ["pc", "Change in shares", r => r.pc], ["w0", "Weight before", r => r.w0], ["w1", "Weight after", r => r.w1], ["sy", "Its sales growth", r => r.r?.sy], ["ny", "Its profit growth", r => r.r && grew(r.r)], ["raw", "Share after results", r => r.r?.raw]];
const DID = {all: "Every trade", buy: "Bought", sell: "Sold", new: "First purchase", out: "Sold all of it"};
const gr = (v, d = 0) => none(v) ? "–" : `<i class="${tone(v)}">${sg(v, d)}%</i>`;
const sorted = (R, cols, [k, d]) => { const V = cols.find(c => c[0] === k)?.[2]; if (!V) return R; return [...R].sort((a, b) => { const x = V(a), y = V(b); return none(x) - none(y) || (x < y ? -d : x > y ? d : 0); }); };
const grid = (cols, rows, [k, d], cls) => `<div class="rgw" tabindex="0" role="region" aria-label="Table"><table class="rg ${cls}"><thead><tr>${cols.map(c => `<th${c[3] ? ` class="l"` : ""}${c[0] === k ? ` aria-sort="${d > 0 ? "ascending" : "descending"}"` : ""}><button type="button" data-sort="${c[0]}">${c[1]}</button></th>`).join("")}</tr></thead><tbody>${rows}</tbody></table></div>`;
const coRow = (r, own) => `<tr><th class="l" scope="row"><button type="button" data-go="${r.isin}">${esc(r.name)}</button><small>${esc(r.sector || "")}${r.w ? `, you ${num(r.w, 2)}%` : r.b ? `, benchmark ${num(r.b, 2)}%` : ""}${r.q !== D0.season ? `, still ${esc(r.q)}` : ""}</small></th><td>${num(r.s, 0)}</td><td>${gr(r.sy)}</td><td>${num(r.np, 0)}</td><td>${none(r.ny) || r.np < 0 ? r.np < 0 ? "Loss" : none(r.npy) ? "–" : "Out of loss" : gr(r.ny)}${r.odd ? "<sup>1</sup>" : ""}</td><td>${num(r.m, 1)}</td><td>${none(r.my) ? "–" : `<i class="${tone(r.my)}">${sg(r.my, 1)}</i>`}</td><td>${gr(gap(r), 1)}</td><td>${gr(r.raw, 1)}</td><td>${r.buy ?? "–"}</td><td>${r.sell ?? "–"}</td><td>${esc(r.on || "–")}</td>${own ? `<td>${none(r.hit) ? "–" : `<i class="${tone(r.hit, .005)}">${sg(r.hit, 2)}</i>`}</td>` : ""}</tr>`;
const said = (side, how) => how === "new" ? "First purchase" : how === "out" ? "Sold all of it" : side === 2 ? "Added as money came in" : side > 0 ? "Bought more" : side < 0 ? typeof how === "number" && how <= -50 ? "Sold most of it" : "Sold some" : "Small change";
function unpack(X) {
  return X.rows.map(([a, c, side, cr, how, w0, w1]) => ({house: X.funds[a][0], fund: X.funds[a][1], act: X.funds[a][2], isin: X.shares[c][0], co: X.shares[c][1], known: X.shares[c][2], side, cr, pc: typeof how === "number" ? how : null, how: typeof how === "string" ? how : "", did: said(side, how), up: (cr ?? (typeof how === "number" ? how : how === "new" ? 1 : -1)) > 0, w0, w1, r: BY[X.shares[c][0]]}));
}
const dlRow = r => `<tr><th class="l" scope="row">${esc(r.fund)}<small>${esc(r.house)}${r.act ? "" : ", index fund"}</small></th><td class="l">${r.r ? `<button type="button" data-go="${r.isin}">${esc(r.co)}</button>` : esc(r.co)}</td><td class="l"><i class="${r.up ? "pos" : "neg"}">${r.did}</i></td><td>${none(r.cr) ? "–" : num(Math.abs(r.cr), Math.abs(r.cr) < 10 ? 1 : 0)}</td><td>${none(r.pc) ? "–" : `<i class="${tone(r.pc)}">${sg(r.pc, 1)}%</i>`}</td><td>${none(r.w0) ? "0" : num(r.w0, 2)}%</td><td>${none(r.w1) ? "0" : num(r.w1, 2)}%</td><td>${gr(r.r?.sy)}</td><td>${r.r ? r.r.np < 0 ? "Loss" : gr(r.r.ny) : "–"}</td><td>${gr(r.r?.raw, 1)}</td></tr>`;
const hunt = (R, f) => { const q = P.q.trim().toLowerCase(); return q ? R.filter(r => f(r).toLowerCase().includes(q)) : R; };
const wait = `<div class="sk" style="height:42px"></div><div class="sk" style="height:300px;margin-top:12px"></div>`, more = (n, of, word) => of > n ? `<button type="button" class="act" data-more>Show ${Math.min(300, of - n)} more, ${of - n} left</button>` : `<p class="mut">All ${of.toLocaleString("en-IN")} ${word} are on this list.</p>`;
const find = (t, side = "") => `<div class="rgf"><input type="search" class="mini" data-find placeholder="${t}" aria-label="${t}" value="${esc(P.q)}">${side}</div>`;
const sel = (k, o, t) => `<label class="ipick">${t} <select data-set="${k}">${Object.entries(o).map(([v, x]) => `<option value="${v}"${P[k] === v ? " selected" : ""}>${x}</option>`).join("")}</select></label>`;
function trades(R0, one) {
  let R = R0.filter(r => P.side === "all" || (P.side === "buy" ? r.up : P.side === "sell" ? !r.up : r.how === P.side)).filter(r => P.who === "all" || (P.who === "act" ? r.act : r.house === BASE().house && (r.fund === BASE().fund || P.who === "house")));
  R = sorted(hunt(R, r => `${r.fund} ${r.house} ${r.co}`), DL, P.by.deals);
  const up = R.filter(r => r.up), sum = L => L.reduce((a, r) => a + Math.abs(r.cr || 0), 0), cols = one ? DL.filter(c => !["co", "sy", "ny", "raw"].includes(c[0])) : DL, cut = r => one ? dlRow(r).replace(/<td class="l">(<button.*?<\/button>|[^<]*)<\/td>/, "").replace(/(<td>(?:(?!<td>).)*<\/td>){3}<\/tr>$/, "</tr>") : dlRow(r);
  return `${find(one ? "Search a fund or house" : "Search a fund, a house or a company", sel("side", DID, "Show") + sel("who", {all: "Every fund", act: "Without index funds", ...(BASE().house && !one ? {house: `All of ${BASE().house}`} : {})}, "Funds"))}<p class="mut">${R.length.toLocaleString("en-IN")} changes between ${esc(X0.from)} and ${esc(X0.to)}: ${up.length.toLocaleString("en-IN")} up, worth ${cr(sum(up))}, and ${(R.length - up.length).toLocaleString("en-IN")} down, worth ${cr(sum(R.filter(r => !r.up)))}.</p>${R.length ? grid(cols, R.slice(0, P.n).map(cut).join(""), P.by.deals, one ? "tr1" : "trs") + more(P.n, R.length, "changes") : empty("No trade fits these choices.")}<p class="mut">Worked out from the number of shares each fund filed at both month ends, valued at the newest month end price. A small change is under 3% of the holding, and often only money moving in and out of the fund. Houses that print weights without share counts are not here.</p>`;
}
const BASE = () => { const m = X0 && D0 ? X0.funds.find(f => f[1] === D0.name || `${f[0]} ${f[1]}` === D0.name) : null; return m ? {house: m[0], fund: m[1]} : {}; };
function quarters(Q) {
  if (!Q?.found) return Q ? "" : wait;
  const growth = (v, i) => i >= 4 && v[i - 4] > 0 && !none(v[i]) ? gr(100 * (v[i] / v[i - 4] - 1)) : "–", part = /%/, L = Q.rows.flatMap(([k, v]) => [[k.replace("OPM %", "Operating margin, %"), v.map(x => none(x) ? "–" : num(x, part.test(k) || /EPS/.test(k) ? 1 : 0)), part.test(k)], ...(/^(Sales|Revenue|Net Profit)$/.test(k) ? [[`${k} growth on a year before`, v.map((_, i) => growth(v, i)), true]] : [])]);
  return `<h3>Quarter by quarter, ₹ crore</h3><div class="rgw" tabindex="0" role="region" aria-label="Quarterly accounts"><table class="rg qt"><thead><tr><th class="l">Line</th>${Q.q.map(q => `<th>${esc(q)}</th>`).join("")}</tr></thead><tbody>${L.map(([k, v, soft]) => `<tr${soft ? ` class="soft"` : ""}><th class="l" scope="row">${esc(k)}</th>${v.map(x => `<td>${x}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}
let Q0 = {};
function body() {
  const d = $("#respop"), r = at && (BY[at] || D0.rows.find(x => x.isin === at)), db = $(".db", d);
  $("h2", d).textContent = r ? r.name : `Results season, ${D0.season} quarter`;
  $(".meta", d).textContent = r ? `${r.q} quarter${r.on ? `, filed ${r.on}` : ""}` : D0.name;
  $(".rtabs", d).innerHTML = r ? `<button type="button" data-back>Back to the list</button>` : Object.entries(TAB).map(([k, t]) => { const n = {own: D0.rows.filter(x => x.w).length, all: W0?.rows.length, deals: X0?.rows.length, next: D0.ahead.length}[k]; return `<button type="button" data-tab="${k}" aria-pressed="${P.t === k}">${t}${n == null ? "" : ` <small>${n.toLocaleString("en-IN")}</small>`}</button>`; }).join("");
  if (r) {
    const T = X0 ? unpack(X0).filter(x => x.isin === at) : null;
    db.innerHTML = `${card(r)}${quarters(Q0[at])}<h3>Every fund that bought or sold it</h3>${T ? T.length ? trades(T, true) : empty("No fund on file changed its holding in the last month.") : wait}`;
  } else if (P.t === "next") {
    db.innerHTML = D0.ahead.length ? `<ul class="rsm nx wide">${hunt(D0.ahead, a => a.name).map(a => `<li><span>${esc(a.name)}<small>${a.w ? `You ${num(a.w, 2)}%` : `Not held, benchmark ${num(a.b, 2)}%`}</small></span><span>${a.want ? `Sales of ${cr(a.want.s)} for ${esc(a.want.q)}${none(a.want.g) ? "" : `, ${pct(a.want.g, 0)} on a year before`}<small>Average of ${a.want.n} ${a.want.n === 1 ? "broker" : "brokers"}, ${esc(a.want.on)}</small>` : `<small>No estimate for the quarter on file</small>`}</span><b>${a.sure ? "" : "<small>about</small> "}${esc(a.on)}</b></li>`).join("")}</ul>` : empty("No date in the next four months.");
  } else if (P.t === "deals") {
    db.innerHTML = X0 ? trades(unpack(X0)) : wait;
  } else {
    const own = P.t === "own", src = W0 ? W0.rows : own ? D0.rows : null;
    if (!src) return db.innerHTML = wait;
    const R = sorted(hunt(src.filter(x => !own || x.w), x => `${x.name} ${x.sector || ""}`), CO, P.by[P.t]), cols = own ? CO : CO.slice(0, -1);
    db.innerHTML = `${own ? D0.say.map(s => `<p class="asay">${esc(s)}</p>`).join("") : ""}${find("Search a company or a sector")}${R.length ? grid(cols, R.slice(0, P.n).map(x => coRow(x, own)).join(""), P.by[P.t], "co") + more(P.n, R.length, "companies") : empty("No company has that name.")}<p class="mut">Against the same quarter a year before. Press a company for its accounts quarter by quarter and every fund that traded it.${own ? " The last column is your weight times the move of the share in the first session after the filing." : ""} Funds are counted over the last month, index funds left out.${R.some(x => x.odd) ? " <sup>1</sup> A large gain or loss outside the business sits in one of the two quarters." : ""}</p>`;
  }
}
const newest = () => { const w = $("#respop .qt")?.parentElement; if (w) w.scrollLeft = w.scrollWidth; };
const draw = top => { const d = $("#respop"), db = $(".db", d), y = db.scrollTop, g = $(".rgw", db)?.scrollLeft; body(); db.scrollTop = top ? 0 : y; if (!top && g && $(".rgw", db)) $(".rgw", db).scrollLeft = g; newest(); };
const to = i => { if (!at) P.back = P.t; at = i; P.q = ""; P.side = P.who = "all"; P.n = 120; draw(true); $("#respop-h").focus(); if (i && !Q0[i]) ask("f_season", {f: F0, isin: i}).then(x => { Q0[i] = x; if (at === i) draw(); }).catch(() => { Q0[i] = {found: false}; if (at === i) draw(); }); };
function build() {
  const d = document.createElement("dialog"); d.id = "respop"; d.setAttribute("aria-labelledby", "respop-h");
  d.innerHTML = `<div class="dh"><div><h2 id="respop-h" tabindex="-1"></h2><p class="meta"></p></div><button class="x" type="button" data-x aria-label="Close"><svg class="i" aria-hidden="true"><use href="#x"/></svg></button></div><div class="rtabs" role="group" aria-label="Lists"></div><div class="db"></div>`;
  d.addEventListener("click", e => {
    if (e.target === d || e.target.closest("[data-x],a")) return d.close();
    const h = k => e.target.closest(`[data-${k}]`), g = h("go"), t = h("tab"), s = h("sort");
    if (g) return to(g.dataset.go);
    if (h("back")) { at = ""; P.t = P.back; P.q = ""; P.n = 120; return draw(true); }
    if (t) { P.t = t.dataset.tab; P.q = ""; P.n = 120; return draw(true); }
    if (h("more")) { P.n += 300; return draw(); }
    if (s) { const k = s.dataset.sort, w = at || P.t === "deals" ? "deals" : P.t; P.by[w] = [k, P.by[w][0] === k ? -P.by[w][1] : ["name", "fund", "co", "did"].includes(k) ? 1 : -1]; draw(); $(`[data-sort="${k}"]`, d)?.focus(); }
  });
  d.addEventListener("input", e => { if (!e.target.matches("[data-find]")) return; P.q = e.target.value; P.n = 120; const t = ++seq; setTimeout(() => { if (t !== seq) return; draw(); const f = $("[data-find]", d); f?.focus(); f?.setSelectionRange(P.q.length, P.q.length); }, 180); });
  d.addEventListener("change", e => { const s = e.target.closest("[data-set]"); if (s) { P[s.dataset.set] = s.value; P.n = 120; draw(); } });
  d.addEventListener("close", () => put("res.seen", {...S("res.seen", {}), [F0]: D0.last}));
  document.body.append(d); return d;
}
const open = (D, f, i) => {
  $("#respeek")?.remove(); if (f !== F0) W0 = null; D0 = D; F0 = f; at = ""; P.t = "own"; P.q = ""; P.n = 120; BY = Object.fromEntries((W0 || D).rows.map(r => [r.isin, r]));
  const d = $("#respop") || build(); d.open || d.showModal(); i ? to(i) : draw(true); $("#respop-h").focus();
  ask("f_season", {f}).then(x => { if (F0 !== f || !x.found) return; W0 = x; BY = Object.fromEntries(x.rows.map(r => [r.isin, r])); d.open && draw(); }).catch(() => {});
  ask("f_season", {f, who: "deals"}).then(x => { X0 = x; d.open && draw(); }).catch(() => {});
};
function peek(D, f) {                                           // a card in the corner: it must never cover or block the page. The pop up itself opens only when asked for
  const c = document.createElement("section"); c.id = "respeek"; c.setAttribute("aria-label", "Results season");
  c.innerHTML = `<button class="x" type="button" data-x aria-label="Close"><svg class="i" aria-hidden="true"><use href="#x"/></svg></button><h2>Results season, ${esc(D.season)} quarter</h2><p>${esc(D.say[0])}</p><button type="button" class="act main" data-see>See how they did</button>`;
  c.addEventListener("click", e => { const see = e.target.closest("[data-see]"); if (!see && !e.target.closest("[data-x]")) return; c.remove(); if (see) open(D, f); else put("res.seen", {...S("res.seen", {}), [f]: D.last}); });
  $("#respeek")?.remove(); document.body.append(c);
}
window.resPop = async f => {                                  // on opening the desk: only when something new was filed since it was last closed, and never over something else
  if (!f || !f.startsWith("s-") || S("res.off", "") === "1") return;
  try { const D = await ask("f_results", {f}); if (D.found && D.last && D.last > (S("res.seen", {})[f] || "") && held(D).length && !$("dialog[open]") && /^(#\/(home|today|fund)?)?$/.test(location.hash)) peek(D, f); } catch { /* the page itself says so if it is opened */ }
};

/* ---------- the page ---------- */
VIEW.results = {
  load: o => ask("f_results", {f: o.f}),
  html(D, o) {
    if (!D.found) return `${asked(D, o)}${empty(esc(D.why))}`;
    const who = S("res.who", "own"), k = S("res.kind", "all"), by = S("res.by", "size"), base = D.rows.filter(r => who === "own" ? r.w : who === "bm" ? r.b : r.b && !r.w), R = base.filter(r => k === "all" || r.kind === k);
    const V = {size: r => Math.max(r.w, r.b), sales: r => r.sy, profit: r => r.ny, margin: r => r.my, move: r => r.raw, new: r => r.at || ""}[by];
    R.sort((a, b) => none(V(a)) - none(V(b)) || (V(a) < V(b) ? 1 : V(a) > V(b) ? -1 : 0));
    const row = r => `<li><button type="button" data-act="one" data-i="${r.isin}"><span>${esc(r.name)}<small>${r.w ? `You ${num(r.w, 2)}%` : `Benchmark ${num(r.b, 2)}%`}${r.q !== D.season ? `, still ${esc(r.q)}` : r.on ? `, filed ${esc(r.on)}` : ""}</small></span><span class="n" data-h="Sales">${pct(r.sy, 0)}</span><span class="n" data-h="Profit">${none(r.ny) || r.np < 0 ? `<small>${r.np < 0 ? "Loss" : "Out of loss"}</small>` : pct(r.ny, 0)}${r.odd ? "<sup>1</sup>" : ""}</span><span class="n" data-h="Kept"><i class="${tone(r.my)}">${sg(r.my, 1)}</i></span><span class="n" data-h="Share">${pct(r.raw, 1)}</span><span class="n" data-h="Fund"><i class="${tone(r.hit, .005)}">${sg(r.hit, 2)}</i></span></button></li>`;
    const g = x => x && !none(x.g) ? `${sg(x.g, 0)}%` : "–", n = z => base.filter(r => r.kind === z).length;
    return `${asked(D, o)}<div class="rsstat"><p class="lead2">${D.say.map(esc).join(" ")}</p><button type="button" class="act main" data-act="pop">Open the pop up</button></div>
      <dl class="rsf rstop">${fact("Operating profit behind your fund", g(D.mine), D.mine ? `On a year before, from holdings worth ${num(D.mine.part, 0)}% of the fund` : "Too few holdings have the figures")}${fact("Behind its benchmark", g(D.bench), D.bench ? `From companies worth ${num(D.bench.part, 0)}% of it` : "Too few companies have the figures")}${fact("Results days, added up", `<span class="${tone(D.hit, .005)}">${sg(D.hit, 2)}</span> points`, "Your weight times the first session after each filing")}</dl>
      ${box("Company by company", `${chips("res.who", [["own", "You hold", D.rows.filter(r => r.w).length], ["bm", "In the benchmark", D.rows.filter(r => r.b).length], ["not", "In the benchmark, not held", D.rows.filter(r => r.b && !r.w).length]], who)}${chips("res.kind", [["all", "Every result", base.length], ...Object.entries(KIND).filter(([z]) => n(z)).map(([z, t]) => [z, t[0], n(z)])], k)}<div class="aso">${pick("res.by", [["size", "Weight"], ["new", "Newest filing"], ["sales", "Sales growth"], ["profit", "Profit growth"], ["margin", "Change in margin"], ["move", "Share's move"]], by, "Order by")}</div>
        <div class="rshead" aria-hidden="true"><span>Company</span><span>Sales</span><span>Profit</span><span>Kept of ₹100</span><span>Share next day</span><span>Fund, points</span></div><ul class="rsr">${R.map(row).join("")}</ul>${R.length ? "" : empty("No company fits both choices.")}${R.some(r => r.odd) ? `<p class="mut"><sup>1</sup> A large gain or loss outside the business sits in one of the two quarters. Open the company to see how much.</p>` : ""}`, "", "Against the same quarter a year before. Click a company for its card. Weights are from the last portfolio the fund filed.")}
      ${box("Who reports next, and what brokers look for", D.ahead.length ? `<ul class="rsm nx wide">${D.ahead.map(a => `<li><span><a href="${FILE(a.isin)}">${esc(a.name)}</a><small>${a.w ? `You ${num(a.w, 2)}%` : `Not held, benchmark ${num(a.b, 2)}%`}</small></span><span>${a.want ? `Sales of ${cr(a.want.s)} for ${esc(a.want.q)}${none(a.want.g) ? "" : `, ${pct(a.want.g, 0)} on a year before`}<small>Average of ${a.want.n} ${a.want.n === 1 ? "broker" : "brokers"}, ${esc(a.want.on)}</small>` : `<small>No estimate for the quarter on file</small>`}</span><b>${a.sure ? "" : "<small>about</small> "}${esc(a.on)}</b></li>`).join("")}</ul>` : empty("No date in the next four months."), "", "A date without the word about was announced to the exchange. The others follow last year's filing date.")}
      <p class="rso"><label><input type="checkbox" data-ch="off"${S("res.off", "") === "1" ? "" : " checked"}> Show the pop up when a company I hold files new results</label></p>${srcs(D.src)}`;
  },
  act: {pop: (b, B) => open(B.d, B.o.f), one: (b, B) => open(B.d, B.o.f, b.dataset.i), off: (b) => put("res.off", b.checked ? "" : "1")},
};
}
