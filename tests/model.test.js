// The model page held to three things: it agrees with the DCF and three statement pages when nothing is moved, its sheets balance,
// and every formula in its Excel file gives the number on the page. Usage: node model.test.js <json file with companies>
"use strict";
const fs = require("fs"), path = require("path"), vm = require("vm"), A = path.join(__dirname, "../equities/web/assets/");
const none = v => v === null || v === undefined || Number.isNaN(v), mem = {};
const num = (v, p = 1) => none(v) ? "–" : (+v).toFixed(p), stub = () => "";
global.window = global; global.document = {activeElement: null};
global.INS = {$: stub, $$: () => [], esc: x => String(x ?? ""), none, num, sg: (v, p = 1) => (v > 0 ? "+" : "") + num(v, p), tone: stub, link: (u, t) => t, FILE: {}, sh: stub, srcs: stub, more: stub, chips: stub, seg: stub, box: stub, table: stub, empty: x => x, asked: stub, ask: stub, S: (k, z) => mem[k] ?? z, put: (k, v) => { mem[k] = v; }, VIEW: {}, heat: stub};
for (const f of ["dcf.js", "forward.js", "model.js"]) vm.runInThisContext(fs.readFileSync(A + f, "utf8"), {filename: f});
const near = (a, b, what, tol = 1e-6) => { if (!(Math.abs(a - b) <= tol * Math.max(1, Math.abs(a), Math.abs(b)))) throw new Error(`${what}: ${a} is not ${b}`); };

