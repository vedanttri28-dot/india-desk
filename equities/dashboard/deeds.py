"""What companies and their promoters did with the shares: buybacks, dividends, bonuses, splits, rights, placements, preferential issues, open offers, and promoters buying and selling.

  feed       every one of them, newest first, with the filing
  study      what the share did after each kind, against the middle share of its own sector. Counted from the month end after the news, so a reader could have had it
  promoters  who raised or cut, and the test: did a rise in their holding come before better sales, a better industry, or a better share

  page(con, key)          page(con, key, isin)
"""
import json
import math
import re
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(ROOT / "scripts"),) if p not in sys.path]
import boat as B
import dcf as DC
import everybody as E
import notes as N
import patterns as PT
import today as T

OWN, FILE = N.mark(Path(__file__)), ROOT / "config/deeds.json"
KIND = {  # kind: (name, what it is)
    "up": ("Promoters raised their stake", "by one point or more in a year"), "down": ("Promoters cut their stake", "by one point or more in a year"), "pbuy": ("Promoters bought in the market", "0.1% of the company or more in a month"), "psell": ("Promoters sold in the market", "0.1% of the company or more in a month"),
    "buyback": ("Buyback", "the company buys its own shares and cancels them"), "dividend": ("Dividend", "cash paid to owners"), "bonus": ("Bonus shares", "more shares, same company"), "split": ("Share split", "more shares, same company"),
    "placement": ("New shares to big investors", "a qualified institutional placement"), "preferential": ("New shares to chosen buyers", "a preferential issue or warrants"), "rights": ("Rights issue", "new shares offered to owners first"), "offer": ("Open offer", "a buyer taking control must offer to buy from everybody"), "demerger": ("Business split off", "owners get shares in a new company")}
ASK = ("up", "down", "pbuy", "psell", "buyback", "placement", "preferential", "rights", "offer", "bonus", "split")
r1 = lambda v, n=1: None if v is None or v != v else round(float(v), n)


def every(con):
    """[{k, isin, on, to, say, url, n, price, cr}] newest first."""
    def build():
        F, out = B.facts(con), []
        for k, i, a, z, say, url, n, p, cr in json.loads(FILE.read_text(encoding="utf8"))["rows"] if FILE.exists() else []:
            say = re.sub(r"\s*at its (?:meeting|rights).*$", "", say).strip(" .")
            out.append({"k": k, "isin": i, "on": a, "to": z, "say": words(k, say, n, p, cr), "url": url})
        for i, k, d, t, u in con.execute("SELECT isin, kind, effective_at, detail, source_url FROM mechanical_event WHERE kind IN ('dividend', 'bonus', 'split', 'demerger', 'rights')"):
            t = re.sub(r"\s*\| record.*$", "", t or "")
            if k == "rights" and any(r["k"] == "rights" and r["isin"] == i and abs(gap(r["on"], d)) < 250 for r in out):
                continue
            out.append({"k": k, "isin": i, "on": d[:10], "to": d[:10], "say": plain(k, t), "url": "https://www.nseindia.com/companies-listing/corporate-filings-actions", "ex": True})
        out = [r for r in out if r["isin"] in F]
        out.sort(key=lambda r: r["to"], reverse=True)
        return out
    return B.mem(("deeds", OWN, N.mark(FILE) if FILE.exists() else 0), build)


def gap(a, b):
    from datetime import date
    return (date.fromisoformat(a[:10]) - date.fromisoformat(b[:10])).days


def words(k, say, n, p, cr):
    num = lambda v: f"{v / 1e7:,.2f} crore" if v >= 1e7 else f"{v / 1e5:,.1f} lakh" if v >= 1e5 else f"{v:,.0f}"
    got = [f"{num(n)} {'warrants or shares' if k == 'preferential' else 'shares'}" if n else "", f"at ₹{p:,.0f} each" if p else "", f"₹{cr:,.0f} crore" if cr and not (n and p) else "", f"about ₹{n * p / 1e7:,.0f} crore" if n and p and n * p > 1e7 else ""]
    return ", ".join(x for x in got if x)


def plain(k, t):
    t = re.sub(r"Annual General Meeting/?", "", t)
    amt = [float(x) for x in re.findall(r"R[se]\.?\s*([\d.]+)", t)]
    if k == "dividend" and amt:
        return f"₹{sum(amt):g} a share" + (", part of it special" if "pecial" in t else "")
    if k == "bonus" and (m := re.search(r"(\d+)\s*:\s*(\d+)", t)):
        return f"{m[1]} new for every {m[2]} held"
    if k == "split" and len(amt) >= 2 and amt[1]:
        return f"1 share became {amt[0] / amt[1]:g}"
    if k == "rights" and (m := re.search(r"(\d+)\s*:\s*(\d+)", t)):
        return f"{m[1]} new for every {m[2]} held"
    return ""


