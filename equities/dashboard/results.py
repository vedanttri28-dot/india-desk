"""Results season for one fund: what each company it holds just reported, what the share did, and what that did to the fund.

  whole(con, key)   the pop up's lists: every company with its newest quarter, and how many funds bought and sold it
  deals(con)        every change in every fund's holdings over the newest month, one line each
  lines(isin)       thirteen quarters of one company, line by line
  page(con, key)    every holding and benchmark name of the fund with its newest quarter, the fund's look-through profit growth beside its benchmark's, and who reports next

Quarters come from the saved accounts page, the reaction from NSE closes. Brokers' figure for the quarter is used only when our copy of it is older than the filing.
"""
import json
import sqlite3
import sys
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(ROOT / "scripts"),) if p not in sys.path]
import assume as A
import boat as B
import company as C
import dcf as D
import everybody as E_
import model as M
import notes as N
import today as T

OWN = N.mark(Path(__file__))
r1 = lambda v: None if v is None else round(v, 1)
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
ago = lambda q, n: f"{q[:3]} {int(q[4:]) - n}"
grow = lambda a, b: None if a is None or not b or b <= 0 else r1(100 * (a / b - 1))


def expected(sym, q, was, before=None):
    """What brokers expected for quarter q: sales in ₹ crore, from our newest copy taken before the filing. Used only when the vendor's year-ago figure is the one the company filed."""
    for d in sorted((p for p in C.EST.glob("20??-??-??") if not before or p.name < before), reverse=True):
        p = d / f"{sym}.json"
        if not p.exists():
            continue
        R = json.loads(p.read_text(encoding="utf-8")).get("revenue_estimate") or {}
        for k in ("0q", "+1q"):
            e = R.get(k) or {}
            if e.get("avg") and e.get("yearAgoRevenue") and was and abs(e["yearAgoRevenue"] / 1e7 / was - 1) < .04:
                return {"s": round(e["avg"] / 1e7), "n": int(e.get("numberOfAnalysts") or 0), "on": T.day(d.name)}
    return None


def after(con, i, q):
    """For a filing the reaction study has not reached: the day it came and the share's move, or None. A filing made in trading hours is measured over two sessions, that day and the next."""
    end = f"{q[4:]}-{MON.index(q[:3]) + 1:02d}"
    x = con.execute("SELECT min(announced_at) FROM company_financials WHERE isin = ? AND period_type = 'Q' AND line_item = 'revenue' AND substr(period_end, 1, 7) = ?", (i, end)).fetchone()[0]
    if not x:
        return None
    day = x[:10]
    said = con.execute("SELECT min(announced_at) FROM news_item WHERE isin = ? AND event_type = 'Outcome of Board Meeting' AND substr(announced_at, 1, 10) = ?", (i, day)).fetchone()[0] or x
    live = "09:00" <= said[11:16] < "15:30"
    try:
        with closing(sqlite3.connect(f"file:{(ROOT / 'data/ohlc.db').as_posix()}?mode=ro", uri=True)) as o:
            P = o.execute("SELECT date, c FROM ohlc WHERE isin = ? AND date >= date(?, '-10 day') AND c > 0 ORDER BY date LIMIT 20", (i, day)).fetchall()
            cut = o.execute("SELECT count(*) FROM action WHERE isin = ? AND date BETWEEN ? AND date(?, '+6 day') AND coalesce(factor, 1) <> 1", (i, day, day)).fetchone()[0]
    except sqlite3.Error:
        P, cut = [], 0
    was = [c for d, c in P if (d < day if live else d <= day)]
    nxt = [c for d, c in P if d > day]
    return {"at": day, "on": T.day(day), "raw1": r1(100 * (nxt[0] / was[-1] - 1)) if was and nxt and not cut else None, "d1": None, "d5": None, "big": False, "two": live}


