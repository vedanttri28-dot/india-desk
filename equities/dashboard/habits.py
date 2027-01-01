"""What each fund manager really buys: cash, growth, returns, price strength and so on. Read from what they own every three months, not from what they say.

  1 place     each share gets a place from 0 to 100 on every measure, among the companies of its own sector, using only accounts that were out by then
  2 lean      the average place of the fund's money, against the middle fund of its own kind in the same month
  3 habit     a lean that is there now and was there in most of the quarters since the manager took over. One quarter is not a habit.

  page(con, key)           every manager, and what the ones with the best records have in common
  page(con, key, who)      one manager: who = "house|name"
"""
import sqlite3
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(ROOT / "scripts"),) if p not in sys.path]
import assume as A
import boat as B
import company as C
import dcf as DC
import everybody as E
import notes as N
import today as T

OWN = N.mark(Path(__file__))
QS, LEAST, COVER = 12, 10, .6                                                    # quarters looked back; fewest shares; part of the money that must have the figure
CLEAR, LEAN = 1.5, .75                                                           # how far from the middle fund, in usual distances
M = {"cash": ("Cash", "Operating cash", "cash collected out of operating profit, three years"), "fcf": ("Free cash", "Free cash", "cash left after new plant, out of sales, three years"), "roce": ("Returns", "Return on capital", "yearly return on the money in the business"),
     "margin": ("Margins", "Margins", "operating profit out of sales"), "sales": ("Sales growth", "Sales growth", "yearly growth of sales, three years"), "profit": ("Profit growth", "Profit growth", "yearly growth of operating profit, three years"),
     "debt": ("Low debt", "Low debt", "borrowings against owners' money"), "cheap": ("Low price", "A low price for profit", "share price against profit a share"), "rise": ("Price strength", "Shares already rising", "price change over a year, leaving out the last month"), "calm": ("Calm shares", "Calm shares", "how little the price swings from month to month")}
SKIPS = {"cash", "fcf", "margin", "debt"}                                        # a lender's cash flow and debt are its business, not its quality
r1 = lambda v: None if v is None or v != v else round(float(v), 1)


def yearly(i):
    """[(year end as YYYY-MM, {measure: value})] of one company, oldest first."""
    t = DC.tables(i)
    P, S, K, R = (t.get(k) or {} for k in ("profit-loss", "balance-sheet", "cash-flow", "ratios"))
    bank = "Financing Profit" in P or "Deposits" in S
    sales, op, cfo, fcf = P.get("Sales") or P.get("Revenue") or {}, P.get("Net Profit") if bank else P.get("Operating Profit"), K.get("Cash from Operating Activity") or {}, K.get("Free Cash Flow") or {}
    op, eps, debt = op or {}, P.get("EPS in Rs") or {}, S.get("Borrowings") or {}
    cols = [c for c in P.get("_", []) if c[:3] in T_MON and c in sales]
    out = []
    for n, c in enumerate(cols):
        x, three, back = {}, cols[max(0, n - 2):n + 1], cols[n - 3] if n >= 3 else None
        g = lambda s: 100 * ((s[c] / s[back]) ** (1 / 3) - 1) if back and s.get(back, 0) > 0 and s.get(c, 0) > 0 else None
        x["sales"], x["profit"], x["roce"] = g(sales), g(op), (R.get("ROCE %") or R.get("ROE %") or {}).get(c)
        if not bank:
            a, b = [y for y in three if y in cfo and y in op], [y for y in three if y in fcf and sales.get(y)]
            if a and sum(op[y] for y in a) > 0:
                x["cash"] = sum(cfo[y] for y in a) / sum(op[y] for y in a)
            if b:
                x["fcf"] = sum(fcf[y] for y in b) / sum(sales[y] for y in b)
            x["margin"] = op[c] / sales[c] if c in op and sales[c] else None
            own = (S.get("Equity Capital") or {}).get(c, 0) + (S.get("Reserves") or {}).get(c, 0)
            x["debt"] = -debt.get(c, 0) / own if own > 0 else None
        x["eps"] = eps.get(c)
        out.append((f"{c[4:]}-{T_MON.index(c[:3]) + 1:02d}", x))
    return out


