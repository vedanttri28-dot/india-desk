// The front page: money between stocks (left) and fund houses (right). Green is a purchase and runs to the stock; red is a sale and runs back to the house.
// Every width is to scale. Picking a stock or a house redraws the picture around it. static/scene.js draws it in 3D; without a graphics card it is drawn flat, once.
const el = (t, c, s) => { const e = document.createElement(t); if (c) e.className = c; if (s != null) e.textContent = s; return e; };
const cr = v => "₹" + Math.abs(Math.round(v)).toLocaleString("en-IN") + " cr";
const month = m => new Date(m + "-15").toLocaleDateString("en-IN", {month: "short", year: "numeric"}).replace("Sept", "Sep");
const before = m => { const d = new Date(m + "-15"); d.setMonth(d.getMonth() - 1); return d.toISOString().slice(0, 7); };
const EACH = 12;                                                   // trades drawn when a name is picked
const few = (n, w) => n + " " + w + (n === 1 ? "" : "s");

export default function (c) {
  const root = c.parentElement.querySelector(".pg");
  root.go = v => c.setTriggerValue("go", v);
  if (root.ready) return root.stop;
  root.ready = true;
  const D = c.data, sums = D.sums, net = [0, 1].map(s => ({get: i => sums[s][i][4]}));      // the same sums as What changed in Sales, small trades included
  const $ = q => root.querySelector(q), stage = $(".stage"), calm = matchMedia("(prefers-reduced-motion:reduce)").matches;
  const wide = !D.inside && innerWidth > 760, NAMES = wide ? 14 : 8, LINES = wide ? 90 : 40;      // names on each side, ribbons drawn at once
  let pick = null, links = [], nodes = [], hot = null, W = 0, H = 0, X0 = 0, X1 = 0, S = null, cv = null, over = false, asked = false;

  const sum = (T, k) => { const m = new Map(); for (const t of T) { const o = m.get(t[k]) || {i: t[k], in: 0, out: 0}; t[2] > 0 ? o.in += t[2] : o.out -= t[2]; m.set(t[k], o); } return [...m.values()]; };
  const big = (L, n) => L.sort((a, b) => b.in + b.out - a.in - a.out).slice(0, n);

  function choose() {
    let T = D.trades;
    if (pick) return T.filter(t => t[pick.side] === pick.i).sort((a, b) => Math.abs(b[2]) - Math.abs(a[2])).slice(0, EACH);
    const top = s => new Set(sums[s].map((v, i) => [v[0] + v[1], i]).sort((a, b) => b[0] - a[0]).slice(0, NAMES).map(v => v[1])), hs = top(0), ss = top(1);
    return T.filter(t => hs.has(t[0]) && ss.has(t[1])).sort((a, b) => Math.abs(b[2]) - Math.abs(a[2])).slice(0, LINES);
  }
  const name = (side, i) => (side ? D.stocks : D.houses)[i][1];
  function row(side, i, v, max) {                                   // a phone gets a ranked list instead of ribbons
    const b = el("button", "row"), n = el("i", v < 0 ? "o" : "", (v < 0 ? "−" : "+") + cr(v)), bar = el("u", v < 0 ? "o" : ""); bar.style.width = Math.max(1.5, 100 * Math.abs(v) / max) + "%";
    b.append(el("span", "", name(side, i)), n, bar); b.setAttribute("aria-label", `${name(side, i)}, net ${v < 0 ? "sold" : "bought"} ${cr(v)}`); b.onclick = () => show({side, i}); return b;
  }
  function ranked(T) {
    links = []; nodes.forEach(n => n.remove()); nodes = []; stage.replaceChildren();
    for (const side of pick ? [1 - pick.side] : [1, 0]) {
      const L = [...new Set(T.map(t => t[side]))].map(i => [i, pick ? T.find(t => t[side] === i)[2] : net[side].get(i)]).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])), max = Math.abs(L[0]?.[1] || 1);
      if (L.length) stage.append(el("h2", "", side ? "Stocks" : "Fund houses"), ...L.map(([i, v]) => row(side, i, v, max)));
    }
  }
  function rest() {                                                 // what the picture leaves out, drawn as one band, and every trade of a picked name
    const box = $(".rest"), drawn = choose().reduce((a, t) => a + Math.abs(t[2]), 0), b = box.querySelector("button"), all = $(".all"); all.hidden = true; all.replaceChildren();
    const s = pick && sums[pick.side][pick.i], whole = pick ? s[0] + s[1] : D.moved, n = pick ? D.trades.filter(t => t[pick.side] === pick.i).length : 0;
    box.hidden = !whole; if (!whole) return;
    const part = Math.min(100, Math.round(100 * drawn / whole)); box.querySelector("i").style.width = part + "%";
    box.querySelector("p").textContent = pick ? (part > 99 ? "Every trade is drawn." : `Drawn: the ${Math.min(EACH, n)} largest trades, ${part}% of what was bought and sold.`) : `Drawn: the ${LINES} largest trades between these names, ${part}% of the ₹${(whole / 1e5).toFixed(2)} lakh crore bought and sold. Pick a name for all of its trades.`;
    b.hidden = !pick || n <= EACH; b.textContent = `List all ${n} trades`; b.setAttribute("aria-expanded", "false");
    b.onclick = () => { all.hidden = !all.hidden; b.setAttribute("aria-expanded", !all.hidden); b.textContent = all.hidden ? `List all ${n} trades` : "Close the list"; if (all.childElementCount) return;
      const T = D.trades.filter(t => t[pick.side] === pick.i).sort((a, b) => Math.abs(b[2]) - Math.abs(a[2])), o = 1 - pick.side, max = Math.abs(T[0][2]), small = s[2] + s[3] - n;
      all.append(...T.map(t => row(o, t[o], t[2], max))); if (small > 0) all.append(el("p", "", `And ${few(small, "trade")} under ₹5 cr, counted in the totals.`)); };
  }

  function layout(move) {
    W = stage.clientWidth; H = stage.clientHeight; if (!W) return;
    const phone = innerWidth <= 760; root.classList.toggle("phone", phone); if (phone) { S?.awake(false); return ranked(choose()); }
    if (stage.querySelector(".row")) { stage.replaceChildren(); H = stage.clientHeight; S?.awake(true); } if (!H) return;
    const need = pick ? Math.max(300, 30 * choose().length) : wide ? 32 * NAMES : 300; if (H < need || parseInt(stage.style.minHeight) > need) { stage.style.minHeight = need + "px"; H = stage.clientHeight; }
    if (!asked) depth();
    const lab = W < 700 ? W * .31 : Math.min(300, W * .235); X0 = lab + 14; X1 = W - lab - 14;
    const was = new Map(move ? links.map(l => [l.k, l]) : []);
    const T = choose(), L = big(sum(T, 1), 99), R = big(sum(T, 0), 99), all = L.reduce((a, o) => a + o.in + o.out, 0) || 1;
    const slot = Math.min(...[L, R].map(N => H / N.length)), gap = Math.min(14, slot * .3), k = Math.min(...[L, R].map(N => (H - gap * N.length) / all));
    // small nodes still need room for their name, so the spare height is shared out and the ribbons stay to scale
    const place = N => { const need = N.map(o => Math.max((o.in + o.out) * k * .72, 27)), spare = Math.max(0, H - need.reduce((a, b) => a + b, 0)) / N.length; let y = 0;
      N.forEach((o, i) => { o.h = (o.in + o.out) * k * .72; o.y = y + spare / 2 + need[i] / 2; o.at = o.y - o.h / 2; y += need[i] + spare; }); return new Map(N.map(o => [o.i, o])); };
    const posL = place(L), posR = place(R);
    links = T.map(t => ({k: t[0] + "|" + t[1], h: t[0], s: t[1], v: t[2], w: Math.abs(t[2]) * k * .72}));
    [...links].sort((a, b) => posR.get(a.h).y - posR.get(b.h).y).forEach(l => { const o = posL.get(l.s); l.a = o.at + l.w / 2; o.at += l.w; });
    [...links].sort((a, b) => posL.get(a.s).y - posL.get(b.s).y).forEach(l => { const o = posR.get(l.h); l.b = o.at + l.w / 2; o.at += l.w; });
    links.sort((a, b) => b.w - a.w).forEach(l => { l.from = was.get(l.k); l.r = (l.h * 61 + l.s * 37) % 101 / 101; if (l.from) l.from.from = null; });
    nodes.forEach(n => n.remove()); nodes = [];
    for (const [N, side, css, names] of [[L, 1, "l", D.stocks], [R, 0, "r", D.houses]]) for (const o of N) {
      const b = el("button", "n " + css), v = pick && pick.side !== side ? o.in - o.out : net[side].get(o.i), i = el("i", v < 0 ? "o" : "", (v < 0 ? "−" : "+") + cr(v));
      b.append(...(side ? [i, el("span", "", names[o.i][1])] : [el("span", "", names[o.i][1]), i]));
      if (W < 700 && side) b.append(i);
      b.style.setProperty("--w", lab + "px"); b.o = o; b.side = side;
      b.setAttribute("aria-label", `${names[o.i][1]}, net ${v < 0 ? "sold" : "bought"} ${cr(v)}`);
      b.onclick = () => show(pick && pick.side === side && pick.i === o.i ? null : {side, i: o.i});
      b.onpointerenter = b.onfocus = () => heat({side, i: o.i}); b.onpointerleave = b.onblur = () => heat(null);
      stage.append(b); nodes.push(b);
    }
    paint3();
  }
  function heat(h) {
    hot = h;
    const near = h && new Set(links.filter(l => (h.side ? l.s : l.h) === h.i).map(l => h.side ? l.h : l.s));
    nodes.forEach(n => n.classList.toggle("dim", !!h && !(n.side === h.side ? n.o.i === h.i : near.has(n.o.i))));
    S?.light(links.map(l => +(!h || (h.side ? l.s : l.h) === h.i)));
  }

  // the picture covers the whole page, behind the words; the names are ordinary buttons laid over the ends of the ribbons
  function put(at) {
    for (const n of nodes) { const x = n.side ? X0 : X1, y = n.o.y + stage.offsetTop, [px, py] = at ? at(x + stage.offsetLeft, y) : [x + stage.offsetLeft, y]; n.style.transform = `translate(${(px - x - stage.offsetLeft).toFixed(1)}px,${(py - stage.offsetTop).toFixed(1)}px) translateY(-50%)`; }
  }
  function paint3() {
    put(S && S.at);
    const top = stage.offsetTop, left = stage.offsetLeft;
    if (S) { S.size(root.clientWidth, root.clientHeight); S.set(links.map(l => (l.d = {a: l.a + top, b: l.b + top, w: Math.max(l.w, 1.2), v: l.v, r: l.r, from: l.from?.d})), X0 + left, X1 + left, calm); }
    else if (cv) flat(top, left);
  }
  function flat(top, left) {
    const r = Math.min(devicePixelRatio || 1, 2), g = cv.getContext("2d"), a0 = X0 + left, a1 = X1 + left, m = (a0 + a1) / 2; cv.width = root.clientWidth * r; cv.height = root.clientHeight * r; g.scale(r, r);
    for (const l of links) { const G = g.createLinearGradient(a0, 0, a1, 0), c = l.v > 0 ? ["#8fc3a8", "#3f9268", "#8fc3a8"] : ["#dba49f", "#bd5750", "#dba49f"]; c.forEach((x, i) => G.addColorStop(i / 2, x)); g.beginPath(); g.moveTo(a0, l.a + top); g.bezierCurveTo(m, l.a + top, m, l.b + top, a1, l.b + top); g.lineWidth = Math.max(l.w, 1); g.strokeStyle = G; g.globalAlpha = .8; g.stroke(); }
  }
  async function depth() {                                         // after the words are up, so nobody waits for it
    asked = true; let made = null; const a = $("canvas");
    try {
      // fetched as text: Streamlit serves its static files with a type a browser will not run as a script
      const r = await fetch(new URL("app/static/scene.js", document.baseURI)); if (!r.ok) throw r.status;
      const u = URL.createObjectURL(new Blob([await r.text()], {type: "text/javascript"})); made = await (await import(u)).make(a, () => { const b = a.cloneNode(); a.replaceWith(b); S?.stop(); S = null; cv = b; b.classList.add("on"); paint3(); }); URL.revokeObjectURL(u);
    } catch (e) { console.info("flat picture:", String(e).slice(0, 120)); }
    if (over) return made?.stop();
    if (made) { S = made; cv = a; S.each(() => put(S.at)); a.addEventListener("webglcontextlost", () => { const b = a.cloneNode(); a.replaceWith(b); S.stop(); S = null; cv = b; b.classList.add("on"); paint3(); }); }
    else { cv = a.cloneNode(); a.replaceWith(cv); }
    if (W) paint3(); cv.classList.add("on");
  }

  const when = `${month(before(D.month))} to ${month(D.month)} portfolios of ${D.houses.length} houses: mutual funds, insurers and pension funds, active funds only`;
  $(".when").textContent = when;
  function words() {
    const h1 = $(".hd"), sub = $(".sub"), acts = $(".acts"), back = $(".back"); acts.replaceChildren(); sub.replaceChildren(); back.hidden = !pick;
    const act = (label, what, main) => { const b = el("button", main ? "main" : "", label); b.onclick = () => what(); acts.append(b); };
    if (!pick) {
      const o = sums[1].reduce((a, v, i) => v[4] > sums[1][a][4] ? i : a, 0);
      h1.replaceChildren("Fund houses put a net ", el("b", "buy", cr(net[1].get(o))), " into ", el("b", "buy", D.stocks[o][1]));
      sub.append("Pick a name to follow its money.");
      return;
    }
    back.textContent = pick.side ? "Back to all stocks" : "Back to all houses"; back.onclick = () => show(null);
    const [up, dn, nu, nd, n] = sums[pick.side][pick.i], any = nu + nd, tail = [": net ", el("b", n < 0 ? "sell" : "buy", `${cr(n)} ${n < 0 ? "sold" : "bought"}`)];
    if (pick.side) {
      const [isin, title] = D.stocks[pick.i];
      any ? h1.replaceChildren(`${few(nu, "house")} bought ${title}, ${nd} sold`, ...tail) : h1.replaceChildren(`No house traded ${title}`);
      sub.append(any ? `${cr(up)} bought and ${cr(dn)} sold in all.` : "No trade between the last two portfolios.");
      act("See who to call", () => root.go({to: "sales", stock: isin}), true); if (!D.inside) act("Read the research", () => root.go({to: "equities", stock: isin}), true);
    } else {
      const [k, title, since] = D.houses[pick.i];
      any ? h1.replaceChildren(`${title} bought ${few(nu, "stock")} and sold ${nd}`, ...tail) : h1.replaceChildren(`${title} has no trades to show yet`);
      sub.append(any ? `${cr(up)} bought and ${cr(dn)} sold` + (since ? `. A month was not published, so some of this goes back to ${month(since)}.` : ` between its last two portfolios.`) : "It needs two published portfolios in a row.");
      act(D.inside ? "Open this house" : "Open this house in Sales", () => root.go({to: "sales", house: k}), true);
    }
    act("Show the whole market", () => show(null));
  }
  function show(p) { pick = p; hot = null; words(); layout(true); rest(); if (p && innerWidth <= 760) $(".say").scrollIntoView({block: "start", behavior: calm ? "auto" : "smooth"}); }

  // below the picture: every house and every stock that was traded, a page at a time. Picking one draws it above
  const book = c.parentElement.querySelector(".book");
  if (book) {
    const count = [D.houses.length, D.stocks.length], ORDER = [["Most traded", v => v[0] + v[1]], ["Most bought", v => v[4]], ["Most sold", v => -v[4]]]; let by = 0; const open = [20, 20];
    const words_ = `All ${count[0]} fund houses and ${count[1].toLocaleString("en-IN")} stocks`, more = $(".more"); more.textContent = `See all ${count[0]} fund houses and ${count[1].toLocaleString("en-IN")} stocks`;
    more.onclick = () => book.scrollIntoView({behavior: calm ? "auto" : "smooth"});
    book.querySelector(".bt").textContent = words_; book.querySelector(".bh p").textContent = `What each bought and sold, ${when}. Pick one to draw its trades.`;
    const list = side => {
      const f = ORDER[by][1], V = sums[side], L = V.map((v, i) => i).filter(i => by ? f(V[i]) > 0 : true).sort((a, b) => f(V[b]) - f(V[a])), max = Math.max(...V.map(v => Math.max(v[0], v[1])), 1), box = book.querySelector(".cols").children[side];
      const head = el("div", "bk head"); head.append(el("span", "", side ? "Stock" : "Fund house"), el("i", "", "Bought"), el("i", "", "Sold"), el("i", "", "Net, ₹ cr"));
      const num = v => Math.abs(v).toLocaleString("en-IN"), rows = L.slice(0, open[side]).map(i => {
        const [up, dn, , , n] = V[i], b = el("button", "bk"), bar = el("u"), g = el("s"), r = el("s", "o"); g.style.width = 50 * up / max + "%"; r.style.width = 50 * dn / max + "%"; bar.append(r, g);
        b.append(el("span", "", name(side, i)), el("i", "", num(up)), el("i", "", num(dn)), el("i", n < 0 ? "o" : n > 0 ? "g" : "", (n < 0 ? "−" : n > 0 ? "+" : "") + num(n)), bar);
        b.setAttribute("aria-label", `${name(side, i)}, bought ${cr(up)}, sold ${cr(dn)}, net ${n < 0 ? "sold" : "bought"} ${cr(n)}`);
        b.onclick = () => { show({side, i}); if (innerWidth > 760) root.scrollIntoView({behavior: calm ? "auto" : "smooth"}); }; return b; });
      box.replaceChildren(head, ...rows);
      const left = L.length - open[side]; if (left > 0) { const b = el("button", "next", left > 50 ? `Show 50 more of ${L.length.toLocaleString("en-IN")}` : `Show the other ${left}`); b.onclick = () => { const at = open[side]; open[side] += 50; list(side); box.children[at + 1]?.focus({preventScroll: true}); }; box.append(b); }
    };
    const sort = book.querySelector(".sort"); ORDER.forEach(([t], k) => { const b = el("button", "", t); b.setAttribute("aria-pressed", !k); b.onclick = () => { by = k; open.fill(20); [...sort.children].forEach((x, j) => x.setAttribute("aria-pressed", j === k)); list(0); list(1); }; sort.append(b); });
    list(0); list(1);
  }

  // search
  const box = $("input"), list = $(".hits"), all = [...D.houses.map((h, i) => ({side: 0, i, n: h[1], q: h[1].toLowerCase()})), ...D.stocks.map((s, i) => ({side: 1, i, n: s[1], q: (s[1] + " " + s[2]).toLowerCase()}))];
  let cur = 0, hits = [];
  function look() {
    const q = box.value.trim().toLowerCase(), rank = a => a.q.startsWith(q) ? 0 : a.q.includes(" " + q) ? 1 : 2;
    hits = q ? all.filter(a => a.q.includes(q)).sort((a, b) => rank(a) - rank(b)).slice(0, 7) : []; cur = 0; paint();
  }
  function paint() {
    list.replaceChildren(...hits.map((a, i) => { const li = el("li"); li.id = "hit" + i; li.setAttribute("role", "option"); li.setAttribute("aria-selected", i === cur); li.append(el("span", "", a.n), el("small", "", a.side ? "Stock" : "Fund house"));
      li.onpointerdown = e => { e.preventDefault(); take(a); }; return li; }));
    if (box.value.trim() && !hits.length) list.append(el("li", "", "No stock or house by that name"));
    box.setAttribute("aria-expanded", !!hits.length); hits.length ? box.setAttribute("aria-activedescendant", "hit" + cur) : box.removeAttribute("aria-activedescendant");
  }
  function take(a) { box.value = ""; look(); box.blur(); show({side: a.side, i: a.i}); }
  box.oninput = look; box.onblur = () => list.replaceChildren(); box.onfocus = look;
  box.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter" && hits[cur]) take(hits[cur]); else if (e.key === "Escape") { box.value = ""; look(); } else if (/^Arrow(Up|Down)$/.test(e.key) && hits.length) { e.preventDefault(); cur = (cur + (e.key === "ArrowDown" ? 1 : hits.length - 1)) % hits.length; paint(); } };
  root.querySelectorAll(".door").forEach(b => b.onclick = () => root.go({to: b.dataset.to}));
  const tilt = e => { if (calm || e.pointerType !== "mouse") return; root.style.setProperty("--lx", (e.clientX / innerWidth * 100).toFixed(1) + "%"); S?.lean((e.clientX / innerWidth - .5) * .16, (e.clientY / innerHeight - .5) * .09); };
  root.addEventListener("pointermove", tilt, {passive: true});

  words(); rest();
  const size = new ResizeObserver(() => { if (stage.clientWidth !== W || !root.classList.contains("phone") && stage.clientHeight !== H) layout(false); else if (root.clientHeight !== tall && !root.classList.contains("phone")) paint3(); tall = root.clientHeight; }); let tall = 0; size.observe(stage); size.observe(root);
  const eye = new IntersectionObserver(([x]) => S?.awake(x.isIntersecting && !document.hidden)), shown = () => S?.awake(!document.hidden); eye.observe(stage);
  document.addEventListener("visibilitychange", shown);
  return root.stop = () => { over = true; S?.stop(); S = null; size.disconnect(); eye.disconnect(); document.removeEventListener("visibilitychange", shown); root.removeEventListener("pointermove", tilt); root.ready = false; };
}