function calc(X) {                                                               // a very small Excel: + - * / ^ brackets, SUM, MAX, MIN, IF and other sheets
  const S = {Years: X.yr, Quarters: X.qt, Fixed: X.fx}, memo = new Map(), col = s => [...s].reduce((a, c) => a * 26 + c.charCodeAt(0) - 64, 0) - 1;
  const at = (sh, c, r) => { const k = sh + c + "," + r; if (memo.has(k)) { const v = memo.get(k); if (v === null) throw new Error("loop at " + k); return v; } memo.set(k, null); const x = S[sh][r - 1]?.[c]; let v = 0; if (x) v = x[2] ? run(x[2], sh) : typeof x[0] === "number" ? x[0] : 0; memo.set(k, v); return v; };
  const code = new Map();
  const run = (f, sh) => { let g = code.get(f); if (!g) { const js = f.replace(/(?:(\w+)!)?\$?([A-Z]{1,2})\$?(\d+)(?::\$?([A-Z]{1,2})\$?(\d+))?/g, (_, s, c, r, c2, r2) => c2 ? `R(${JSON.stringify(s || null)},${col(c)},${r},${col(c2)},${r2})` : `C(${JSON.stringify(s || null)},${col(c)},${r})`).replace(/\^/g, "**").replace(/\bSUM\(/g, "SUM(").replace(/\bMAX\(/g, "Math.max(").replace(/\bMIN\(/g, "Math.min(").replace(/(^|[(,*/+])-(?=[\w(])/g, "$1-1*"); g = new Function("C", "R", "SUM", "return " + js); code.set(f, g); }
    return g((s, c, r) => at(s || sh, c, r), (s, c, r, c2, r2) => { const a = []; for (let i = r; i <= r2; i++) for (let j = c; j <= c2; j++) a.push(at(s || sh, j, i)); return a; }, a => [].concat(a).reduce((x, y) => x + y, 0)); };
  let n = 0; for (const [name, rows] of Object.entries(S)) rows.forEach((row, r) => row.forEach((x, c) => { if (x && x[2]) { const v = at(name, c, r + 1); n++; if (!none(x[0])) near(v, x[0], `${name}!${MDL.ABC(c)}${r + 1} =${x[2]}`, 1e-6); } }));
  return n;
}
let seed = 7; const rnd = (a, b) => { seed = (seed * 16807) % 2147483647; return a + (b - a) * seed / 2147483647; };
let forms = 0, seen = 0;
for (const d of JSON.parse(fs.readFileSync(process.argv[2], "utf8"))) {
  for (const p of MDL.plans(d)) {
    for (const n of [5, 10]) {
      const s = {...MDL.K0(), plan: p.id, n}, R = MDL.run(d, s), t = MDL.terms(d, s);
      if (d.kind === "goods") {
        const c = {...d.terms, ...p.set, n: t.c.n}, old = DCF.value(d.base, c), st = FWD.calc(d, {...d.x, ...c});
        if (none(old.v)) { if (!none(R.v)) throw new Error("a value where the DCF has none"); } else near(R.v, old.v, `${d.name} ${p.id} ${n} worth`);
        st.forEach((r, i) => { for (const [a, b] of [["s", "s"], ["e", "e"], ["np", "np"], ["eps", "eps"], ["cash", "cash"], ["debt", "debt"], ["eq", "eq"], ["ocf", "ocf"], ["f", "f"]]) near(R.Y[a][i], r[b], `${d.name} ${p.id} year ${i + 1} ${a}`); });
      } else FWD.calc(d, {...d.terms, ...p.set}).forEach((r, i) => { for (const a of ["s", "np", "eps", "a", "eq", "fund", "roe"]) near(R.Y[a][i], r[a], `${d.name} ${p.id} year ${i + 1} ${a}`); });
      seen++;
    }
  }
  for (let k = 0; k < 4; k++) {                                                  // random bars, years and quarters
    const s = {...MDL.K0(), plan: k % 2 ? "past" : MDL.plans(d)[0].id, mix: Math.round(rnd(-100, 100)), n: k === 3 ? 5 : 10, all: {}, y: {}, q: {}};
    for (const b of MDL.LIST(d.kind)) { const span = (b[3] - b[2]) * .15, v = MDL.terms(d, s); const mid = b[7] === "one" ? v.c[b[0]] : v.val(b[0], 1), f = () => +Math.max(b[2], Math.min(b[3], mid + rnd(-span, span))).toFixed(2);
      if (b[0] === "w" || b[0] === "tg" || b[0] === "tc") continue; if (rnd(0, 1) < .5) s.all[b[0]] = f(); if (b[7] !== "one" && rnd(0, 1) < .3) s.y[b[0]] = {[Math.ceil(rnd(0, s.n))]: f()}; if (MDL.QIN[d.kind].includes(b[0]) && rnd(0, 1) < .3) s.q[b[0]] = {[Math.floor(rnd(0, 19.9))]: f()}; }
    const R = MDL.run(d, s), gap = d.kind === "goods" ? d.open.fa + d.open.inv + d.open.cash + d.open.net - d.open.debt - d.open.eq : 0;
    R.Y.as.forEach((v, i) => near(v - R.Y.li[i], gap, `${d.name} year ${i + 1} balance`, 1e-4)); for (let i = 0; i < 5; i++) { for (const q of d.kind === "goods" ? ["s", "e", "np", "ocf", "caps", "deps"] : ["s", "np"]) near(R.Q[q].slice(4 * i, 4 * i + 4).reduce((a, b) => a + b, 0), R.Y[q][i], `${d.name} quarters of ${q}`); if (d.kind === "goods") for (const q of ["cash", "debt", "eq", "fa"]) near(R.Q[q][4 * i + 3], R.Y[q][i], `${d.name} ${q} at year end`, 1e-5); }
    mem["mdl.on"] = {[d.isin]: s}; forms += calc(MDL.excel(d)); delete mem["mdl.on"];
  }
}
const d = JSON.parse(fs.readFileSync(process.argv[2], "utf8"))[0], t0 = process.hrtime.bigint(); for (let i = 0; i < 2187; i++) MDL.run(d, {...MDL.K0(), all: {g: i % 20}});
console.log(`ok ${seen} plans, ${forms} formulas, 2187 runs in ${Number(process.hrtime.bigint() - t0) / 1e6 | 0} ms`);
