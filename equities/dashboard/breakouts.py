"""Breakouts: which shares are going above their one-year high or are close to it, how often that came true before, who owns them and why they bought.

  chance    of a close 5% above the one-year high within three months. Weights and the walk-forward test come from scripts/breakout_study.py; today's figures are worked out here.
  double    how often a share with this many of four signs was worth twice as much two years later. Counted, not modelled.
  early     the shares that multiplied since June 2022, and the houses that already owned them then.

  page(con, key)            every share
  page(con, key, isin)      one share: the chart, the two chances, reasons for and against, every owner
  page(con, key, "past")    the shares that multiplied and who had them
"""
import json
import math
import re
import sqlite3
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(ROOT / "scripts"),) if p not in sys.path]
import boat as B
import buyers as BU
import checks as CK
import dcf as DC
import everybody as E
import notes as N
import ohlc
import patterns as PT
import results as RS
import tech
import today as T

OWN = N.mark(Path(__file__))
STUDY = ROOT / "config/breakout_study.json"
bars = lambda: (lambda x: (x.st_size, x.st_mtime_ns))((ROOT / "data/ohlc.db").stat())       # a new price file is a new answer; reading all of it on every click would be slow
THIN = 5                                                                       # ₹ crore of trading on a usual day; thinner shares are left out of the study and the list
CHART = ("near", "rs6", "slope", "vol", "up")                                  # the five figures of the chance, in the order of its weights
SIGNS = {"high": ("At its high", "within 5% of its one-year high"), "cheap": ("Cheap for its sales", "in the cheaper half on market value for each rupee of sales"),
         "few": ("Few big owners", "in the lower half on the share held by funds, insurers and foreign funds"), "better": ("Returns rising", "in the better half on the change in return on capital over three years")}
r1 = lambda v, n=1: None if v is None or v != v else round(float(v), n)


def market(con):
    ix = dict(con.execute("SELECT date, close FROM price_daily WHERE entity = 'NIFTY500' AND close > 0"))
    days = sorted(ix)
    return days, np.array([ix[d] for d in days])


def series(r, m):
    c = np.array([x[4] for x in r], float)
    v = np.array([x[5] or 0 for x in r], float)
    return {"d": [x[0] for x in r], "c": c, "v": v, "m": m, "lr": np.r_[0, np.diff(np.log(c))], "s200": tech.sma(c, 200)}


def figures(s, j):
    """What the chart showed at the close of session j, and nothing after it."""
    c, v, lr = s["c"], s["v"], s["lr"]
    hi = c[j - 250:j + 1]
    w = slice(j - 49, j + 1)
    return {"high": float(hi.max()), "near": float(c[j] / hi.max()), "rs6": float(c[j] / c[j - 126] - s["m"][j] / s["m"][j - 126]), "vol": float(lr[j - 59:j + 1].std() * 252 ** .5),
            "slope": float(s["s200"][j] / s["s200"][j - 20] - 1) if j >= 220 else np.nan, "up": float((v[w] * (lr[w] > 0)).sum() / max(v[w].sum(), 1)),
            "trade": float(np.median(c[j - 19:j + 1] * v[j - 19:j + 1]) / 1e7), "busy": float(v[j - 4:j + 1].mean() / max(np.median(v[j - 64:j - 4]), 1)), "age": int(250 - hi.argmax()),
            "band": float(c[j - 39:j + 1].max() / c[j - 39:j + 1].min() - 1)}


chance = lambda w, X: 1 / (1 + np.exp(-np.c_[np.ones(len(X)), X] @ np.asarray(w)))


def signs(pl, near):
    """pl: each share's place from 0 to 1 among the others, low is a low figure. A missing figure is no sign."""
    return {"high": near >= .95, "cheap": pl["ps"] < .5, "few": pl["inst"] < .5, "better": pl["droce"] > .5}


def study():
    return B.mem(("bk_study", N.mark(STUDY)), lambda: json.loads(STUDY.read_text(encoding="utf8")))


