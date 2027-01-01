"""Side by side: any number of funds, or any number of companies, on the same measures, and every pair of them against each other.

  page(con, key, "funds", ids)       ids: scheme keys; none means the fund and the rivals of its own segment
  page(con, key, "companies", ids)   ids: ISINs; none means the largest companies of the part of the industry the fund has most money in

The page does the pairing. This file sends one record for each fund or company, all on the same dates, so that any two can be set against each other.
Fund returns: AMFI, direct plan, after costs. Month by month: AMFI month-end NAVs, and the benchmark with dividends. What is inside a fund: its own portfolio file.
"""
import sqlite3
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(ROOT / "scripts"),) if p not in sys.path]
import boat as B
import company as C
import dcf as DC
import everybody as E
import mine as MI
import notes as N
import patterns as PT
import pm as P
import ranks as K
import rivals as R
import today as T

OWN = N.mark(Path(__file__))
MOST, FIRST, LONG = 30, 8, 120                                                   # most at once; companies shown at the start; months of history
COVER = .6                                                                       # part of a fund's shares that must have a figure before an average is shown
r1 = lambda v, n=1: None if v is None or v != v else round(float(v), n)


def page(con, key, kind="funds", ids=()):
    B.fresh(con)
    if key not in B.base(con)["schemes"]:
        return {"found": False, "why": "Choose a fund with a portfolio file first."}
    return companies(con, key, ids) if kind == "companies" else funds(con, key, ids)


# ---------- funds ----------
def listing(con):
    """Every live fund with a portfolio file: [key, name, category, size]."""
    def build():
        t, S = P.tables(con)["official"], B.base(con)["schemes"]
        L = [[k, s["name"], (t.get(k) or {}).get("category") or "", r1((t.get(k) or {}).get("aum_cr"), 0)] for k, s in S.items() if s["live"] and not s["passive"]]
        return sorted(L, key=lambda x: x[1])
    return B.mem(("sides_list", OWN), build)


def levels(got, months):
    """Month returns -> what 100 became, from the first month after the last gap."""
    have = [m for m in months if m in got]
    out, v = [None] * len(months), None
    for n, m in enumerate(months):
        if m not in got:
            v = None; out[:n + 1] = [None] * (n + 1)
            continue
        if v is None:
            v = 100.0
            if n:
                out[n - 1] = 100.0
        v *= 1 + got[m]; out[n] = round(v, 2)
    return out if have else None


def churn(con, k):
    """How much of the fund was swapped for other shares in a year: the smaller of what it bought and what it sold, out of its size. Share counts, adjusted for splits."""
    def build():
        H = B.every_month(B.base(con)["schemes"][k]); ms = sorted(H)[-13:]
        if len(ms) < 7:
            return None
        part = 0
        for a, b in zip(ms, ms[1:]):
            x, y, f = B.pos_of(con, k, a), B.pos_of(con, k, b), B.split_factor(con, a, b)
            buy = sell = 0
            for i in set(x) | set(y):
                q0, q1 = x.get(i, (0, 0, 0))[2] * f.get(i, 1), y.get(i, (0, 0, 0))[2]
                p = y[i][1] / q1 if q1 else x[i][1] / q0 if q0 else 0
                if i in R.SPUN:
                    continue
                buy, sell = buy + max(0, q1 - q0) * p, sell + max(0, q0 - q1) * p
            part += min(buy, sell) / H[b]["aum"] if H[b]["aum"] else 0
        return 100 * part * 12 / (len(ms) - 1)
    return B.mem(("sides_churn", k, B.base(con)["schemes"][k]["last"]), build)


def average(w, U, k, flip=False):
    """The figure for the fund's money as a whole. A price multiple is averaged upside down, so that one very dear share does not swamp the rest."""
    got = [(x, U[i][k]) for i, x in w.items() if U.get(i, {}).get(k) is not None and (not flip or U[i][k] > 0)]
    s, all_ = sum(x for x, _ in got), sum(w.values())
    if not all_ or s < COVER * all_:
        return None
    return s / sum(x / v for x, v in got) if flip else sum(x * v for x, v in got) / s