def market(con):
    """Promoters' own trades on the market, summed by company and month: {(isin, month): net % of the company}."""
    def build():
        out = defaultdict(float)
        for i, d, s, p in con.execute("SELECT isin, announced_at, side, pct FROM holder_trade WHERE promoter = 1 AND isin IS NOT NULL AND mode = 'Open Market' AND side IN ('buy', 'sell') AND pct > 0 AND pct < 50"):
            out[(i, d[:7])] += p if s == "buy" else -p
        return {k: round(v, 3) for k, v in out.items()}
    return B.mem("deeds_market", build)


def stakes(con):
    """{isin: {year: promoter % at the end of March}}"""
    def build():
        out = {}
        for i in B.facts(con):
            H = ((DC.tables(i) or {}).get("shareholding-year") or {}).get("Promoters") or {}
            v = {y: PT.at(H, y) for y in range(2017, 2027)}
            v = {y: p for y, p in v.items() if p is not None}
            if v:
                out[i] = v
        return out
    return B.mem(("deeds_stakes", OWN), build)


def middle(con):
    """{sector: {months: [the middle share's return from each month]}}, and the price table."""
    def build():
        F, px, sec = B.facts(con), E.prices(con), defaultdict(list)
        for i in F:
            if i in px:
                sec[F[i]["sector"]].append(i)
        return {s: {h: (px[v].shift(-h) / px[v]).median(axis=1).tolist() for h in (3, 6, 12, 24)} for s, v in sec.items() if len(v) >= 8}
    return B.mem(("deeds_middle", OWN), build)


def after(con, i, month):
    """{3, 6, 12, 24: % ahead of the middle share of its sector}, from the end of that month."""
    px, mid = E.prices(con), middle(con).get(B.facts(con).get(i, {}).get("sector"))
    if i not in px or month not in px.index or not mid:
        return {}
    a, p, out = px.index.get_loc(month), px[i], {}
    for h in mid:
        if a + h < len(p) and p.iloc[a] == p.iloc[a] and p.iloc[a + h] == p.iloc[a + h] and mid[h][a] == mid[h][a]:
            out[h] = 100 * (p.iloc[a + h] / p.iloc[a] / mid[h][a] - 1)
    return out


def study(con):
    def build():
        seen, G = set(), defaultdict(list)
        ev = [(r["k"], r["isin"], r["on"][:7]) for r in every(con) if r["k"] in ASK]
        ev += [("pbuy" if v > 0 else "psell", i, m) for (i, m), v in market(con).items() if abs(v) >= .1]
        ev += [("up" if d >= 1 else "down", i, f"{y}-06") for i, v in stakes(con).items() for y in v if y - 1 in v and v[y] >= 1 for d in [v[y] - v[y - 1]] if abs(d) >= 1]
        for k, i, m in ev:
            if (k, i, m) not in seen:
                seen.add((k, i, m)); a = after(con, i, m)
                if a:
                    G[k].append(a)
        out = []
        for k in ASK:
            row = {"k": k, "n": len(G[k])}
            for h in (12, 24):
                v = [a[h] for a in G[k] if h in a]
                row[str(h)] = [len(v), r1(st.median(v)), round(100 * sum(x > 0 for x in v) / len(v))] if len(v) >= 20 else None
            out.append(row)
        return out
    return B.mem(("deeds_study", OWN, N.mark(FILE) if FILE.exists() else 0), build)


def sales(i):
    P = (DC.tables(i) or {}).get("profit-loss") or {}
    return P.get("Sales") or P.get("Revenue") or {}


def knew(con):
    """After promoters raised by a point or more: did their sales, and their industry's, grow faster over the next two years?"""
    def build():
        F, S = B.facts(con), {i: sales(i) for i in stakes(con)}
        own, ind = defaultdict(list), defaultdict(list)
        for y in range(2018, 2025):
            g = {i: PT.at(s, y + 2) / PT.at(s, y) for i, s in S.items() if (PT.at(s, y) or 0) > 0 and PT.at(s, y + 2)}
            sec = defaultdict(list)
            for i, v in g.items():
                sec[F[i]["sector"]].append(v)
            sec = {s: st.median(v) for s, v in sec.items() if len(v) >= 6}; whole = st.median(g.values()) if g else None
            for i, v in g.items():
                p = stakes(con)[i]
                if F[i]["sector"] in sec and y in p and y - 1 in p and p[y] >= 1:
                    k = "up" if p[y] - p[y - 1] >= 1 else "down" if p[y] - p[y - 1] <= -1 else "same"
                    own[k].append(100 * (v / sec[F[i]["sector"]] - 1)); ind[k].append(100 * (sec[F[i]["sector"]] / whole - 1))
        return {k: {"n": len(own[k]), "own": r1(st.median(own[k])), "ind": r1(st.median(ind[k]))} for k in ("up", "same", "down") if own[k]}
    return B.mem(("deeds_knew", OWN), build)