def today_(con):
    """Every share's figures at the newest close, its places and its two chances."""
    def build():
        import pandas as pd
        o = sqlite3.connect(f"file:{(ROOT / 'data/ohlc.db').as_posix()}?mode=ro", uri=True)
        days, M = market(con)
        ids = [i for (i,) in o.execute("SELECT DISTINCT isin FROM ohlc WHERE date >= ?", (days[-5],))]
        o.close()
        pos, since, rows = {d: n for n, d in enumerate(days)}, days[-330], {}
        for i in ids:
            r = [x for x in ohlc.read(con, i, since) if x[0] in pos and x[4]]
            if len(r) < 253 or r[-1][0] < days[-5]:
                continue
            s = series(r, M[[pos[x[0]] for x in r]])
            f = figures(s, len(r) - 1)
            if f["trade"] < THIN:
                continue
            t, c = DC.tables(i), s["c"][-1]
            x = PT.traits(t, int(days[-1][:4]) - (days[-1][5:7] < "07"), c) if t and t.get("profit-loss") else {}
            rows[i] = {**f, "c": float(c), **{k: x.get(k) for k in PT.M}, "week": float(c / s["c"][-6] - 1)}
        D = pd.DataFrame.from_dict(rows, orient="index")
        pl = D[[*CHART, *PT.M]].astype("float64").rank(pct=True)
        D["p"] = chance(study()["w"], (pl[list(CHART)].fillna(.5) - .5).to_numpy())
        g = signs(pl, D.near)
        has = D.ps.notna() & D.inst.notna()
        return {"rows": {i: {**r, "signs": [k for k in SIGNS if g[k][i]] if has[i] else None} for i, r in D.to_dict("index").items()}, "pl": pl.to_dict("index"), "on": days[-1], "n": len(D)}
    return B.mem(("bk_today", OWN, N.mark(STUDY), bars()), build)


def band(p):
    """What happened to past shares given about this chance."""
    return min(study()["bands"], key=lambda b: abs(b[0] - 100 * p))


def nm(con, i):
    return N.person(i, con) or (B.facts(con).get(i) or {}).get("name") or i


def state(r):
    return "now" if r["age"] <= 5 and r["near"] >= .97 else "close" if r["near"] >= .95 else "near" if r["near"] >= .85 else "far"


def board(con):
    def build():
        X, f, F, L = today_(con), B.facts(con), E.frame(con), E.funds(con)
        D, last = F["D"], len(F["months"]) - 1
        now = D[D.m == last]
        act = {n for n, z in enumerate(L) if not z["passive"]}
        now = now[now.f.isin(act)]
        hs = now.assign(h=now.f.map({n: z["house"] for n, z in enumerate(L)})).groupby("i").h.nunique()
        t = BU.change(con, 3)
        t = t[t.act & ~t.flow]
        buy, sell = t[t.side == 1].groupby("i").size(), t[t.side == -1].groupby("i").size()
        out = []
        for i, r in X["rows"].items():
            if i not in f:
                continue
            n = F["at"].get(i)
            s = r["signs"]
            out.append({"isin": i, "name": nm(con, i), "sector": f[i]["sector"], "c": r1(r["c"], 2), "high": r1(r["high"], 2), "near": r1(100 * r["near"]), "st": state(r), "p": round(100 * r["p"]), "signs": s, "dbl": study()["double"]["by"].get(str(len(s)), [None])[0] if s is not None else None,
                        "busy": r1(r["busy"]), "rs6": r1(100 * r["rs6"], 0), "houses": int(hs.get(n, 0)), "buy": int(buy.get(n, 0)), "sell": int(sell.get(n, 0))})
        return sorted(out, key=lambda r: (-(len(r["signs"] or []) if r["st"] in ("now", "close") else -1), -r["p"]))
    return B.mem(("bk_board", OWN, N.mark(STUDY), bars(), E.mark()), build)


place = lambda v: None if v is None or v != v else round(100 * v)


