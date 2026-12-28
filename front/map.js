// The front page's picture: money between stocks (left) and fund houses (right). Gold is a purchase and runs to the stock; blue is a sale and runs back to the house.
// Every width is to scale. Picking a stock or a house redraws the picture around it.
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
  const $ = q => root.querySelector(q), stage = $(".stage"), cv = $("canvas"), g = cv.getContext("2d"), still = matchMedia("(prefers-reduced-motion:reduce)");
  let pick = null, links = [], nodes = [], was = new Map(), t0 = 0, hot = null, raf = 0, seen = true, W = 0, H = 0, X0 = 0, X1 = 0;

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
    const r = Math.min(devicePixelRatio || 1, 2); cv.width = W * r; cv.height = H * r; g.setTransform(r, 0, 0, r, 0, 0);
    const lab = W < 700 ? W * .31 : Math.min(300, W * .235); X0 = lab + 14; X1 = W - lab - 14;
    if (move) was = new Map(links.map(l => [l.k, l])); else was = new Map();
    const T = choose(), L = big(sum(T, 1), 99), R = big(sum(T, 0), 99), all = L.reduce((a, o) => a + o.in + o.out, 0) || 1;
    const slot = Math.min(...[L, R].map(N => H / N.length)), gap = Math.min(14, slot * .3), k = Math.min(...[L, R].map(N => (H - gap * N.length) / all));
    // small nodes still need room for their name, so the spare height is shared out and the ribbons stay to scale
    const place = N => { const need = N.map(o => Math.max((o.in + o.out) * k * .72, 27)), spare = Math.max(0, H - need.reduce((a, b) => a + b, 0)) / N.length; let y = 0;
      N.forEach((o, i) => { o.h = (o.in + o.out) * k * .72; o.y = y + spare / 2 + need[i] / 2; o.at = o.y - o.h / 2; y += need[i] + spare; }); return new Map(N.map(o => [o.i, o])); };
    const PL = place(L), PR = place(R);
    links = T.map(t => ({k: t[0] + "|" + t[1], h: t[0], s: t[1], v: t[2], w: Math.abs(t[2]) * k * .72}));
    [...links].sort((a, b) => PR.get(a.h).y - PR.get(b.h).y).forEach(l => { const o = PL.get(l.s); l.a = o.at + l.w / 2; o.at += l.w; });
    [...links].sort((a, b) => PL.get(a.s).y - PL.get(b.s).y).forEach(l => { const o = PR.get(l.h); l.b = o.at + l.w / 2; o.at += l.w; });
    const top = Math.max(1, ...links.map(l => l.w));
    links.forEach(l => { const n = Math.max(1, Math.round(1 + 11 * l.w / top)); l.p = Array.from({length: n}, (_, i) => [(i + Math.random() * .8) / n, (Math.random() - .5) * .8, .7 + Math.random() * .6]); });
    links.sort((a, b) => b.w - a.w);
    nodes.forEach(n => n.remove()); nodes = [];
    for (const [N, side, css, names] of [[L, 1, "l", D.stocks], [R, 0, "r", D.houses]]) for (const o of N) {
      const b = el("button", "n " + css), v = pick && pick.side !== side ? o.in - o.out : net[side].get(o.i), i = el("i", v < 0 ? "o" : "", (v < 0 ? "−" : "+") + cr(v));
      b.append(...(side ? [i, el("span", "", names[o.i][1])] : [el("span", "", names[o.i][1]), i]));
      if (W < 700 && side) b.append(i);
      b.style.top = o.y + "px"; b.style.setProperty("--w", lab + "px"); b.o = o; b.side = side;
      b.setAttribute("aria-label", `${names[o.i][1]}, net ${v < 0 ? "sold" : "bought"} ${cr(v)}`);
      b.onclick = () => show(pick && pick.side === side && pick.i === o.i ? null : {side, i: o.i});
      b.onpointerenter = b.onfocus = () => heat({side, i: o.i}); b.onpointerleave = b.onblur = () => heat(null);
      stage.append(b); nodes.push(b);
    }
    t0 = performance.now(); wake();
  }
  function heat(h) {
    hot = h;
    const near = h && new Set(links.filter(l => (h.side ? l.s : l.h) === h.i).map(l => h.side ? l.h : l.s));
    nodes.forEach(n => n.classList.toggle("dim", !!h && !(n.side === h.side ? n.o.i === h.i : near.has(n.o.i)))); wake();
  }

  const ease = t => 1 - (1 - t) ** 3, at = (a, b, t) => { const u = 1 - t, m = t * t * (3 - 2 * t); return [X0 + (X1 - X0) * (1.5 * u * u * t + 1.5 * u * t * t + t * t * t), a + (b - a) * m]; };
  const ground = document.createElement("canvas"), q = ground.getContext("2d");       // the ribbons, painted once and reused until something changes
  let painted = "", last = 0, slow = 25, lazy = false;
  function ribbons(e) {
    const mid = (X0 + X1) / 2;
    q.clearRect(0, 0, W, H); q.globalCompositeOperation = "lighter";
    for (const l of links) {
      const o = was.get(l.k), a = o ? o.a + (l.a - o.a) * e : l.a, b = o ? o.b + (l.b - o.b) * e : l.b, w = Math.max(o ? o.w + (l.w - o.w) * e : l.w * e, .8), on = lit(l), col = l.v > 0 ? "245,189,79" : "127,176,255";
      // brightest where the money arrives
      const G = q.createLinearGradient(X0, 0, X1, 0), hi = on ? (hot ? .75 : .5) : .05, lo = on ? (hot ? .3 : .13) : .03;
      G.addColorStop(0, `rgba(${col},${l.v > 0 ? hi : lo})`); G.addColorStop(1, `rgba(${col},${l.v > 0 ? lo : hi})`);
      q.beginPath(); q.moveTo(X0, a); q.bezierCurveTo(mid, a, mid, b, X1, b); q.lineWidth = w; q.strokeStyle = G; q.stroke();
    }
  }
  const lit = l => !hot || (hot.side ? l.s : l.h) === hot.i, TAIL = [[0, .012, 1], [.012, .026, .55], [.026, .044, .22]];
  function draw(now) {
    raf = 0;
    if (now - last < 24 && now - t0 > 900) return wake();                            // 40 pictures a second are enough, and halve the work on a fast screen
    if (now - t0 > 1500 && now - last < 1000) { slow = slow * .95 + (now - last) * .05; if (slow > 70) lazy = true; }   // a weak device keeps the picture and drops the movement
    last = now;
    const calm = still.matches || lazy, e = calm ? 1 : ease(Math.min(1, (now - t0) / 900)), look = e < 1 ? "" : [t0, hot?.side, hot?.i].join();
    if (!look || look !== painted) {
      if (ground.width !== cv.width || ground.height !== cv.height) { ground.width = cv.width; ground.height = cv.height; }
      q.setTransform(cv.width / W, 0, 0, cv.height / H, 0, 0); ribbons(e); painted = look;
    }
    g.globalAlpha = 1; g.clearRect(0, 0, W, H); g.drawImage(ground, 0, 0, W, H);
    if (calm) return;
    // each streak is money on its way: a bright head with a fading tail. All pieces of one brightness are drawn together.
    g.lineCap = "round";
    for (const buy of [true, false]) for (const [f, to, al] of TAIL) {
      g.strokeStyle = buy ? "#ffe0a0" : "#c4dcff"; g.globalAlpha = al * e; g.lineWidth = (W < 700 ? 1.8 : 2.6) * (.5 + al / 2); g.beginPath();
      for (const l of links) if (l.v > 0 === buy && lit(l)) for (const p of l.p) {
        const t = .05 + (p[0] + now * .00013 * p[2]) % 1 * .95, u = t - f, z = t - to, off = p[1] * l.w * .8, [x, y] = at(l.a, l.b, buy ? 1 - u : u), [x2, y2] = at(l.a, l.b, buy ? 1 - z : z);
        g.moveTo(x, y + off); g.lineTo(x2, y2 + off);
      }
      g.stroke();
    }
    wake();
  }
  function wake() { if (!raf && seen && !document.hidden) raf = requestAnimationFrame(draw); }

  function words() {
    const h1 = $("h1"), sub = $(".sub"), acts = $(".acts"); acts.replaceChildren(); sub.replaceChildren();
    const key = () => sub.append(el("span", "key"), "bought", el("span", "key o"), "sold. ");
    const act = (label, what, main) => { const b = el("button", main ? "main" : "", label); b.onclick = () => what(); acts.append(b); };
    if (!pick) {
      const [o] = sum(D.trades, 1).sort((a, b) => b.in - b.out - a.in + a.out);
      h1.textContent = `Fund houses put a net ${cr(o.in - o.out)} into ${D.stocks[o.i][1]}`;
      key(); sub.append(`Active funds, between their last two portfolios (latest ${month(D.month)}). Pick any name to follow its money.`);
      return;
    }
    const T = D.trades.filter(t => t[pick.side] === pick.i), up = T.filter(t => t[2] > 0), dn = T.filter(t => t[2] < 0), tot = L => cr(L.reduce((a, t) => a + t[2], 0));
    if (pick.side) {
      const [isin, name] = D.stocks[pick.i];
      h1.textContent = T.length ? `${few(up.length, "house")} bought ${name}, ${dn.length} sold` : `No house traded ${name}`;
      key(); sub.append(T.length ? `${tot(up)} bought and ${tot(dn)} sold between the last two portfolios.` : "No trade above ₹5 cr between the last two portfolios.");
      act("See who to call", () => root.go({to: "sales", stock: isin}), true); act("Read the research", () => root.go({to: "equities", stock: isin}), true);
    } else {
      const [k, name, since] = D.houses[pick.i];
      h1.textContent = T.length ? `${name} bought ${few(up.length, "stock")} and sold ${dn.length}` : `${name} has no trades to show yet`;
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

  words();
  const size = new ResizeObserver(() => { if (stage.clientWidth !== W || stage.clientHeight !== H) layout(false); }); size.observe(stage);
  const eye = new IntersectionObserver(([x]) => { seen = x.isIntersecting; wake(); }); eye.observe(stage);
  document.addEventListener("visibilitychange", wake);
  return root.stop = () => { cancelAnimationFrame(raf); raf = 0; size.disconnect(); eye.disconnect(); document.removeEventListener("visibilitychange", wake); root.ready = false; };
}
