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

/* ---------- the pop up ---------- */
let D0 = null, F0 = "", at = -1, L = [];
const held = D => D.rows.filter(r => r.w && r.q === D.season);
const mini = (r, v) => `<li><button type="button" data-go="${r.isin}"><span>${esc(r.name)}<small>${esc(r.say.split(". ")[0])}</small></span><b>${v}</b></button></li>`;
function front(D) {
  const h = held(D).filter(r => !none(r.hit)).sort((a, b) => b.hit - a.hit), up = h.filter(r => r.hit > 0).slice(0, 4), dn = h.filter(r => r.hit < 0).slice(-4).reverse(), pt = r => `<span class="${tone(r.hit, .005)}">${sg(r.hit, 2)}</span>`;
  return `${D.say.map(s => `<p class="asay">${esc(s)}</p>`).join("")}<div class="rs2"><section><h3>Helped your fund most</h3><ul class="rsm">${up.map(r => mini(r, pt(r))).join("") || `<li class="mut">None yet</li>`}</ul></section><section><h3>Hurt it most</h3><ul class="rsm">${dn.map(r => mini(r, pt(r))).join("") || `<li class="mut">None yet</li>`}</ul></section></div><p class="mut">Points your fund gained or lost in the first session after each filing. Your weight times the move of the share.</p>
    ${D.ahead.some(a => a.w) ? `<h3>Who reports next</h3><ul class="rsm nx">${D.ahead.filter(a => a.w).slice(0, 4).map(a => `<li><span>${esc(a.name)}<small>${a.want ? `Brokers look for sales of ${cr(a.want.s)}${none(a.want.g) ? "" : `, ${sg(a.want.g, 0)}%`}` : "No estimate for the quarter on file"}</small></span><b>${a.sure ? "" : "about "}${esc(a.on)}</b></li>`).join("")}</ul>` : ""}`;
}
function show(i) {
  const d = $("#respop"); at = i; const r = L[i];
  $("h2", d).textContent = r ? r.name : `Results season, ${D0.season} quarter`;
  $(".meta", d).textContent = r ? `${r.q} quarter${r.on ? `, filed ${r.on}` : ""}` : D0.name;
  $(".db", d).innerHTML = r ? card(r) : front(D0); $(".db", d).scrollTop = 0;
  $("[data-n]", d).textContent = r ? `${i + 1} of ${L.length}` : `${L.length} of your companies`;
  $("[data-step='-1']", d).disabled = i < 0; $("[data-step='1']", d).disabled = i >= L.length - 1; $("[data-step='1']", d).textContent = r ? "Next company" : "Go through them one by one"; $("[data-step='-1']", d).textContent = i === 0 ? "Summary" : "Previous";
}
function build() {
  const d = document.createElement("dialog"); d.id = "respop"; d.setAttribute("aria-labelledby", "respop-h");
  d.innerHTML = `<div class="dh"><div><h2 id="respop-h" tabindex="-1"></h2><p class="meta"></p></div><button class="x" type="button" data-x aria-label="Close"><svg class="i" aria-hidden="true"><use href="#x"/></svg></button></div><div class="db" aria-live="polite"></div><div class="rsn"><button type="button" class="act" data-step="-1"></button><span data-n class="mut"></span><a href="#/results" class="link">All results</a><button type="button" class="act main" data-step="1"></button></div>`;
  d.addEventListener("click", e => {
    if (e.target === d || e.target.closest("[data-x],a")) return d.close();
    const s = e.target.closest("[data-step]"), g = e.target.closest("[data-go]");
    if (s) show(at + +s.dataset.step); if (g) show(L.findIndex(r => r.isin === g.dataset.go));
  });
  d.addEventListener("keydown", e => { const k = {ArrowRight: 1, ArrowLeft: -1}[e.key]; if (k && at + k >= -1 && at + k < L.length) show(at + k); });
  d.addEventListener("close", () => put("res.seen", {...S("res.seen", {}), [F0]: D0.last}));
  document.body.append(d); return d;
}
const open = (D, f, i) => { $("#respeek")?.remove(); D0 = D; F0 = f; L = [...held(D)].sort((a, b) => b.w - a.w); const d = $("#respop") || build(), n = i ? L.findIndex(r => r.isin === i) : -1; if (i && n < 0) L = [D.rows.find(r => r.isin === i)]; show(i ? Math.max(0, n) : -1); d.open || d.showModal(); $("h2", d).focus(); };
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