def quarter(con, i, sym):
    """The newest quarter of one company beside a year before, or None."""
    q = D.tables(i).get("quarters")
    if not q:
        return None
    sales = q.get("Sales") or q.get("Revenue") or {}
    op = q.get("Operating Profit") or {}
    np_, cols = q.get("Net Profit") or {}, [c for c in q["_"] if c in sales]
    if len(cols) < 5 or cols[-1] not in np_:
        return None
    n = cols[-1]
    y, p = ago(n, 1), cols[-2]
    m = lambda c: r1(100 * op[c] / sales[c]) if c in op and sales.get(c) else None
    end = date(int(n[4:]), MON.index(n[:3]) + 1, 28).isoformat()
    L = C.reactions(con, i)
    R = next((r for r in L if r["q"] == n), None) or next((r for r in L if not r["q"] and end < r["at"] < (date.fromisoformat(end) + timedelta(days=75)).isoformat()), None)
    R = R or after(con, i, n)
    oi = q.get("Other Income") or {}
    odd = None
    if n in oi and y in oi and y in np_:                                        # a gain or loss outside the business that is bigger than half the profit it sits in
        big = max((n, y), key=lambda c: abs(oi[c]))
        if abs(oi[big]) > .5 * abs(np_[big]) and abs(oi[n] - oi[y]) > .4 * max(abs(np_[n]), abs(np_[y])):
            odd = {"q": big, "v": round(oi[big])}
    return {"q": n, "s": sales[n], "sy": grow(sales[n], sales.get(y)), "sq": grow(sales[n], sales.get(p)), "m": m(n), "my": None if m(n) is None or m(y) is None else r1(m(n) - m(y)), "np": np_[n], "npy": np_.get(y), "ny": grow(np_[n], np_.get(y)),
            "op": op.get(n), "opy": op.get(y), "odd": odd, "trend": [sales[c] for c in cols[-9:]], "ptrend": [np_.get(c, 0) for c in cols[-9:]], "at": R and R["at"], "on": R and R["on"], "d1": R and R["d1"], "d5": R and R["d5"], "raw": R and R["raw1"], "big": bool(R and R["big"]), "two": bool(R and R.get("two")),
            "exp": expected(sym, n, sales.get(y), R["at"]) if R and sym else None, "year": sales.get(f"{n[:3]} {int(n[4:]) - 1}")}


def told(r):
    """One plain sentence on what stood out."""
    s, m, n = r["sy"], r["my"], r["ny"]
    if s is None:
        return ""
    a = f"Sales {'rose' if s >= 0 else 'fell'} {abs(s):.0f}%"
    if r["np"] < 0:
        b = f"it lost ₹{abs(r['np']):,.0f} crore" + (", a smaller loss than a year before" if (r["npy"] or 0) < r["np"] else ", after a profit a year before" if (r["npy"] or 0) > 0 else "")
    elif (r["npy"] or 0) <= 0 and r["npy"] is not None:
        b = "it turned a loss into a profit"
    elif n is not None:
        b = f"profit {'rose' if n >= 0 else 'fell'} {abs(n):.0f}%"
    else:
        b = ""
    c = f"It kept ₹{abs(m):.1f} {'more' if m > 0 else 'less'} of every ₹100 of sales than a year before" if m is not None and abs(m) >= .5 else "It kept about the same share of sales as a year before" if m is not None else ""
    o = r.get("odd")
    d = f"The profit figures are bent by ₹{abs(o['v']):,} crore of {'gains' if o['v'] > 0 else 'losses'} outside its business in {o['q']}" if o else ""
    return ". ".join(x for x in ((a + (f" and {b}" if b else "")), c, d) if x) + "."


def kind(r):
    if r["sy"] is None or r["my"] is None:
        return "other"
    return "both" if r["sy"] > 0 and r["my"] >= 0 else "less" if r["sy"] > 0 else "fell"


def every(con):
    """isin -> newest quarter, for all companies with accounts. The same for every fund, so worked out once."""
    def build():
        sym = {i: s for i, s in con.execute("SELECT isin, alias FROM entity_alias WHERE alias_type = 'nse_symbol'")}
        cap = dict(con.execute("SELECT isin, mcap_cr FROM valuation_snapshot"))
        out = {}
        for i in B.facts(con):
            q = quarter(con, i, sym.get(i, ""))
            if q:
                out[i] = {**q, "sym": sym.get(i, ""), "cap": cap.get(i) or (A.book(i) or {}).get("cap"), "say": told(q), "kind": kind(q)}
        return out
    est = max((p.name for p in C.EST.glob("20??-??-??")), default="")
    return B.mem(("results", OWN, est, A.BOOK.stat().st_mtime_ns, M.mark(con), date.today().isoformat()), build)


def through(rows, k, season):
    """Operating profit behind ₹100 of the fund now and a year before: each holding's share of its company's quarter. Gains outside the business are left out, and so are lenders, who have no such line."""
    now = was = part = 0
    for r in rows:
        if r[k] and r["q"] == season and r["cap"] and r["op"] is not None and r["opy"] is not None:
            x = r[k] / r["cap"]
            now, was, part = now + x * r["op"], was + x * r["opy"], part + r[k]
    return {"g": grow(now, was), "part": r1(part)} if part >= 30 else None