def inside(con, w):
    """What a list of weights is made of."""
    F, U, sg = B.facts(con), C.universe(con), R.segments(con)
    size, seg, top = defaultdict(float), defaultdict(float), sorted(w.values(), reverse=True)
    for i, x in w.items():
        size[F.get(i, {}).get("size") or "Small"] += x; seg[sg.get(i, "Other")] += x
    return {"n": sum(x >= .05 for x in top), "ten": r1(sum(top[:10])), "eq": r1(sum(top)), "large": r1(size["Large"]), "mid": r1(size["Mid"]), "small": r1(size["Small"]), "pe": r1(average(w, U, "pe", True)), "roce": r1(average(w, U, "roce")), "grow": r1(average(w, U, "g5")), "yoy": r1(average(w, U, "yoy")),
            "seg": {k: r1(v, 2) for k, v in seg.items() if v >= .05}, "w": {i: r1(x, 2) for i, x in w.items() if x >= .02}}


def funds(con, key, ids):
    b, t, nav = B.base(con)["schemes"], P.tables(con), B.navs(con)
    near, _, rule = R.rivals(con, key)
    ok = {x[0] for x in listing(con)}
    ks = [k for k in dict.fromkeys(ids) if k in ok or k == key][:MOST] or near
    end = max((max(nav[k]) for k in ks if nav.get(k)), default=max(nav.get(key) or {"2026-11": 0}))
    months = [end]
    while len(months) < LONG:
        months.append(B.back(months[-1]))
    months.reverse()
    L = []
    for k in ks:
        o, z, s = t["official"].get(k) or {}, P.fund_size(con, k), b[k]
        w = {i: x[0] for i, x in B.pos_of(con, k, s["last"]).items() if x[0]}
        L.append({"id": k, "name": R.short(s["name"]) if k in near else s["name"], "full": s["name"], "house": s.get("house_name") or P.house_name(con, k.split("-")[1]), "me": k == key, "cat": o.get("category"), "index": (t["bench"].get(k) or {}).get("name"), "who": ", ".join(x["name"] for x in (t["who"].get(k) or [])[:2]),
                  "size": z["cr"], "on": T.month(s["last"]), **{f"y{y}": r1(o.get(f"direct_{y}y"), 2) for y in (1, 3, 5, 10)}, **{f"g{y}": r1(o[f"direct_{y}y"] - o[f"bench_{y}y"], 2) if o.get(f"direct_{y}y") is not None and o.get(f"bench_{y}y") is not None else None for y in (1, 3, 5, 10)},
                  "churn": r1(churn(con, k), 0), "nav": levels(nav.get(k) or {}, months), **inside(con, w)})
    full = [x["full"] for x in L]                                                 # two funds of one house would share a short name
    names = [x["name"] for x in L]
    for x in L:
        if names.count(x["name"]) > 1:
            x["name"] = x["full"]
    o, line = t["official"].get(key) or {}, K.index_line(con, key)[0]
    ends = {d[:7]: v for d, v in zip(line.d, line.v)} if line else {}
    bw = {i: w for i, w in P.bench_w(con, key, b[key]["last"]).items() if w}
    bench = {"id": "bench", "name": "Your benchmark", "full": (t["bench"].get(key) or {}).get("name") or "NIFTY 500", "bench": True, **{f"y{y}": r1(o.get(f"bench_{y}y"), 2) for y in (1, 3, 5, 10)}, "nav": levels({m: ends[m] / ends[B.back(m)] - 1 for m in months if m in ends and B.back(m) in ends}, months), **inside(con, bw)}
    F, sg = B.facts(con), R.segments(con); gone = R.before(con)
    used = {i for x in L + [bench] for i in x["w"]}
    return {"found": True, "kind": "funds", "items": L, "bench": bench, "months": months, "shares": {i: [(F.get(i) or gone.get(i) or {"name": i})["name"], sg.get(i, "Other")] for i in used}, "list": listing(con), "near": near, "rule": rule, "on": T.day(o["as_of"]) if o.get("as_of") else None, "full": full,
            "src": [["Returns and size", "AMFI scheme performance page, direct plan, after costs", "https://www.amfiindia.com/", "filed"], ["Month by month", "AMFI month end NAVs", "https://www.amfiindia.com/", "filed"], ["What is inside", "each house's own monthly portfolio file", None, "filed"], ["Price to profit, return on capital, growth", "accounts as collected by Screener", "https://www.screener.in/", "outside"], ["Averages and pairs", "our sums", None, "ours"]]}