def page(con, key, isin=None):
    return one(con, key, isin) if isin else whole(con, key)


def whole(con, key):
    F, W = B.facts(con), weights(con, key)
    day = E.last()
    rows = []
    for r in every(con):
        a = after(con, r["isin"], r["on"][:7]) if r["k"] != "dividend" else {}
        rows.append({**r, "name": N.person(r["isin"], con), "w": r1(W.get(r["isin"], (0, 0))[0], 2), "b": r1(W.get(r["isin"], (0, 0))[1], 2), "a": r1(a.get(12)) if a else None, "next": r["on"] > day})
    rows = [r for r in rows if r["k"] != "dividend" or r["w"] or r["b"] or r["to"] >= f"{int(day[:4]) - 1}{day[4:]}"]
    net = defaultdict(float); lo = E.prices(con).index[-7]
    for (i, m), v in market(con).items():
        if m >= lo:
            net[i] += v
    who = []
    for i, v in stakes(con).items():
        H = ((DC.tables(i) or {}).get("shareholding") or {}).get("Promoters") or {}
        q = [(c, H[c]) for c in H if c != "_"]
        if len(q) >= 5 and i in F:
            who.append({"isin": i, "name": N.person(i, con), "sector": F[i]["sector"], "was": q[-5][1], "now": q[-1][1], "on": q[-1][0], "q": r1(q[-1][1] - q[-2][1], 2), "y": r1(q[-1][1] - q[-5][1], 2), "net": r1(net.get(i), 2), "w": r1(W.get(i, (0, 0))[0], 2), "b": r1(W.get(i, (0, 0))[1], 2)})
    S = {r["k"]: r for r in study(con)}
    return {"found": True, "kinds": {k: list(v) for k, v in KIND.items()}, "rows": rows, "study": study(con), "knew": knew(con), "who": who, "say": lead(S, knew(con)), "day": T.day(day), "src": SRC}


def lead(S, K):
    beat = lambda k, h: S.get(k, {}).get(h)
    say = []
    if u := beat("up", "24"):
        say.append(f"After promoters raised their stake by a point or more, the share beat its sector {u[2]} times in 100 over two years.")
    if b := beat("buyback", "12"):
        say.append(f"After a buyback was announced it did so {b[2]} times in 100 over one year, so a buyback alone has not been good news.")
    if K.get("up"):
        d = K["up"]["ind"] - K.get("same", {}).get("ind", 0)
        say.append("Their industry " + ("did grow faster afterwards." if d > 2 else "did not grow faster afterwards, so promoters seem to have known their own company, not where the industry was going."))
    return say


def weights(con, key):
    import mine as MI, pm
    un = pm.unit(con, key, None) if key in B.base(con)["schemes"] else None
    return MI.ours(con, un, 0) if un else {}


