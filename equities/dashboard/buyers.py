"""Everyone buying a share, and what the files say about why.

  page(con, key, None, span)    the shares most bought by active funds, insurers and pension funds over 1, 3, 6 or 12 months, index funds left out
  page(con, key, isin, span)    one share: every buyer and seller, and for each buyer what is known: does it fit the manager's habit, was it bought after a fall, was the whole sector bought

Nobody files a reason. What is shown is evidence beside each purchase, and the page says so.
"""
import sqlite3
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(ROOT / "scripts"),) if p not in sys.path]
import boat as B
import company as C
import dcf as DC
import everybody as E
import habits as H
import notes as N
import results as RS
import today as T

OWN = N.mark(Path(__file__))
SPANS, STEP = (1, 3, 6, 12), .03                                                 # a change under 3% of the holding is money flowing in and out, not a decision
r1 = lambda v: None if v is None or v != v else round(float(v), 1)
r2 = lambda v: None if v is None or v != v else round(float(v), 2)


def change(con, span):
    """One row for each fund and share held at either end of the span: shares and weight then and now, and the ₹ crore the change is worth at the newest close."""
    import numpy as np
    def build():
        F, px = E.frame(con), E.prices(con)
        D, ms = F["D"], F["months"]
        b = len(ms) - 1
        a = max(0, b - span)
        x, y = D[D.m == a].set_index(["f", "i"])[["q", "w"]], D[D.m == b].set_index(["f", "i"])[["q", "w", "v"]]
        t = x.join(y, how="outer", lsuffix="0", rsuffix="1").reset_index()
        both = set(D.f[D.m == a]) & set(D.f[D.m == b])                          # a fund that was not on file then has not bought everything since
        cut = {n for n, k in enumerate(F["funds"]) if {(k, ms[a]), (k, ms[b])} & E.gaps()}      # its list was cut short at one end: a name that appears is not a purchase
        t = t[t.f.isin(both - cut)]
        L = E.funds(con)
        t["act"] = ~t.f.map({n: z["passive"] for n, z in enumerate(L)})
        t["exact"] = t.f.map({n: z["house"] not in E.PARTIAL for n, z in enumerate(L)})
        last = px.loc[[m for m in px.index if m <= ms[b]][-1]].reindex(F["shares"]).to_numpy("float64")
        t["p"] = last[t.i]
        cnt = t.q0.notna() | t.q1.notna()
        q0, q1 = t.q0.where(t.q0.notna(), np.where(t.w0.isna(), 0, np.nan)), t.q1.where(t.q1.notna(), np.where(t.w1.isna(), 0, np.nan))
        t["d"] = np.where(cnt, q1 - q0, np.nan)
        t["cr"] = t.d * t.p / 1e7
        big = t.d.abs() > STEP * np.maximum(q0, q1)
        t["side"] = np.where(cnt & big & (t.d > 0), 1, np.where(cnt & big & (t.d < 0), -1, 0))
        t["pc"] = np.where((q0 > 0) & (q1 > 0), q1 / q0.where(q0 > 0) - 1, np.nan)
        mid = t.groupby("f").pc.transform("median")
        t["flow"] = (t.side == 1) & t.pc.notna() & (mid >= STEP) & (t.pc <= 1.5 * mid)        # it bought a little of nearly everything: new money, not a choice
        first = px.loc[:ms[a]].iloc[-1].reindex(F["shares"]).to_numpy("float64")
        t["listed"] = np.isnan(first[t.i])                                     # no price at the start: it came to the market, or out of another company, since
        t["new"], t["out"] = (t.side == 1) & (q0 == 0), (t.side == -1) & (q1 == 0)
        return t
    return B.mem(("buyers_change", OWN, E.mark(), span), build)


def board(con, key, span):
    """Every share with its buyers and sellers counted, once for all funds."""
    def build():
        t, F = change(con, span), E.frame(con)
        t = t[t.act & t.cr.notna()]
        L = E.funds(con)
        g = t.assign(buy=(t.side == 1) & ~t.flow, flow=t.flow, sell=t.side == -1, h=t.f.map({n: z["house"] for n, z in enumerate(L)})).groupby("i")
        z = g.agg(cr=("cr", "sum"), buy=("buy", "sum"), flow=("flow", "sum"), listed=("listed", "first"), sell=("sell", "sum"), new=("new", "sum"), out=("out", "sum"))
        hs = t[(t.side == 1) & ~t.flow].assign(h=t.f.map({n: z["house"] for n, z in enumerate(L)})).groupby("i").h.nunique()
        f = B.facts(con)
        return [{"isin": F["shares"][i], "name": N.person(F["shares"][i], con) or f[F["shares"][i]]["name"], "sector": f[F["shares"][i]]["sector"], "size": f[F["shares"][i]]["size"], "cr": r1(r.cr), "buy": int(r.buy), "flow": int(r.flow), "listed": bool(r.listed), "sell": int(r.sell), "new": int(r.new), "out": int(r.out), "houses": int(hs.get(i, 0))}
                for i, r in z.iterrows() if F["shares"][i] in f and r.buy + r.sell >= 1]
    return B.mem(("buyers_board", OWN, E.mark(), span, date.today().isoformat()), build)