def reasons(con, i):
    """For and against, each with its figure, its place among all shares and whether the sign passed a test on past years."""
    X = today_(con)
    r, p = X["rows"][i], X["pl"][i]
    up, dn = [], []
    def q(k, name, text, good, bad, tested, flip=False):
        v = p.get(k)
        if v is None or v != v:
            return
        v = 1 - v if flip else v
        row = {"k": k, "name": name[0] if v >= .5 else name[1], "text": text, "place": round(100 * v), "tested": tested}
        if v >= good:
            up.append(row)
        elif v <= bad:
            dn.append(row)
    pc = lambda v, n=0: f"{100 * v:+.{n}f}%".replace("-", "−")
    q("near", ("Close to its high", "Far below its high"), f"₹{r['c']:,.0f} against a one-year high of ₹{r['high']:,.0f}, {100 * (1 - r['near']):.0f}% below it" if r["near"] < .995 else f"₹{r['c']:,.0f}, at its highest close in a year", .6, .3, "chance")
    q("rs6", ("Stronger than the market", "Weaker than the market"), f"{abs(100 * r['rs6']):.0f} points {'ahead of' if r['rs6'] > 0 else 'behind'} the Nifty 500 over six months", .6, .3, "chance")
    q("slope", ("Long trend rising", "Long trend falling"), f"The average of the last 200 closes moved {pc(r['slope'], 1)} in a month" if r["slope"] == r["slope"] else "", .6, .3, "chance")
    q("up", ("Volume on rising days", "Volume on falling days"), f"{100 * r['up']:.0f}% of the shares traded in 50 sessions changed hands on days it rose", .6, .3, "chance")
    if r["busy"] >= 1.5:
        up.append({"k": "busy", "name": "More trading than usual", "text": f"{r['busy']:.1f} times its usual volume over the last five sessions", "place": None, "tested": None})
    if r["band"] <= .1 and r["near"] >= .85:
        up.append({"k": "band", "name": "A narrow range", "text": f"The closes of the last 40 sessions stayed within {100 * r['band']:.0f}% of each other", "place": None, "tested": None})
    fu, fd = [], []
    def g(k, name, text, flip, tested):
        v = p.get(k)
        if v is None or v != v:
            return
        v = 1 - v if flip else v
        (fu if v >= .6 else fd if v <= .3 else []).append({"k": k, "name": name[0] if v >= .5 else name[1], "text": text, "place": round(100 * v), "tested": tested})
    val = lambda k: r.get(k) if r.get(k) is not None and r.get(k) == r.get(k) else None
    if val("ps"):
        g("ps", ("Cheap for its sales", "Dear for its sales"), f"₹{r['ps']:.1f} of market value for each rupee of yearly sales", True, "double")
    if val("inst") is not None:
        g("inst", ("Few big owners yet", "Already widely owned"), f"Funds, insurers and foreign funds held {r['inst']:.0f}% at the last March filing", True, "double")
    if val("droce") is not None:
        g("droce", ("Returns on capital rising", "Returns on capital falling"), f"{abs(r['droce']):.0f} points {'higher' if r['droce'] > 0 else 'lower'} than three years before", False, "double")
    if val("past"):
        g("past", ("Sales have grown fast", "Sales have grown slowly"), f"Sales are {r['past']:.1f} times those of three years before", False, None)
    if val("cash") is not None:
        g("cash", ("Profit arrives as cash", "Little of its profit arrives as cash"), f"₹{r['cash']:.0f} of cash for every ₹100 of operating profit" if r["cash"] >= 0 else "Its operations used up cash last year", False, None)
    if val("debt") is not None:
        g("debt", ("Little debt", "More debt than most"), f"Borrowings are {r['debt']:.1f} times the owners' money", True, None)
    Q = RS.every(con).get(i) or {}
    if Q.get("sy") is not None:
        row = {"k": "quarter", "name": "Sales grew in the last quarter" if Q["sy"] > 0 else "Sales fell in the last quarter", "text": f"{Q['q']}: sales {'up' if Q['sy'] >= 0 else 'down'} {abs(Q['sy']):.0f}% on a year before", "place": None, "tested": None}
        (fu if Q["sy"] >= 10 else fd if Q["sy"] < 0 else []).append(row)
    k = CK.one(con, i)
    hits = [(CK.C[a][0], b["t"]) for a, b in (k or {}).get("f", {}).items() if b["hit"]]
    for name, t in hits[:4]:
        fd.append({"k": "check", "name": name, "text": t, "place": None, "tested": None})
    s = 100 * (r["c"] / r["high"] - 1)
    if r["week"] >= .12:
        dn.append({"k": "fast", "name": "It has run fast", "text": f"Up {100 * r['week']:.0f}% in five sessions", "place": None, "tested": None})
    if r["vol"] >= .5:
        dn.append({"k": "vol", "name": "It moves a lot", "text": f"Its price swings at a yearly rate of {100 * r['vol']:.0f}%, so a fall can be as quick as a rise", "place": None, "tested": None})
    return {"chart": [up, dn], "books": [fu, fd], "gap": r1(s), "checked": bool(k)}