def page(con, key):
    import front as F
    import mine
    if key not in B.base(con)["schemes"]:
        return {"found": False, "why": "Choose a fund first."}
    E, f = every(con), B.facts(con)
    S = mine.season(con, key, {})
    if not S.get("found"):
        return {"found": False, "why": "We hold no portfolio file for this fund."}
    nx = {r["isin"]: r for r in S["rows"]}
    rows = []
    for i, n in nx.items():
        q = E.get(i)
        if q and (n["w"] or n["b"]):
            d = q["raw"] if q["raw"] is not None else None
            rows.append({"isin": i, "name": N.person(i, con) or f[i]["name"], "sector": f[i]["sector"], "w": n["w"] or 0, "b": n["b"] or 0, **{k: v for k, v in q.items() if k not in ("sym", "year")}, "hit": None if d is None or not n["w"] else round(n["w"] * d / 100, 3)})
    if not rows:
        return {"found": False, "why": "We hold no quarterly figures for the companies in this fund."}
    season = max((r["q"] for r in rows), key=lambda q: date(int(q[4:]), MON.index(q[:3]) + 1, 1))
    held = [r for r in rows if r["w"]]
    now = [r for r in held if r["q"] == season]
    a, b = through(rows, "w", season), through(rows, "b", season)
    say = [f"{len(now)} of the {len(held)} companies you hold have reported the {season} quarter. {sum((r['sy'] or 0) > 0 for r in now)} grew sales and {sum(r['kind'] == 'both' for r in now)} of them also kept more of each ₹100."]
    if a and b and a["g"] is not None and b["g"] is not None:
        say.append(f"The operating profit behind your fund {'grew' if a['g'] >= 0 else 'shrank'} {abs(a['g']):.0f}% in a year. Behind the benchmark it {'grew' if b['g'] >= 0 else 'shrank'} {abs(b['g']):.0f}%.")
    hit = sum(r["hit"] or 0 for r in now)
    ahead = []
    for i, n in nx.items():
        if n["next"] and n["days"] is not None and (n["w"] or n["b"]):
            q = E.get(i)
            want = None
            if q:
                mo, y = q["q"][:3], int(q["q"][4:])
                k = ("Mar", "Jun", "Sep", "Dec").index(mo) if mo in ("Mar", "Jun", "Sep", "Dec") else None
                if k is not None:
                    nq = f"{('Mar', 'Jun', 'Sep', 'Dec')[(k + 1) % 4]} {y + (k == 3)}"
                    was = (D.tables(i)["quarters"].get("Sales") or D.tables(i)["quarters"].get("Revenue") or {}).get(ago(nq, 1))
                    want = expected(q["sym"], nq, was)
                    want = want and {**want, "q": nq, "g": grow(want["s"], was)}
            ahead.append({"isin": i, "name": N.person(i, con) or f[i]["name"], "w": n["w"] or 0, "b": n["b"] or 0, "on": n["next"], "sure": bool(n["sure"]), "days": n["days"], "want": want})
    ahead.sort(key=lambda r: (r["days"], -r["w"]))
    out = {"found": True, "name": S["name"], "season": season, "say": say, "mine": a, "bench": b, "hit": round(hit, 2), "rows": sorted(rows, key=lambda r: (r["q"] != season, -max(r["w"], r["b"]))), "ahead": ahead, "last": max((r["at"] for r in held if r["at"]), default=""),
           "src": [["Quarterly figures", "company filings as collected by Screener", "https://www.screener.in", "outside"], ["Filing dates", "NSE", "https://www.nseindia.com/companies-listing/corporate-filings-financial-results", "filed"], ["Reaction", "NSE closes, against the other shares of its industry", "ours"], ["Brokers' sales for a quarter", "Yahoo averages, our own dated copy", "outside"]]}
    T.assert_plain(out, skip=C.SKIP + ("url", "src", "at", "last", "kind"))
    return out


LINES = ("Sales", "Revenue", "Expenses", "Operating Profit", "Financing Profit", "OPM %", "Financing Margin %", "Other Income", "Interest", "Depreciation", "Profit before tax", "Tax %", "Net Profit", "EPS in Rs", "Gross NPA %", "Net NPA %")


def lines(con, i):
    q = D.tables(i).get("quarters") if i in B.facts(con) else None
    if not q:
        return {"found": False, "why": "No quarterly figures on file."}
    return {"found": True, "q": q["_"], "rows": [[k, [q[k].get(c) for c in q["_"]]] for k in LINES if isinstance(q.get(k), dict) and q[k]]}