T_MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def places(con, months):
    """month -> table of places (0 to 100) inside the sector, one row a share, one column a measure."""
    import numpy as np
    import pandas as pd
    Y = {i: yearly(i) for (i,) in sqlite3.connect(f"file:{A.BOOK.as_posix()}?mode=ro", uri=True).execute("SELECT isin FROM book")}
    px, f = E.prices(con), B.facts(con)
    step = np.log(px / px.shift(1))
    out = {}
    for m in months:
        x = {}
        for i, L in Y.items():
            a = [v for y, v in L if B.back(m, 3) >= y >= B.back(m, 18)]             # a year's accounts are out within three months of its end
            if a:
                x[i] = dict(a[-1])
        x = pd.DataFrame.from_dict(x, orient="index").reindex(columns=["cash", "fcf", "roce", "margin", "sales", "profit", "debt", "eps"]).astype("float64")
        if m in px.index:
            n = list(px.index).index(m)
            now = px.iloc[n]
            x = x.reindex(x.index.union(now.dropna().index))
            pe = now.reindex(x.index) / x.eps
            x["cheap"] = (-pe).where(x.eps > 0)
            if n >= 12:
                x["rise"] = (px.iloc[n - 1] / px.iloc[n - 12] - 1).reindex(x.index)
                w = step.iloc[max(0, n - 23):n + 1]
                x["calm"] = (-w.std()).where(w.notna().sum() >= 12).reindex(x.index)
        x = x.reindex(columns=list(M))
        s = pd.Series({i: f[i]["sector"] if i in f else "Not classified" for i in x.index})
        own = x.groupby(s).rank(pct=True).mul(100)
        out[m] = own.where(x.groupby(s).transform("count") >= 8, x.rank(pct=True).mul(100)).astype("float32")
    return out


def leans(D, R):
    """One row a fund: the average place of its money on every measure, and how many shares. D: h, ISIN, Weight."""
    import numpy as np
    import pandas as pd
    fu, at = np.unique(D.h, return_inverse=True)
    w, r = D.Weight.to_numpy("float64"), R.reindex(D.ISIN).to_numpy("float64")
    tot, out = np.bincount(at, w, len(fu)), {"n": np.bincount(at, minlength=len(fu))}
    for k, c in enumerate(R.columns):
        ok = r[:, k] == r[:, k]
        got = np.bincount(at[ok], w[ok], len(fu))
        v = np.bincount(at[ok], (w * np.nan_to_num(r[:, k]))[ok], len(fu)) / np.where(got > 0, got, np.nan)
        out[c] = np.where((np.bincount(at[ok], minlength=len(fu)) >= LEAST) & (got >= COVER * tot * (.6 if c in SKIPS else 1)), v, np.nan)
    return pd.DataFrame(out, index=fu)


def apart(t, cat):
    """Distance of each fund from the middle fund of its kind, in usual distances. A kind with under 12 funds is held against all."""
    import pandas as pd
    def z(x):
        mid = x.median()
        gap = (x - mid).abs().median() * 1.4826
        return (x - mid) / gap if gap and gap == gap else x * float("nan")
    c = pd.Series(cat).reindex(t.index)
    out = {}
    for k in M:
        every, n = z(t[k]), t[k].groupby(c).transform("count")
        out[k] = t[k].groupby(c, group_keys=False).apply(z).reindex(t.index).where(n >= 12, every).clip(-5, 5)
    return pd.DataFrame(out, index=t.index)