def owners(con, i):
    """Every active fund that owns it: since when on file, the change over three months, and the move since the first month."""
    F, L, px = E.frame(con), E.funds(con), E.prices(con)
    n = F["at"].get(i)
    if n is None:
        return [], {}
    D, ms = F["D"], F["months"]
    d = D[D.i == n]
    first = B.mem(("bk_first", i, N.mark(B.HIST)), lambda: {})                   # kept for a later run over the older files
    t = BU.change(con, 3)
    t = {r.f: r for r in t[t.i == n].itertuples()}
    last, out = len(ms) - 1, []
    for f, g in d.groupby("f"):
        z = L[f]
        g = g.sort_values("m")
        if z["passive"] or g.m.iloc[-1] != last:
            continue
        m = list(g.m)
        k = len(m) - 1
        while k and m[k - 1] == m[k] - 1:
            k -= 1
        a = ms[m[k]]
        whole = m[k] == 0                                                       # already there when our monthly lists begin
        r = t.get(f)
        q0 = px[i].get(a) if i in px and a in px.index else None
        q1 = px[i].dropna().iloc[-1] if i in px else None
        out.append({"house": z["hname"], "kind": z["kind"], "fund": z["fund"], "who": [w for w, _ in z["who"][:2]], "w": r1(g.w.iloc[-1], 2), "cr": r1(g.v.iloc[-1], 0), "since": T.month(a), "whole": whole, "got": r1(100 * (q1 / q0 - 1), 0) if q0 and q1 and q0 == q0 else None,
                    "side": 0 if r is None or r.flow else int(r.side), "new": bool(r is not None and r.new)})
    return sorted(out, key=lambda r: -(r["cr"] or 0)), {"from": T.month(ms[0]), "to": T.month(ms[-1])}