def deals(con):
    """Nothing is left out for being small: a change under 3% of the holding is marked 0 and the page says what that means. Houses that print weights only have no share counts, so no line."""
    import buyers as BU
    def build():
        t, F, L, f = BU.change(con, 1), E_.frame(con), E_.funds(con), B.facts(con)
        t = t[t.d.notna() & (t.d != 0) & t.exact]
        fs, cs = sorted(set(t.f)), sorted(set(t.i))
        fa, ca = {x: n for n, x in enumerate(fs)}, {x: n for n, x in enumerate(cs)}
        rows = [[fa[r.f], ca[r.i], 2 if r.flow else int(r.side), BU.r1(r.cr), "new" if r.new else "out" if r.out else None if not r.q0 or r.q0 != r.q0 else BU.r1(100 * r.d / r.q0), BU.r2(r.w0), BU.r2(r.w1)] for r in t.itertuples()]
        rows.sort(key=lambda r: -abs(r[3] or 0))
        ms = F["months"]
        own = dict(con.execute("SELECT isin, max(name) FROM fund_position WHERE period = ? OR period = ? GROUP BY isin", (ms[-2], ms[-1])))       # smaller companies, whose accounts we do not hold, go by the name in the funds' files
        who = lambda i: N.person(i, con) or (f[i]["name"] if i in f else str(own.get(i) or i).strip())
        return {"found": True, "from": T.month(ms[-2]), "to": T.month(ms[-1]), "funds": [[L[x]["hname"], L[x]["fund"], 0 if L[x]["passive"] else 1] for x in fs], "shares": [[F["shares"][x], who(F["shares"][x]), int(F["shares"][x] in f)] for x in cs], "rows": rows}
    return B.mem(("results_deals", OWN, E_.mark(), M.mark(con)), build)


def whole(con, key):
    """Every company that has filed, whether the fund holds it or not."""
    p = page(con, key)
    if not p["found"]:
        return p
    d, f, mine_ = deals(con), B.facts(con), {r["isin"]: r for r in p["rows"]}
    act, n = {x for x, z in enumerate(d["funds"]) if z[2]}, {}
    for a, c, side, cr, *_ in d["rows"]:
        if a in act:
            k = n.setdefault(d["shares"][c][0], [0, 0, 0.0])
            k[0] += side > 0
            k[1] += side < 0
            k[2] += cr or 0
    rows = []
    for i, q in every(con).items():
        r = mine_.get(i) or {"isin": i, "name": N.person(i, con) or f[i]["name"], "sector": f[i]["sector"], "w": 0, "b": 0, **{k: v for k, v in q.items() if k not in ("sym", "year")}, "hit": None}
        t = n.get(i, [0, 0, 0.0])
        rows.append({**r, "buy": t[0], "sell": t[1], "net": r1(t[2])})
    return {"found": True, "season": p["season"], "month": d["to"], "rows": sorted(rows, key=lambda r: -(r["cap"] or 0))}


def _selftest(con=None):
    b = {"sy": 12.0, "my": -1.2, "np": 50, "npy": 60, "ny": -16.7}
    assert told(b) == "Sales rose 12% and profit fell 17%. It kept ₹1.2 less of every ₹100 of sales than a year before." and kind(b) == "less"
    assert "smaller loss" in told({**b, "np": -5, "npy": -9}) and "turned a loss" in told({**b, "npy": -9})
    R = [{"w": 50, "b": 0, "q": "Sep 2026", "cap": 100, "op": 12, "opy": 10}, {"w": 50, "b": 0, "q": "Sep 2026", "cap": 200, "op": 10, "opy": 10}]
    assert through(R, "w", "Sep 2026") == {"g": 13.3, "part": 100} and through(R, "b", "Sep 2026") is None      # 6 + 2.5 now, 5 + 2.5 then
    if con is None:
        return
    d = page(con, "s-uti-utitransportationandlogistics")
    assert d["found"] and len(d["rows"]) > 30 and d["season"][:3] in ("Mar", "Jun", "Sep", "Dec")
    w, x = whole(con, "s-uti-utitransportationandlogistics"), deals(con)
    assert len(w["rows"]) == len(every(con)) and sum(r["w"] > 0 for r in w["rows"]) == sum(r["w"] > 0 for r in d["rows"])      # nobody is left off
    assert len(x["rows"]) > 5000 and all(0 <= r[0] < len(x["funds"]) and 0 <= r[1] < len(x["shares"]) and (r[3] or 0) * (1 if r[2] >= 0 else -1) >= 0 for r in x["rows"] if r[2])
    assert len(lines(con, "INE002A01018")["q"]) >= 9 and not lines(con, "INE000000000")["found"]


if __name__ == "__main__":
    _selftest(sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True))
    print("ok")