def one(con, key, i):
    F = B.facts(con).get(i)
    t = DC.tables(i) if F else {}
    if not F or not t:
        return {"found": False, "why": "We hold no ten year accounts for this company."}
    P, S = t.get("profit-loss") or {}, sales(i)
    px = E.prices(con)[i] if i in E.prices(con) else None
    peers = [sales(j) for j, f in B.facts(con).items() if f["sector"] == F["sector"]]
    def grown(s, y):
        a, b = PT.at(s, y - 1), PT.at(s, y)
        return 100 * (b / a - 1) if a and a > 0 and b else None
    ev = sorted((r for r in every(con) if r["isin"] == i), key=lambda r: r["on"], reverse=True)
    cap = (t.get("balance-sheet") or {}).get("Equity Capital")
    def extra(y):                                                                   # share capital grows with new shares and with bonuses: take the bonuses out. Capital under ₹20 crore is rounded too coarsely to use
        a, b = PT.at(cap, y - 1), PT.at(cap, y)
        m = math.prod(1 + int(x[1]) / int(x[2]) for r in ev if r["k"] == "bonus" and f"{y - 1}-04" <= r["on"][:7] <= f"{y}-03" for x in [re.match(r"(\d+) new for every (\d+)", r["say"])] if x)
        return 100 * (b / a / m - 1) if a and b and a >= 20 else None
    own, years = stakes(con).get(i, {}), []
    for y in range(2018, 2027):
        if PT.at(S, y) is None:
            continue
        g = [v for v in (grown(s, y) for s in peers) if v is not None]
        np_, pay = PT.at(P.get("Net Profit"), y), PT.at(P.get("Dividend Payout %"), y)
        a, z = (px.get(f"{y - 1}-03"), px.get(f"{y}-03")) if px is not None else (None, None)
        new = extra(y)
        years.append({"y": y, "prom": own.get(y), "d": r1(own[y] - own[y - 1], 2) if y in own and y - 1 in own else None, "new": r1(new) if new is not None and abs(new) < 60 else None, "div": r1(np_ * pay / 100, 0) if np_ and pay and np_ > 0 else None,
                      "own": r1(grown(S, y)), "ind": r1(st.median(g)) if len(g) >= 5 else None, "px": r1(100 * (z / a - 1), 0) if a and z and a == a and z == z else None, "did": sorted({r["k"] for r in ev if r["k"] != "dividend" and f"{y - 1}-04" <= r["on"][:7] <= f"{y}-03"})})
    trades = [{"who": h, "on": T.day(d[:10]), "side": s, "mode": m, "pct": p, "left": l, "url": u} for h, d, s, m, p, l, u in con.execute("SELECT holder, announced_at, side, mode, pct, after_pct, attachment FROM holder_trade WHERE isin = ? AND promoter = 1 AND side IN ('buy', 'sell') AND pct >= 0.01 ORDER BY announced_at DESC LIMIT 60", (i,))]
    H = (t.get("shareholding") or {}).get("Promoters") or {}; q = [(c, H[c]) for c in H if c != "_"]
    ev = [{**r, "a": {h: r1(v) for h, v in after(con, i, r["on"][:7]).items()} if r["k"] != "dividend" else {}, "next": r["on"] > E.last()} for r in ev]
    return {"found": True, "isin": i, "name": F["name"], "sector": F["sector"], "kinds": {k: list(v) for k, v in KIND.items()}, "years": years, "rows": ev, "trades": trades, "say": story(F["name"], years, q, ev, trades), "src": SRC}


def story(name, years, q, ev, trades):
    say = []
    if len(q) >= 5 and q[-1][1] >= 1:
        d = q[-1][1] - q[-5][1]
        say.append(f"Promoters own {q[-1][1]:.1f}% of {name}" + (f", {abs(d):.1f} points {'more' if d > 0 else 'less'} than a year ago." if abs(d) >= .1 else ", the same as a year ago."))
    elif q:
        say.append(f"{name} has no promoter holding to speak of.")
    div = [y["div"] for y in years[-5:] if y["div"]]
    if div:
        say.append(f"It paid ₹{sum(div):,.0f} crore in dividends over five years.")
    new = [y["new"] for y in years[-5:] if y["new"] is not None]
    if len(new) >= 4:
        k = 100 * (math.prod(1 + v / 100 for v in new) - 1)
        say.append(f"Its share count {'grew' if k > 0 else 'shrank'} by {abs(k):.1f}% in that time, leaving out splits and bonuses." if abs(k) >= 1 else "It issued next to no new shares in that time.")
    up = [y for y in years if (y["d"] or 0) >= 1]
    if up:
        say.append(f"Their share rose by a point or more in the year to March {T.joined([str(y['y']) for y in up])}.")
    return say


SRC = [["Buybacks, new shares and open offers", "announcements filed with the exchange", "https://www.nseindia.com/companies-listing/corporate-filings-announcements", "filed"], ["Dividends, bonuses, splits", "ex dates published by the exchange", "https://www.nseindia.com/companies-listing/corporate-filings-actions", "filed"],
       ["Promoters' trades", "filings under the takeover rules, from January 2025", "https://www.nseindia.com/companies-listing/corporate-filings-regulation-29", "filed"], ["Who owns the company, accounts", "filings as collected by Screener", "https://www.screener.in/", "outside"], ["What followed", "sums on month end prices", None, "ours"]]


def _selftest(con=None):
    assert words("placement", "", 62500000, 960, None) == "6.25 crore shares, at ₹960 each, about ₹6,000 crore"
    assert plain("dividend", "Annual General Meeting/Dividend - Rs 110 Per Share/Special Dividend - Rs 100 Per Share") == "₹210 a share, part of it special"
    assert plain("split", "Face Value Split - From Rs 10/- Per Share To Rs 2/- Per Share") == "1 share became 5" and plain("bonus", "Bonus 3:1") == "3 new for every 1 held"
    for v in KIND.values():
        T.assert_plain(v[0]); T.assert_plain(v[1])
    if con is None:
        return
    d = whole(con, "s-uti-utitransportationandlogistics")
    assert len(d["rows"]) > 500 and len(d["study"]) == len(ASK)
    for s in d["say"]:
        T.assert_plain(s)
    o = one(con, "s-uti-utitransportationandlogistics", "INE101A01026")
    assert len(o["years"]) >= 8
    for s in o["say"]:
        T.assert_plain(s)