def moved(con, isin, month, back=3):
    """Change of a share over the months before `month`, and the middle share's."""
    px = E.prices(con)
    a, b = B.back(month, back + 1), B.back(month, 1)
    if isin not in px or a not in px.index or b not in px.index:
        return None
    r = px.loc[b] / px.loc[a] - 1
    return None if r[isin] != r[isin] else (100 * float(r[isin]), 100 * float(r.median()))


join = lambda L: L[0] if len(L) == 1 else ", ".join(L[:-1]) + " and " + L[-1]


def when(D, f, i, lo):
    """The month in which most of the shares were bought."""
    d = D[(D.i == i) & (D.f == f)].sort_values("m")
    q = dict(zip(d.m, d.q))
    steps = {m: q[m] - q.get(m - 1, 0) for m in q if m > lo and q[m] == q[m]}
    return max(steps, key=steps.get) if steps and max(steps.values()) > 0 else None


def story(con, isin, d0, sym):
    """What was public about the company while they bought: dated facts only."""
    out = []
    L, new = C.reactions(con, isin), RS.every(con).get(isin) or {}
    if new.get("at") and not any(r["at"] == new["at"] for r in L):               # the reaction study has not reached this filing
        L = [{"at": new["at"], "on": new["on"], "q": new["q"], "yoy": new["sy"], "raw1": new["raw"]}, *L]
    for r in L:
        if r["at"] >= d0:
            g = "" if r["yoy"] is None else f"Sales {'up' if r['yoy'] >= 0 else 'down'} {abs(r['yoy']):.0f}% on a year before. "
            out.append({"at": r["at"], "on": r["on"], "kind": "Results", "text": f"{r['q'] or 'Quarter'} results. {g}" + ("" if r["raw1"] is None else f"The share moved {r['raw1']:+.1f}% that day.".replace("-", "−"))})
    who = defaultdict(lambda: [0.0, 0, set()])
    for side, pct, at, h, m in con.execute("SELECT side, pct, announced_at, holder, mode FROM holder_trade WHERE isin = ? AND promoter = 1 AND announced_at >= ? AND mode LIKE '%arket%'", (isin, d0)):
        k = who[at[:7], side]
        k[0] += pct or 0; k[1] += 1; k[2].add(h)
    for (m, side), (pct, n, hs) in who.items():
        if pct >= .05:
            out.append({"at": m + "-28", "on": T.month(m), "kind": "Promoters", "text": f"Promoters {'bought' if side == 'buy' else 'sold'} {pct:.2f}% of the company in the open market."})
    for k, d, x in con.execute("SELECT kind, effective_at, detail FROM mechanical_event WHERE isin = ? AND effective_at >= ? AND kind IN ('bonus', 'split', 'rights', 'demerger')", (isin, d0)):
        out.append({"at": d, "on": T.day(d), "kind": "Share count", "text": (x or k)[:140]})
    return sorted(out, key=lambda r: r["at"], reverse=True)[:14]


def owners(isin):
    """Foreign funds, domestic funds and promoters: share of the company now, a quarter ago and a year ago."""
    t = DC.tables(isin).get("shareholding") or {}
    c = t.get("_", [])
    return {"cols": [c[-1], c[-2], c[-5]], "rows": [[n, *[t[k].get(x) for x in (c[-1], c[-2], c[-5])]] for k, n in (("Promoters", "Promoters"), ("FIIs", "Foreign funds"), ("DIIs", "Indian funds and insurers"), ("Public", "Everyone else")) if k in t]} if len(c) >= 5 else None


def deals(con, isin, d0):
    """Named buyers in bulk and block deals, each trade once."""
    seen, out = set(), []
    for d, k, c, s, q, p in con.execute("SELECT deal_date, kind, client, side, sum(qty), sum(qty * price) / sum(qty) FROM large_deal WHERE isin = ? AND deal_date >= ? AND kind IN ('bulk', 'block') GROUP BY 1, 2, 3, 4 ORDER BY deal_date DESC, kind", (isin, d0)):
        if (d, c, s) not in seen:
            seen.add((d, c, s)); out.append([T.day(d), c.title() if c.isupper() else c, "Bought" if s == "BUY" else "Sold", r1(q * p / 1e7)])
    net = defaultdict(float)
    for d, c, s, v in out:
        net[d, c] += v if s == "Bought" else -v
    return [x for x in out if abs(net[x[0], x[1]]) >= .5 * x[3]][:20]                # bought and sold the same day is a trader, not an owner


