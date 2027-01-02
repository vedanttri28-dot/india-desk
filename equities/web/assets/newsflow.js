/* News flow, live: VIEW.flow = every headline the papers' feeds hold now and the filings of the fund's own companies. Figures come from macro.flow. */
"use strict";
{
const {esc, none, num, FILE, chips, box, empty, asked, ask, S, put, VIEW} = INS;
let timer = 0;
const clock = at => (at || "").slice(11, 16), tg = (t, v) => `<span class="${v > 0 ? "good" : v < 0 ? "bad" : ""}">${esc(t)}${v > 0 ? " up" : v < 0 ? " down" : ""}</span>`;
const held = c => c[2] ? `You ${num(c[2], 2)}%` : c[3] ? `Benchmark ${num(c[3], 2)}%` : "";
VIEW.flow = {
  load: o => ask("f_flow", {f: o.f}),
  html(D, o) {
    if (!D.found) return `${asked(D, o)}${empty("Choose a fund first.")}`;
    const c = {mine: D.rows.filter(r => r.mine), cat: D.rows.filter(r => r.cat), all: D.rows, filed: D.filed.map(r => ({text: r.text, url: r.url, source: r.kind === "Filing" ? "Filed with the NSE" : r.src, at: r.at, on: r.on, about: [], co: [[r.isin, r.symbol, r.w, 0]]}))};
    const k = S("nf.k", "") || (c.mine.length > 4 ? "mine" : c.cat.length > 4 ? "cat" : "all"), q = S("nf.q", "").trim().toLowerCase(), n = +S("nf.n", 60) || 60;
    const R = c[k].filter(r => !q || `${r.text} ${r.source} ${r.co.map(x => x[1]).join(" ")}`.toLowerCase().includes(q));
    let day = "";
    const row = r => `${r.on !== day ? (day = r.on, `<li class="nfd"><h3>${esc(r.on)}</h3></li>`) : ""}<li><time>${esc(clock(r.at))}</time><div>${r.url ? `<a class="nfh" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(r.text)}</a>` : `<span class="nfh">${esc(r.text)}</span>`}<div class="tags">${r.co.map(x => `<a class="chip" href="${FILE(x[0])}">${esc(x[1])}${held(x) ? ` <small>${held(x)}</small>` : ""}</a>`).join("")}${r.about.map(a => tg(...a)).join("")}<span>${esc(r.source || "")}</span></div></div></li>`;
    return `${asked(D, o)}<div class="nfb">${chips("nf.k", [["mine", "Companies you hold", c.mine.length], ["cat", "Your category", c.cat.length], ["all", "Every headline", c.all.length], ["filed", "Filings and trades in what you hold", c.filed.length]], k)}<input type="search" class="mini" data-ch="q" placeholder="Search these headlines" aria-label="Search these headlines" value="${esc(S("nf.q", ""))}"></div>
      <ul class="news nf">${R.slice(0, n).map(row).join("")}</ul>${R.length ? "" : empty(q ? "No headline has those words." : "Nothing here in the last week. Try every headline.")}${R.length > n ? `<button type="button" class="act" data-act="more">Show ${Math.min(100, R.length - n)} more of ${R.length - n}</button>` : ""}
      <p class="src">Headlines of the last ${D.days} days from the papers' own feeds${D.to ? `, the newest at ${esc(clock(D.to))} on ${esc(D.rows[0].on)}` : ""}. ${D.late ? `${D.late} papers are still answering and will show at the next reading. ` : ""}A headline is matched to a company by its name, so one that does not name it is missed.</p>`;
  },
  act: {more: (b, B) => { put("nf.n", (+S("nf.n", 60) || 60) + 100); B.draw(); }, q: (b, B) => { put("nf.q", b.value); put("nf.n", 60); B.draw(); }},
  run(el, D, o, B) {
    clearInterval(timer);
    timer = setInterval(async () => { if (B.dead || !el.isConnected) return clearInterval(timer); if (document.hidden || el.contains(document.activeElement) && document.activeElement.type === "search") return; try { const x = await this.load(B.o); if (!B.dead && x.found) { B.d = x; B.draw(); } } catch { /* the headlines on screen stay */ } }, 60500);
  },
};
}