def trades(con):
    """What the last year of buying looks like, fund by fund: bought after a rise or a fall, how those did later, and how much of the list changes in a year."""
    import numpy as np
    import pandas as pd
    F, px = E.frame(con), E.prices(con)
    D, ms = F["D"], F["months"]
    P = px.reindex(index=ms, columns=F["shares"])
    look = px.reindex(columns=F["shares"])
    def ahead(a, b):                                                            # change of every share between two months, less the middle share's
        if a not in look.index or b not in look.index:
            return np.full(len(F["shares"]), np.nan)
        r = (look.loc[b] / look.loc[a] - 1).to_numpy("float64")
        return 100 * (r - np.nanmedian(r))
    before = np.array([ahead(B.back(m, 4), B.back(m, 1)) for m in ms])
    after = np.array([ahead(m, B.back(m, -6)) for m in ms])
    d = D.copy()
    d["p"] = np.where((d.f == d.f.shift()) & (d.i == d.i.shift()) & (d.m == d.m.shift() + 1), d.q.shift(), np.nan)
    has = set(zip(D.f, D.m))
    first = np.array([(f, m - 1) in has for f, m in zip(d.f, d.m)])
    new = d.p.isna() & first & d.q.notna()
    d["new"], d["buy"] = new, new | (d.q > d.p * 1.05)
    d["w0"] = np.minimum(d.w, np.where(new, d.w, d.w * (1 - d.p / d.q)))        # the part of the weight that was bought
    d["bef"], d["aft"] = before[d.m, d.i], after[d.m, d.i]
    d["gone"] = first & ~d.q.isna() & False
    b = d[d.buy]
    wa = lambda c: b[b[c].notna()].groupby("f").apply(lambda g: np.average(g[c], weights=np.maximum(g.w0, 1e-6)), include_groups=False)
    nn = b[b.new & b.aft.notna()].groupby("f").aft
    span, names = D.groupby("f").m.nunique(), D.groupby(["f", "m"]).i.nunique().groupby("f").mean()
    t = pd.DataFrame({"buys": b.groupby("f").size(), "bef": wa("bef"), "new": d[d.new].groupby("f").size(), "hit": nn.apply(lambda s: 100 * (s > 0).mean()), "tried": nn.size(), "names": names, "span": span})
    t["turn"] = 100 * t.new.fillna(0) / t.names * 12 / (t.span - 1).clip(lower=1)
    top = D[D.m == len(ms) - 1].sort_values("w", ascending=False).groupby("f").w
    t["top"] = 100 * top.apply(lambda s: s.head(10).sum() / s.sum())
    return t


def record(x):
    """(points a year ahead of its benchmark, years, whether the manager is known to have been there) for one fund: the longest stretch the manager has run it."""
    y0 = date.today()
    for n, s in x["who"]:
        if s:
            try:
                yrs = (y0 - date(int(s[:4]), int(s[5:7] or 1), 1)).days / 365.25
            except ValueError:
                continue
            for y in (5, 3, 1):
                if yrs >= y and x["ex"][y] is not None:
                    return x["ex"][y], y, True
            return None
    for y in (3, 1):
        if x["ex"][y] is not None:
            return x["ex"][y], y, False
    return None


def every(con):
    def build():
        import numpy as np
        import pandas as pd
        F, L = E.frame(con), E.funds(con)
        if not F:
            return None
        last = F["months"][-1]
        qs = [B.back(last, 3 * n) for n in range(QS)][::-1]
        R = places(con, qs)
        D = E.raw(months=qs)
        D["h"] = D.house + "|" + D.Fund
        cat = {f"{x['house']}|{x['fund']}": x["cat"] for x in L}
        act = {k for k, x in zip(F["funds"], L) if not x["passive"]}
        D = D[D.h.isin(act)]
        Z, P = {}, {}
        for q in qs:
            t = leans(D[D.Month == q], R[q])
            P[q], Z[q] = t, apart(t, cat)
        tr = trades(con)
        tr.index = [F["funds"][i] for i in tr.index]
        ppl = defaultdict(list)
        for k, x in zip(F["funds"], L):
            if k in act and k in P[last].index and P[last].at[k, "n"] >= LEAST:
                for n, s in x["who"]:
                    ppl[f"{x['house']}|{n}"].append((k, x, s))
        out = {}
        for p, fs in ppl.items():
            val = [max(1.0, x["aum"] or 0) for _, x, _ in fs]
            row = {"who": p, "name": p.split("|")[1], "house": fs[0][1]["hname"], "kind": fs[0][1]["kind"], "funds": [[x["fund"], x["label"] or x["cat"], s, x["aum"], x["ex"][1], x["ex"][3], x["ex"][5], k, x["cat"]] for k, x, s in fs], "m": {}}
            hist = {k: [] for k in M}
            for q in qs:
                use = [(k, v) for (k, x, s), v in zip(fs, val) if k in Z[q].index and (not s or s[:7] <= q)]
                for c in M:
                    a = [(Z[q].at[k, c], P[q].at[k, c], v) for k, v in use if Z[q].at[k, c] == Z[q].at[k, c]]
                    hist[c].append((sum(z * v for z, _, v in a) / sum(v for *_, v in a), sum(u * v for _, u, v in a) / sum(v for *_, v in a)) if a else None)
            for c in M:
                h = hist[c]
                if h[-1] is None:
                    continue
                z = h[-1][0]
                seen = [x[0] for x in h if x]
                same = sum(x * (1 if z > 0 else -1) >= LEAN * .67 for x in seen)
                row["m"][c] = {"z": round(float(z), 2), "p": round(float(h[-1][1])), "seen": len(seen), "same": int(same), "h": [None if x is None else round(float(x[0]), 1) for x in h], "how": "habit" if abs(z) >= LEAN and len(seen) >= 4 and same >= .7 * len(seen) else "now" if abs(z) >= CLEAR else ""}
            tk = [(tr.loc[k], v) for (k, _, _), v in zip(fs, val) if k in tr.index]
            av = lambda c: (lambda a: r1(sum(x * v for x, v in a) / sum(v for _, v in a)) if a else None)([(t[c], v) for t, v in tk if t[c] == t[c]])
            row["t"] = {"bef": av("bef"), "turn": av("turn"), "top": av("top"), "names": r1(np.mean([t["names"] for t, _ in tk])) if tk else None, "hit": av("hit"), "tried": int(np.nansum([t["tried"] for t, _ in tk])) if tk else 0, "buys": int(np.nansum([t["buys"] for t, _ in tk])) if tk else 0}
            rec = [(record({**x, "who": [(n, s)] if (n := p.split("|")[1]) else []}), v) for (_, x, s), v in zip(fs, val)]
            rec = [(r, v) for r, v in rec if r]
            best = max((r[1] for r, _ in rec), default=0)
            use = [(r, v) for r, v in rec if r[1] == best]
            row["rec"] = {"ex": r1(sum(r[0] * v for r, v in use) / sum(v for _, v in use)), "y": best, "sure": all(r[2] for r, _ in use)} if use else None
            good = sorted((c for c in row["m"] if row["m"][c]["how"] == "habit" and row["m"][c]["z"] > 0), key=lambda c: -row["m"][c]["z"] * row["m"][c]["same"] / row["m"][c]["seen"])
            least = sorted((c for c in row["m"] if row["m"][c]["how"] == "habit" and row["m"][c]["z"] < 0), key=lambda c: row["m"][c]["z"])
            row["top"], row["low"] = good[:3], least[:2]
            out[p] = row
        return {"P": out, "qs": qs, "R": R[last], "common": common(out), "D": D[D.Month == last][["h", "ISIN", "Weight", "Company"]]}
    return B.mem(("habits", OWN, E.mark(), A.BOOK.stat().st_mtime_ns), build)