def one(con, key, i):
    X = today_(con)
    f = B.facts(con).get(i)
    if not f:
        return {"found": False, "why": "We do not follow this company."}
    name = nm(con, i)
    if i not in X["rows"]:
        return {"found": False, "name": name, "why": f"{name} has less than a year of prices, or trades under ₹{THIN} crore on a usual day. The study leaves such shares out, so there is no chance to give."}
    r, S = X["rows"][i], study()
    h = [x for x in ohlc.read(con, i, "2022-06-01") if x[4]]
    c = np.array([x[4] for x in h], float)
    u = tech.sma(c, 200)
    s = slice(-380, None)
    past = []                                                                   # its own earlier breakouts
    lastj = -999
    for j in range(250, len(c)):
        if c[j] >= 1.0 * c[j - 250:j].max() and c[j] > c[j - 250:j].max():
            if j - lastj > 60:
                past.append({"on": T.day(h[j][0]), "c": r1(c[j], 0), "m3": r1(100 * (c[j + 63] / c[j] - 1), 0) if j + 63 < len(c) else None, "y1": r1(100 * (c[j + 250] / c[j] - 1), 0) if j + 250 < len(c) else None, "now": r1(100 * (c[-1] / c[j] - 1), 0)})
            lastj = j
    own, span = owners(con, i)
    by = BU.one(con, key, i, 3)
    why = [{"house": w["house"], "fund": w["fund"], "who": [a for a, _ in w["who"]], "on": w.get("on"), "cr": w["cr"], "why": [y[1] for y in w["why"] if y[0] != "flow"], "new": w["new"]} for w in by.get("rows", []) if w["side"] == 1 and not w["flow"]]
    d = DC.company(con, i)
    val = None                                                                  # what the page DCF cases gives on three of its own cases, against today's close
    if d.get("cases") and r["c"]:
        V = {k: DC.run(d, k) for k in ("hard", "past", "good")}
        val = {k: r1(100 * (v / r["c"] - 1), 0) for k, v in V.items() if v is not None and math.isfinite(v)} or None
    b = band(r["p"])
    sg = r["signs"]
    w = PT.mine(con, key).get(i)
    return {"found": True, "isin": i, "name": name, "sector": f["sector"], "on": T.day(X["on"]), "c": r1(r["c"], 2), "high": r1(r["high"], 2), "st": state(r), "p": round(100 * r["p"]), "band": b, "base": S["base"], "signs": [[k, *SIGNS[k], k in sg] for k in SIGNS] if sg is not None else None,
            "dbl": S["double"]["by"].get(str(len(sg))) if sg is not None else None, "all": S["double"]["all"], "why": reasons(con, i), "line": {"d": [x[0] for x in h[s]], "c": [r1(v, 2) for v in c[s]], "u": [None if v != v else r1(v, 2) for v in u[s]]}, "past": past[::-1][:8],
            "own": own, "span": span, "buyers": why, "say": by.get("say", []), "sellers": sum(1 for w_ in by.get("rows", []) if w_["side"] == -1), "story": by.get("story", []), "val": val, "w": r1(w, 2), "study": [T.month(S["double"]["from"]), T.month(S["double"]["to"]), T.month(S["test"])], "src": SRC}


def past(con):
    """Shares that rose four times or more since June 2022, when each first broke out, and which houses already owned it in June 2022."""
    def build():
        P = PT.every(con)
        L, FF = P["long"], P["F"]
        win = sorted((i for i in L if L[i]["m"] >= PT.BIG), key=lambda i: -L[i]["m"])
        start = f"{PT.MAIN}-06"
        rows = B.old("SELECT s.house, s.scheme, h.isin, p.weight_pct FROM scheme_month s JOIN position p ON p.sm = s.id JOIN share h ON h.id = p.share WHERE s.period = ? AND coalesce(s.kind, '') NOT IN ('Passive', 'Hybrid')", start)
        names = E.houses()
        nice = lambda h: names.get(h, names.get({"sbimf": "sbi_mf", "icicimf": "icici_mf"}.get(h, h), (h,)))[0]
        had, all_, funds = defaultdict(lambda: defaultdict(list)), defaultdict(set), defaultdict(set)
        for h, s, i, w in rows:
            if E.PASSIVE.search(s) or not i:
                continue
            funds[h].add(s)
            if i in L:
                all_[h].add(i)
                if L[i]["m"] >= PT.BIG:
                    had[i][h].append([s, r1(w, 2)])
        F, N_ = E.frame(con), E.funds(con)
        last = F["D"][F["D"].m == len(F["months"]) - 1]
        now = defaultdict(set)
        for f, n in zip(last.f, last.i):
            if not N_[f]["passive"]:
                now[F["shares"][n]].add(N_[f]["hname"])
        out = []
        for i in win:
            r = [x for x in ohlc.read(con, i, f"{PT.MAIN - 1}-05-01") if x[4]]
            c = np.array([x[4] for x in r], float)
            j = next((j for j in range(250, len(c)) if r[j][0] > start + "-30" and c[j] > c[j - 250:j].max()), None)
            own = sorted(({"house": nice(h), "funds": sorted(v, key=lambda x: -(x[1] or 0))[:3]} for h, v in had[i].items()), key=lambda x: -(x["funds"][0][1] or 0))
            out.append({"isin": i, "name": nm(con, i), "sector": FF[i][1], "m": r1(L[i]["m"]), "on": T.month(r[j][0][:7]) if j else None, "after": r1(c[-1] / c[j]) if j else None, "why": P["why"].get(i), "ps": r1(L[i]["x"].get("ps")), "inst": r1(L[i]["x"].get("inst"), 0), "had": own, "now": len(now[i])})
        seen = set().union(*all_.values())                                     # the list is today's, and small shares are on it because they rose: a house is fairly set only against shares some fund already owned
        base = 100 * len([i for i in win if i in seen]) / max(1, len(seen))
        H = [{"house": nice(h), "funds": len(funds[h]), "had": len(a), "won": int(sum(L[i]["m"] >= PT.BIG for i in a)), "names": [nm(con, i) for i in win if i in a][:12]} for h, a in all_.items() if len(a) >= 20]
        for h in H:
            h["rate"] = r1(100 * h["won"] / h["had"])
            se = math.sqrt(base / 100 * (1 - base / 100) / h["had"]) * 100
            h["sure"] = bool(abs(h["rate"] - base) > 1.96 * se)
        return {"found": True, "rows": out, "houses": sorted(H, key=lambda h: (-h["rate"], -h["won"])), "base": r1(base), "n": len(L), "seen": len(seen), "from": T.month(start), "to": T.month(P["to"]), "none": int(sum(not r["had"] for r in out)), "on": [len(all_), sum(map(len, funds.values()))], "src": SRC}
    return B.mem(("bk_past", OWN, N.mark(B.HIST), E.mark(), bars()), build)