def one(con, key, isin, span):
    F, L, t, x = E.frame(con), E.funds(con), change(con, span), H.every(con)
    f = B.facts(con)
    name = N.person(isin, con) or (f[isin]["name"] if isin in f else isin)
    i = F["at"].get(isin)
    if i is None:
        return {"found": False, "why": f"No fund, insurer or pension fund on file has owned {name} in the last 14 months."}
    ms, D = F["months"], F["D"]
    lo = max(0, len(ms) - 1 - span)
    g = t[(t.i == i) & t.act]
    sec = f.get(isin, {}).get("sector")
    same = {n for n, s in enumerate(F["shares"]) if s != isin and f.get(s, {}).get("sector") == sec}
    place = {c: r1(v) for c, v in x["R"].loc[isin].items() if v == v} if isin in x["R"].index else {}
    near = {}
    rows = []
    sect = t[t.i.isin(same) & t.act]
    sb = sect[sect.side == 1].groupby("f").size()
    sh = sect[(sect.w0.notna()) | (sect.w1.notna())].groupby("f").size()
    for r in g[g.side != 0].itertuples():
        z = L[r.f]
        k = f"{z['house']}|"
        row = {"house": z["hname"], "kind": z["kind"], "fund": z["fund"], "who": [[n, k + n if k + n in x["P"] else None] for n, _ in z["who"][:2]], "cr": r1(r.cr), "w": r2(r.w1), "side": int(r.side), "new": bool(r.new), "out": bool(r.out), "flow": bool(r.flow), "pct": None if r.new or not r.q0 else round(100 * r.d / r.q0), "why": []}
        if r.side == 1 and r.flow:
            row["why"].append(["flow", "Bought a little of nearly everything it owns, which looks like new money being put to work"])
        elif r.side == 1:
            hab = [c for n, _ in z["who"] for c in (x["P"].get(k + n) or {}).get("top", [])]
            fit = [c for c in dict.fromkeys(hab) if place.get(c, 0) >= 65]
            if fit:
                row["why"].append(["habit", f"Fits the manager's habit: {' and '.join(H.M[c][1][0].lower() + H.M[c][1][1:] for c in fit[:2])}", fit])
            m = when(D, r.f, i, lo)
            if m is not None:
                row["on"] = T.month(ms[m])
                if m not in near:
                    near[m] = moved(con, isin, ms[m])
                v = near[m]
                if v and abs(v[0] - v[1]) >= 5:
                    d = v[0] - v[1]
                    row["why"].append(["fall" if d < 0 else "rise", f"Bought after it {'fell behind' if d < 0 else 'ran ahead of'} the middle share by {abs(d):.0f} points in three months"])
            n, of = int(sb.get(r.f, 0)), int(sh.get(r.f, 0))
            if n >= 3 and n >= .5 * of:
                row["why"].append(["sector", f"Bought {n} of its {of} other {sec.lower() if sec else 'sector'} shares too, so this may be a view on the industry"])
        rows.append(row)
    rows.sort(key=lambda r: -r["cr"])
    only = []                                                                    # houses that print weights only
    w = g[(g.q0.isna() & g.q1.isna()) & g.w1.notna()]
    short = {k.split("|")[0] for k, m in E.gaps() if m == ms[lo]}                 # one cut list makes the house's other first sightings doubtful too
    for r in w.itertuples():
        z = L[r.f]
        if r.exact and (r.w0 != r.w0 and z["house"] not in short or r.w1 > r.w0 * 1.15):
            only.append([z["hname"], z["fund"], r2(r.w0), r2(r.w1)])
    buy, sell, flow = [r for r in rows if r["side"] == 1 and not r["flow"]], [r for r in rows if r["side"] == -1], [r for r in rows if r["flow"]]
    say, n = [], len(buy)
    yrs = f"{'the last month' if span == 1 else f'{span} months'}"
    if rows:
        say.append(f"{n} active funds chose to buy {name} in {yrs} and {len(sell)} sold." + (f" Another {len(flow)} bought a little of everything as money came in." if flow else "") + f" The net change is worth {'−' if sum(r['cr'] for r in rows) < 0 else ''}₹{abs(sum(r['cr'] for r in rows)):,.0f} crore at the newest month end price.")
    cnt = lambda k: sum(any(y[0] == k for y in r["why"]) for r in buy)
    if n >= 4:
        W = [(cnt("habit"), "bought something that fits the manager's habit"), (cnt("fall"), "bought after it had fallen behind"), (cnt("rise"), "bought after it had run ahead"), (cnt("sector"), "were buying the whole sector")]
        W = [(a, b) for a, b in sorted(W, reverse=True) if a >= max(2, .2 * n)]
        if W:
            say.append(f"Of the buyers, {join([f'{a} {b}' for a, b in W[:3]])}.")
        ff = defaultdict(int)
        for r in buy:
            for y in r["why"]:
                if y[0] == "habit":
                    for c in y[2]:
                        ff[c] += 1
        if ff and (c := max(ff, key=ff.get)) and ff[c] >= 3:
            say.append(f"The habit they share most is {H.M[c][1][0].lower() + H.M[c][1][1:]}, and {name} stands ahead of {place[c]:.0f}% of its sector on that.")
    d0 = ms[lo] + "-28"
    u = B.base(con)["schemes"].get(key)
    mine = next((r for r in t[(t.i == i)].itertuples() if u and L[r.f]["house"] == u["house"] and B.FP.norm(L[r.f]["fund"]) in key), None)
    return {"found": True, "isin": isin, "name": name, "sector": sec, "span": span, "listed": bool(len(g) and g.listed.iloc[0]), "from": T.month(ms[lo]), "to": T.month(ms[-1]), "say": say, "rows": rows, "only": sorted(only, key=lambda r: -(r[3] or 0))[:40], "place": [[c, H.M[c][1], place[c]] for c in H.M if c in place], "story": story(con, isin, d0, f.get(isin, {}).get("symbol")), "owners": owners(isin), "deals": deals(con, isin, d0),
            "mine": None if mine is None else {"w0": r2(mine.w0), "w1": r2(mine.w1), "side": int(mine.side)}, "holders": int(((t.i == i) & t.act & t.w1.notna()).sum()), "src": SRC}


