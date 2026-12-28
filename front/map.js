// The front page: money between stocks (left) and fund houses (right). Green is a purchase and runs to the stock; red is a sale and runs back to the house.
// Every width is to scale. Picking a stock or a house redraws the picture around it. static/scene.js draws it in 3D; without a graphics card it is drawn flat, once.
const el = (t, c, s) => { const e = document.createElement(t); if (c) e.className = c; if (s != null) e.textContent = s; return e; };
const cr = v => "₹" + Math.abs(Math.round(v)).toLocaleString("en-IN") + " cr";
const month = m => new Date(m + "-15").toLocaleDateString("en-IN", {month: "long", year: "numeric"});
const few = (n, w) => n + " " + w + (n === 1 ? "" : "s");

export default function (c) {
  const root = c.parentElement.querySelector(".pg");
  root.go = v => c.setTriggerValue("go", v);
  if (root.ready) return root.stop;
  root.ready = true;
  const D = c.data, net = [0, 1].map(() => new Map());
  for (const t of D.trades) for (const s of [0, 1]) net[s].set(t[s], (net[s].get(t[s]) || 0) + t[2]);      // the whole market, not only what fits in the picture
  const $ = q => root.querySelector(q), stage = $(".stage"), calm = matchMedia("(prefers-reduced-motion:reduce)").matches;
  let pick = null, links = [], nodes = [], hot = null, W = 0, H = 0, X0 = 0, X1 = 0, S = null, cv = null, over = false;

  const sum = (T, k) => { const m = new Map(); for (const t of T) { const o = m.get(t[k]) || {i: t[k], in: 0, out: 0}; t[2] > 0 ? o.in += t[2] : o.out -= t[2]; m.set(t[k], o); } return [...m.values()]; };
  const big = (L, n) => L.sort((a, b) => b.in + b.out - a.in - a.out).slice(0, n);

  function choose() {
    const n = W < 700 ? 7 : Math.min(12, Math.max(7, Math.floor(H / 40)));
    let T = D.trades;
    if (pick) T = T.filter(t => t[pick.side] === pick.i);
    let hs = new Set(big(sum(T, 0), n).map(o => o.i));
    let ss = new Set(big(sum(T.filter(t => hs.has(t[0])), 1), n).map(o => o.i));
    return T.filter(t => hs.has(t[0]) && ss.has(t[1]));
  }

  function layout(move) {
    W = stage.clientWidth; H = stage.clientHeight; if (!W || !H) return;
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
    for (const l of links) { const G = g.createLinearGradient(a0, 0, a1, 0), c = l.v > 0 ? ["#1f4a36", "#4f9a75", "#2c6149"] : ["#5c2b29", "#b5605a", "#743734"]; c.forEach((x, i) => G.addColorStop(i / 2, x)); g.beginPath(); g.moveTo(a0, l.a + top); g.bezierCurveTo(m, l.a + top, m, l.b + top, a1, l.b + top); g.lineWidth = Math.max(l.w, 1); g.strokeStyle = G; g.globalAlpha = .8; g.stroke(); }
  }
  async function depth() {                                         // after the words are up, so nobody waits for it
    let made = null; const a = $("canvas");
    try {
      // fetched as text: Streamlit serves its static files with a type a browser will not run as a script
      const r = await fetch(new URL("app/static/scene.js", document.baseURI)); if (!r.ok) throw r.status;
      const u = URL.createObjectURL(new Blob([await r.text()], {type: "text/javascript"})); made = (await import(u)).make(a); URL.revokeObjectURL(u);
    } catch (e) { console.info("flat picture:", String(e).slice(0, 120)); }
    if (over) return made?.stop();
    if (made) { S = made; cv = a; S.each(() => put(S.at)); a.addEventListener("webglcontextlost", () => { const b = a.cloneNode(); a.replaceWith(b); S.stop(); S = null; cv = b; b.classList.add("on"); paint3(); }); }
    else { cv = a.cloneNode(); a.replaceWith(cv); }
    if (W) paint3(); cv.classList.add("on");
  }

  function words() {
    const h1 = $("h1"), sub = $(".sub"), acts = $(".acts"); acts.replaceChildren(); sub.replaceChildren();
    const key = () => sub.append(el("b", "", "Green is bought"), ", ", el("b", "o", "red is sold"), ". ");
    const act = (label, what, main) => { const b = el("button", main ? "main" : "", label); b.onclick = () => what(); acts.append(b); };
    if (!pick) {
      const [o] = sum(D.trades, 1).sort((a, b) => b.in - b.out - a.in + a.out);
      h1.replaceChildren("Fund houses put a net ", el("b", "buy", cr(o.in - o.out)), " into ", el("b", "buy", D.stocks[o.i][1]));
      key(); sub.append(`Active funds, between their last two portfolios (latest ${month(D.month)}). Pick a name to follow its money.`);
      return;
    }
    const T = D.trades.filter(t => t[pick.side] === pick.i), up = T.filter(t => t[2] > 0), dn = T.filter(t => t[2] < 0), tot = L => cr(L.reduce((a, t) => a + t[2], 0));
    if (pick.side) {
      const [isin, name] = D.stocks[pick.i];
      const metal = el("b", net[1].get(pick.i) < 0 ? "sell" : "buy", name);
      T.length ? h1.replaceChildren(`${few(up.length, "house")} bought `, metal, `, ${dn.length} sold`) : h1.replaceChildren("No house traded ", metal);
      key(); sub.append(T.length ? `${tot(up)} bought and ${tot(dn)} sold between the last two portfolios.` : "No trade above ₹5 cr between the last two portfolios.");
      act("See who to call", () => root.go({to: "sales", stock: isin}), true); act("Read the research", () => root.go({to: "equities", stock: isin}), true);
    } else {
      const [k, name, since] = D.houses[pick.i];
      h1.replaceChildren(el("b", net[0].get(pick.i) < 0 ? "sell" : "buy", name), T.length ? ` bought ${few(up.length, "stock")} and sold ${dn.length}` : " has no trades to show yet");
      key(); sub.append(T.length ? `${tot(up)} bought and ${tot(dn)} sold` + (since ? `. A month was not published, so some of this goes back to ${month(since)}.` : " between its last two portfolios.") : "It needs two published portfolios in a row.");
      act("Open this house in Sales", () => root.go({to: "sales", house: k}), true);
    }
    act("Show the whole market", () => show(null));
  }
  function show(p) { pick = p; hot = null; words(); layout(true); }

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

  words();
  const size = new ResizeObserver(() => { if (stage.clientWidth !== W || stage.clientHeight !== H) layout(false); }); size.observe(stage);
  const eye = new IntersectionObserver(([x]) => S?.awake(x.isIntersecting && !document.hidden)), shown = () => S?.awake(!document.hidden); eye.observe(stage);
  document.addEventListener("visibilitychange", shown); depth();
  return root.stop = () => { over = true; S?.stop(); S = null; size.disconnect(); eye.disconnect(); document.removeEventListener("visibilitychange", shown); root.removeEventListener("pointermove", tilt); root.ready = false; };
}