# ---------- companies ----------
def groups(con, key):
    """The parts of the industry the fund can own, with their companies, largest first: [[name, [isin]]], the one with most of the fund's money first."""
    import front
    U, A = front.universe(con, key), C.universe(con)
    g, mine = defaultdict(list), defaultdict(float)
    for i, u in U.items():
        if i in A:
            g[u[1]].append(i); mine[u[1]] += u[3]
    return [[s, sorted(v, key=lambda i: -(A[i]["mcap"] or 0))] for s, v in sorted(g.items(), key=lambda x: -mine[x[0]]) if len(v) > 1]


def yearly(i):
    """{year: [sales, operating profit, net profit, margin, return on capital]} and the ones the table uses."""
    t = DC.tables(i) or {}
    p, s, r, c = t.get("profit-loss") or {}, t.get("balance-sheet") or {}, t.get("ratios") or {}, t.get("cash-flow") or {}
    sales = p.get("Sales") or p.get("Revenue") or {}
    lender = not p.get("Sales") and bool(p.get("Revenue"))
    op = None if lender else p.get("Operating Profit")
    Y = {y: [r1(PT.at(x, y)) for x in (sales, op, p.get("Net Profit"))] for y in range(2015, 2028) if PT.at(sales, y)}
    for y, v in Y.items():
        v += [r1(100 * v[1] / v[0]) if v[1] is not None and v[0] else None, r1(PT.at(r.get("ROCE %"), y))]
    if not Y:
        return {}, {}
    z = max(Y); cagr = lambda n, k: r1(100 * ((Y[z][k] / Y[z - n][k]) ** (1 / n) - 1)) if z - n in Y and (Y[z][k] or 0) > 0 and (Y[z - n][k] or 0) > 0 else None
    own = (PT.at(s.get("Equity Capital"), z) or 0) + (PT.at(s.get("Reserves"), z) or 0)
    tot = lambda x, n=3: (lambda v: sum(v) if len(v) == n and None not in v else None)([PT.at(x, y) for y in range(z - n + 1, z + 1)])
    cash, opn = tot(c.get("Cash from Operating Activity")), tot(op)
    return Y, {"s3": cagr(3, 0), "s5": cagr(5, 0), "p3": cagr(3, 2), "p5": cagr(5, 2), "opm": Y[z][3], "debt": r1(PT.at(s.get("Borrowings"), z) / own, 2) if not lender and own > 0 and PT.at(s.get("Borrowings"), z) is not None else None, "cash": r1(100 * cash / opn, 0) if cash is not None and opn and opn > 0 else None, "year": z}


def parted(con):
    """{isin: the last month a part of the business left}. Prices and accounts before it belong to a bigger company, so growth across it means nothing."""
    out = {}
    for i, d in con.execute("SELECT isin, effective_at FROM mechanical_event WHERE kind = 'demerger' AND effective_at <= ?", (E.last(),)):
        out[i] = max(out.get(i, ""), d[:7])
    for i, d in PT.SPLIT.items():
        out[i] = max(out.get(i, ""), d)
    return out


