"""What came before a breakout, and how often a breakout became a multibagger. Builds config/breakout_study.json for dashboard/breakouts.py.

  python scripts/breakout_study.py        about two minutes; run it again when a new quarter of prices is in

Every month end since January 2020, every share with a year of prices and ₹5 crore of trading a day:
  chance     did it close 5% or more above its one-year high within the next 63 sessions? A small model on five chart figures, each as a place among that month's shares.
             Tested walk forward: each year is scored by a model that saw only months whose outcome was already known.
  double     was it at least twice the price 500 sessions later? No model: past cases are counted by how many of four signs they showed.
The clock starts at the next close. Accounts count from July after the March they close on. The share list is today's funds' shares, so companies that failed early are missing: counts of doubling lean high.
"""
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "dashboard"), str(ROOT / "scripts")]
import dcf as DC                                                                # noqa: E402
import ohlc                                                                    # noqa: E402
import patterns as PT                                                          # noqa: E402
import breakouts as BK                                                         # noqa: E402

OUT = ROOT / "config/breakout_study.json"
AHEAD, LONG = 63, 500


def table(con):
    o = sqlite3.connect(f"file:{(ROOT / 'data/ohlc.db').as_posix()}?mode=ro", uri=True)
    ids = [i for (i,) in o.execute("SELECT DISTINCT isin FROM ohlc")]
    days, M = BK.market(con)
    pos = {d: n for n, d in enumerate(days)}
    ends = [n for n in range(len(days)) if n == len(days) - 1 or days[n][:7] != days[n + 1][:7]]
    rows = []
    for i in ids:
        r = [x for x in ohlc.read(con, i) if x[0] in pos and x[4]]
        if len(r) < 300:
            continue
        s = BK.series(r, M[[pos[x[0]] for x in r]])
        at = {pos[d]: n for n, d in enumerate(s["d"])}
        t = DC.tables(i)
        c = s["c"]
        for e in ends:
            j = at.get(e)
            if j is None or j < 252:
                continue
            f = BK.figures(s, j)
            a, d = j + 1, days[e]
            z = c[a:a + AHEAD]
            f.update(i=i, m=d[:7], y_bk=float((z >= 1.05 * f["high"]).any()) if len(z) == AHEAD else np.nan, x2=c[a + LONG] / c[a] if a + LONG < len(c) else np.nan, c=c[j])
            if t and t.get("profit-loss"):
                f.update(PT.traits(t, int(d[:4]) - (d[5:7] < "07"), c[j]))
            rows.append(f)
    D = pd.DataFrame(rows)
    return D[D.trade >= BK.THIN].reset_index(drop=True)


def fit(X, y, l=20):
    X = np.c_[np.ones(len(X)), X]
    w, I = np.zeros(X.shape[1]), l * np.diag(np.r_[0, np.ones(X.shape[1] - 1)])
    for _ in range(25):
        p = 1 / (1 + np.exp(-X @ w))
        w = w - np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + I, X.T @ (p - y) + I @ w)
    return w


def main():
    con = sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True)
    D = table(con)
    R = [f"R_{k}" for k in BK.CHART]
    for k in BK.CHART:
        D["R_" + k] = D.groupby("m")[k].rank(pct=True).fillna(.5) - .5
    ms = sorted(D.m.unique())
    D["k"] = D.m.map({m: n for n, m in enumerate(ms)})
    A = D[D.y_bk.notna()]
    out = []
    for y in range(2021, int(ms[-1][:4]) + 1):
        te = A[A.m.str[:4] == str(y)]
        tr = A[A.k <= te.k.min() - 4]
        if len(te) and tr.m.nunique() >= 6:
            out.append(te.assign(p=BK.chance(fit(tr[R].to_numpy(), tr.y_bk.to_numpy()), te[R].to_numpy())))
    O = pd.concat(out)
    w = fit(A[R].to_numpy(), A.y_bk.to_numpy())
    O["b"] = np.minimum((O.p * 10).astype(int), 9)
    bands = [[round(100 * g.p.mean()), round(100 * g.y_bk.mean()), len(g)] for _, g in O.groupby("b") if len(g) >= 200]
    top = lambda g, a, b: round(100 * g.y_bk[(g.p.rank(pct=True) > a) & (g.p.rank(pct=True) <= b)].mean())
    years = [[y, top(g, .9, 1), round(100 * g.y_bk.mean()), top(g, 0, .1), len(g)] for y, g in O.groupby(O.m.str[:4])]

    F = D[D.ps.notna() & D.inst.notna()].copy()                                # companies with accounts on file
    sg = BK.signs({k: F.groupby("m")[k].rank(pct=True) for k in ("ps", "inst", "droce")}, F.near)
    for k in BK.SIGNS:
        F["S_" + k] = sg[k]
    F["n"] = sum(F["S_" + k].astype(int) for k in BK.SIGNS)
    G = F[F.x2.notna()].copy()
    G["hit"] = G.x2 >= 2
    cell = lambda g: [round(100 * g.hit.mean()), len(g), g.i.nunique(), round(float(g.x2.median()), 2), round(100 * (g.x2 < 1).mean())]
    res = {"made": ms[-1], "from": ms[0], "to": A.m.max(), "test": O.m.min(), "shares": int(D.i.nunique()), "n": len(O), "base": round(100 * O.y_bk.mean()), "w": [round(float(x), 4) for x in w], "bands": bands, "years": years,
           "double": {"n": len(G), "from": G.m.min(), "to": G.m.max(), "all": cell(G), "by": {int(n): cell(g) for n, g in G.groupby("n")}, "one": {k: [cell(G[G["S_" + k]]), cell(G[~G["S_" + k]])] for k in BK.SIGNS},
                      "years": [[y, {int(n): [round(100 * h.hit.mean()), len(h)] for n, h in g.groupby("n")}, round(100 * g.hit.mean())] for y, g in G.groupby(G.m.str[:4])]}}
    OUT.write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(json.dumps(res, indent=1)[:6000])


if __name__ == "__main__":
    main()