SRC = [["Shares held", "month end portfolios published by each house", "filed"], ["Insider and promoter trades", "NSE filings", "https://www.nseindia.com/companies-listing/corporate-filings-insider-trading", "filed"], ["Bulk and block deals", "NSE", "https://www.nseindia.com/report-detail/display-bulk-and-block-deals", "filed"], ["Who owns the company", "quarterly filings as collected by Screener", "https://www.screener.in", "outside"], ["Habits and places", "sums on the above", "ours"]]


def page(con, key, isin=None, span=3):
    span = span if span in SPANS else 3
    if not E.files():
        return {"found": False, "why": "The portfolios of the other houses are not on this computer."}
    if isin:
        return one(con, key, isin, span)
    F, R = E.frame(con), board(con, key, span)
    import front
    U = {}
    if key in B.base(con)["schemes"]:
        u = front.universe(con, key)
        U = u if isinstance(u, dict) else {}
    import mine as MI, pm
    un = pm.unit(con, key, None)
    W = MI.ours(con, un, 0) if un else {}
    rows = [{**r, "w": r2(W.get(r["isin"], (0, 0))[0]) or 0, "b": r2(W.get(r["isin"], (0, 0))[1]) or 0, "near": r["isin"] in U} for r in R]
    ms = F["months"]
    L = E.funds(con)
    live = {k: len({z["house"] for z in L if z["kind"] == k}) for k in E.KINDS}
    return {"found": True, "span": span, "from": T.month(ms[max(0, len(ms) - 1 - span)]), "to": T.month(ms[-1]), "rows": sorted(rows, key=lambda r: -r["cr"]), "houses": live, "cut": len([1 for k in F["funds"] if {(k, ms[max(0, len(ms) - 1 - span)]), (k, ms[-1])} & E.gaps()]), "funds": len(set(change(con, span).query("act").f)), "src": SRC}


def _selftest(con=None):
    assert SPANS[1] == 3
    if con is None or not E.files():
        return
    d = page(con, "s-uti-utitransportationandlogistics", "INE101A01026", 3)
    assert d["found"] and d["rows"] and all(r["cr"] >= 0 for r in d["rows"] if r["side"] == 1)
    b = page(con, "s-uti-utitransportationandlogistics", None, 3)
    assert len(b["rows"]) > 400
    m = next(r for r in b["rows"] if r["isin"] == "INE101A01026")
    assert m["buy"] == sum(r["side"] == 1 and not r["flow"] for r in d["rows"])                       # the board and the page count the same buyers


if __name__ == "__main__":
    _selftest(sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True))
    print("ok")