SRC = [["Prices and volumes since January 2019", "NSE daily price files, adjusted for splits and bonuses", "https://www.nseindia.com/all-reports", "filed"], ["Accounts and who owns the company", "yearly filings as collected by Screener", "https://www.screener.in/", "outside"], ["Shares held", "month end portfolios published by each house", "filed"]]


def page(con, key, i=None):
    if not STUDY.exists():
        return {"found": False, "why": "The breakout study is not on this computer. Run scripts/breakout_study.py once."}
    if i == "past":
        return past(con)
    if i:
        return one(con, key, i)
    import front
    U = front.universe(con, key) if key in B.base(con)["schemes"] else {}
    W, S = PT.mine(con, key), study()
    rows = [{**r, "w": r1(W.get(r["isin"]), 2) or 0, "cat": r["isin"] in U} for r in board(con)]
    X = today_(con)
    return {"found": True, "on": T.day(X["on"]), "rows": rows, "left": len(B.facts(con)) - len(rows), "signs": {k: list(v) for k, v in SIGNS.items()}, "study": {**{k: S[k] for k in ("shares", "n", "base", "bands", "years", "double")}, "from": T.month(S["test"]), "to": T.month(S["to"]), "dfrom": T.month(S["double"]["from"]), "dto": T.month(S["double"]["to"])}, "src": SRC}


def _selftest(con=None):
    assert list(signs({"ps": .2, "inst": .7, "droce": .9}, .97).values()) == [True, True, False, True]
    r = [(f"2026-{n:04}", None, None, None, 100 + n, 10 + n % 3) for n in range(300)]
    f = figures(series(r, np.ones(300)), 299)
    assert f["near"] == 1 and f["age"] == 0 and f["up"] == 1
    assert abs(chance([0, 1, 0, 0, 0, 0], np.zeros((1, 5)))[0] - .5) < 1e-9
    if con is None or not STUDY.exists():
        return
    k = "s-uti-utitransportationandlogistics"
    d = page(con, k)
    assert d["found"] and len(d["rows"]) > 300 and all(0 <= r["p"] <= 100 for r in d["rows"])
    assert {r["st"] for r in d["rows"]} <= {"now", "close", "near", "far"}
    x = page(con, k, d["rows"][0]["isin"])
    assert x["found"] and x["own"] is not None and x["p"] == d["rows"][0]["p"]
    assert len(json.dumps(d)) < 900_000
    y = page(con, k, "past")
    assert y["rows"] and all(h["won"] <= h["had"] for h in y["houses"])


if __name__ == "__main__":
    import time
    con = sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True)
    t = time.time(); _selftest(con); print("ok", round(time.time() - t))