def companies(con, key, ids):
    gone = parted(con)
    A, G, px = C.universe(con), groups(con, key), E.prices(con)
    own = [i for i in dict.fromkeys(ids) if i in A][:MOST]
    ids = own or (G[0][1][:FIRST] if G else list(A)[:FIRST])
    W = MI.ours(con, P.unit(con, key, None), 0) or {}
    v = R.versus(con, key); m = v["months"][-1]; col = {r[3]: str(n) for n, r in enumerate(v["rows"])}
    riv = [[f["name"], v["w"][f["key"]].get(m, {})] for f in v["funds"] if f["files"] and not f["me"]]
    months = list(px.index)[-97:]
    L = []
    for i in ids:
        u, (Y, y) = A[i], yearly(i)
        p = [r1(x, 2) for x in px[i].reindex(months)] if i in px else None
        cut = gone.get(i)
        if cut:                                                                  # the split month itself still holds the fall
            p = [None if a < cut else x for a, x in zip(months, p)] if p else None
            fy = int(cut[:4]) + (cut[5:] > "03")
            for k, n in (("s3", 3), ("p3", 3), ("s5", 5), ("p5", 5)):
                if y and y["year"] - n < fy <= y["year"] + 1:
                    y[k] = None
            Y = {a: v for a, v in Y.items() if a >= fy}
        was = lambda n: (lambda a, z: r1(100 * ((z / a) ** (1 / n) - 1)) if a and z else None)(p[-1 - 12 * n], p[-1]) if p and len(p) > 12 * n else None
        n = int(col[i]) if i in col else None
        L.append({"id": i, "name": u["name"], "sym": u["symbol"], "seg": R.segments(con).get(i, u["industry"]), **{k: (float(u[k]) if u[k] is not None and k != "q" else u[k]) for k in ("price", "mcap", "pe", "pb", "ev", "roce", "yoy", "q", "m1", "m6", "high", "promoter", "fii", "dii", "own", "net", "proch")}, "r1": was(1), "r3": was(3), "r5": was(5), **y, "years": Y, "cut": T.month(cut) if cut else None,
                  "px": p, "w": r1(W.get(i, (0, 0))[0], 2), "b": r1(W.get(i, (0, 0))[1], 2), "riv": [r1(x.get(n, 0), 2) if n is not None else 0 for _, x in riv]})
    return {"found": True, "kind": "companies", "items": L, "months": months, "rivals": [n for n, _ in riv], "rm": T.month(m), "groups": G, "list": sorted(([i, u["name"], u["symbol"]] for i, u in A.items()), key=lambda x: x[1]), "on": T.day(E.last()), "src": [["Prices", "NSE closing prices, adjusted for splits and bonuses", "https://www.nseindia.com/", "filed"], ["Accounts and owners", "filings as collected by Screener", "https://www.screener.in/", "outside"], ["Fund weights", "each house's own monthly portfolio file", None, "filed"], ["Growth, pairs", "our sums", None, "ours"]]}


def _selftest(con=None):
    m = ["2026-01", "2026-02", "2026-03", "2026-04"]
    assert levels({"2026-02": .1, "2026-03": .1}, m[:3]) == [100.0, 110.0, 121.0]
    assert levels({"2026-01": .5, "2026-03": .1, "2026-04": 0}, m) == [None, 100.0, 110.0, 110.0]
    assert round(average({"a": 50, "b": 50}, {"a": {"pe": 10}, "b": {"pe": 30}}, "pe", True), 1) == 15
    if con is None:
        return
    key = "s-uti-utitransportationandlogistics"
    d = page(con, key)
    assert d["items"][0]["me"] and len(d["items"]) >= 5
    for x in d["items"]:
        assert x["eq"] <= 101 and abs(x["large"] + x["mid"] + x["small"] - x["eq"]) < .3, x["name"]
    two = page(con, key, "funds", [d["items"][1]["id"], d["list"][0][0], "nonsense"])
    assert len(two["items"]) == 2
    c = page(con, key, "companies", ["INE101A01026", "INE585B01010"])
    assert [x["id"] for x in c["items"]] == ["INE101A01026", "INE585B01010"] and c["items"][0]["s5"]
    assert page(con, key, "companies")["items"]


if __name__ == "__main__":
    _selftest(sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True))
    print("ok")