def common(P):
    """What sets the managers with the best records apart from those with the weakest: [measure, best, weakest, sureness], averaged over the quarters on file. Each team is counted once."""
    import numpy as np
    seen, L = set(), []
    for p in P.values():
        k = tuple(sorted(f[7] for f in p["funds"]))
        if max(p["funds"], key=lambda f: f[3] or 0)[8] == "Mixed":              # part of its lead is gold and bonds, not the shares it chose
            continue
        if p["rec"] and p["rec"]["y"] >= 3 and p["rec"]["sure"] and k not in seen:
            seen.add(k); L.append(p)
    L.sort(key=lambda p: -p["rec"]["ex"])
    n = len(L) // 4
    if n < 10:
        return None
    a, b, out = L[:n], L[-n:], []
    for c in M:
        x, y = ([float(np.mean([h for h in p["m"][c]["h"] if h is not None])) for p in G if c in p["m"]] for G in (a, b))
        if len(x) >= 8 and len(y) >= 8:
            se = (np.var(x, ddof=1) / len(x) + np.var(y, ddof=1) / len(y)) ** .5
            out.append([c, round(float(np.mean(x)), 2), round(float(np.mean(y)), 2), round(float((np.mean(x) - np.mean(y)) / se), 1) if se else 0])
    return {"n": n, "of": len(L), "ex": [r1(np.mean([p["rec"]["ex"] for p in G])) for G in (a, b)], "rows": sorted(out, key=lambda r: -abs(r[3]))}


def words(p):
    """What this manager does, in one or two sentences."""
    nm = lambda c: M[c][1][0].lower() + M[c][1][1:]
    j = lambda L: L[0] if len(L) == 1 else ", ".join(L[:-1]) + " and " + L[-1]
    now = sorted((c for c in p["m"] if p["m"][c]["how"] != "habit" and p["m"][c]["z"] >= 1), key=lambda c: -p["m"][c]["z"])
    s = f"Keeps choosing companies with more of this than other funds of the same kind: {j([nm(c) for c in p['top']])}." if p["top"] else f"No habit has lasted. Today the list leans to {j([nm(c) for c in now[:2]])}." if now else "No habit stands out. The list looks like that of other funds of the same kind."
    if p["low"]:
        s += f" Goes without {j([nm(c) for c in p['low']])} more than others do."
    return s


def carries(con, x, p, c, n=6):
    """The holdings that make the lean: the largest weights with a high place on the measure."""
    d = x["D"][x["D"].h.isin([f[7] for f in p["funds"]])]
    w = d.groupby("ISIN").Weight.sum() / len(p["funds"])
    r = x["R"][c].reindex(w.index)
    s = (w * (r - 50)).dropna().sort_values(ascending=False).head(n)
    nm = dict(zip(d.ISIN, d.Company))
    f = B.facts(con)
    return [[i, N.person(i, con) or (f[i]["name"] if i in f else nm.get(i, i)), round(float(w[i]), 2), round(float(r[i]))] for i in s.index if r[i] >= 60]


SRC = [["What they own", "month end portfolios published by each house", "filed"], ["Accounts", "company filings as collected by Screener", "https://www.screener.in", "outside"], ["Prices", "NSE closes", "https://www.nseindia.com", "filed"], ["Returns against benchmarks", "AMFI scheme performance, direct plans", "https://www.amfiindia.com/otherdata/fund-performance", "filed"], ["Leans and habits", "sums on the above", "ours"]]


def page(con, key, who=None):
    x = every(con)
    if not x:
        return {"found": False, "why": "The portfolios of the other houses are not on this computer."}
    P = x["P"]
    me = [p for p, r in P.items() if any(f"s-{p.split('|')[0]}-{B.FP.norm(f[0])}" == key or key.endswith(B.FP.norm(f[0])) and key.startswith(f"s-{p.split('|')[0]}-") for f in r["funds"])]
    head = {"found": True, "qs": [T.month(q) for q in x["qs"]], "names": {c: list(M[c]) for c in M}, "me": me, "src": SRC}
    if who:
        p = P.get(who)
        if not p:
            return {"found": False, "why": "We hold no stock fund with ten shares or more under that name."}
        one = {**p, "say": words(p), "why": {c: carries(con, x, p, c) for c in p["top"]}, "like": alike(P, who)}
        return {**head, "one": one}
    rows = [{"who": k, "name": r["name"], "house": r["house"], "kind": r["kind"], "n": len(r["funds"]), "fund": max(r["funds"], key=lambda f: f[3] or 0)[0], "aum": sum(f[3] or 0 for f in r["funds"]) or None, "rec": r["rec"], "top": r["top"], "low": r["low"], "z": {c: v["z"] for c, v in r["m"].items()}, "t": r["t"]} for k, r in P.items()]
    rows.sort(key=lambda r: (r["who"] not in me, -(r["aum"] or 0)))
    return {**head, "rows": rows, "common": x["common"]}


def alike(P, who, n=5):
    """Managers elsewhere whose leans look most like this one's."""
    a = {c: v["z"] for c, v in P[who]["m"].items()}
    out = []
    for k, p in P.items():
        b = {c: v["z"] for c, v in p["m"].items() if c in a}
        if k.split("|")[0] != who.split("|")[0] and len(b) >= 8:
            far = sum(v * v for v in a.values()) ** .5 * sum(v * v for v in b.values()) ** .5
            if far and sum(v * v for v in b.values()) > 4:                       # leaning the same way from the middle, which a correlation would miss
                out.append([k, p["name"], p["house"], round(float(sum(a[c] * b[c] for c in b) / far), 2), p["rec"]])
    return sorted(out, key=lambda r: -r[3])[:n]


def _selftest(con=None):
    import pandas as pd
    R = pd.DataFrame({c: [100.0, 0.0] * 10 for c in M}, index=[f"I{n}" for n in range(20)])
    D = pd.DataFrame({"h": ["a"] * 20, "ISIN": R.index, "Weight": [3.0, 1.0] * 10})
    t = leans(D, R)
    assert abs(t.at["a", "cash"] - 75) < 1e-9 and t.at["a", "n"] == 20                      # three quarters of the money at place 100
    z = apart(pd.DataFrame({c: [10.0, 20, 30, 40, 50] for c in M}, index=list("abcde")), dict.fromkeys("abcde", "x"))
    assert z.at["c", "cash"] == 0 and round(z.at["e", "cash"], 2) == 1.35
    if con is None or not E.files():
        return
    x = every(con)
    assert len(x["P"]) > 200 and x["common"]["n"] >= 10


if __name__ == "__main__":
    _selftest(sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True))
    print("ok")
