"""What a share is worth on its future cash, under cases the reader can switch and change.

  page(con, key)          every company of the category: the hard, middle and good case beside today's price
  page(con, key, isin)    one company: the accounts it starts from, the cases, and where every term comes from

A company that sells goods or services is valued on free cash flow: sales grow, a margin is kept, tax, plant and working capital are paid, and what is left is counted in today's money.
A lender has no such cash flow, because borrowing is its raw material. It is valued on its net worth plus what it earns above the return its owners ask for.
Arithmetic on stated terms, never a forecast. `value` and `lend` here are the twins of the same functions in web/assets/dcf.js; the page does the sums, this file checks them and fills the list.
"""
import json
import math
import re
import statistics as st
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(ROOT / "scripts"),) if p not in sys.path]
import assume as A
import boat as B
import model as M
import notes as N
import statements as S
import today as T

OWN = N.mark(Path(__file__))
TERMS, FILED = ROOT / "config/dcf_published.json", ROOT / "config/dcf_company.json"
clamp = lambda v, a, b: max(a, min(b, v))
r1 = lambda v: round(v, 1)


# ---------- the sums ----------
def value(b, c):
    """b: s sales, m margin now %, debt, cash, minor (₹ crore), n shares in crore. c: the terms, all in %. Returns the years, the parts and the value of one share."""
    s0, w, rows = b["s"], c["w"] / 100, []
    for t in range(1, c["n"] + 1):
        y = c.get("y") or []
        g = y[t - 1] if t <= len(y) else c["g"] if t <= 5 else c["g"] + (c["tg"] - c["g"]) * (t - 5) / (c["n"] - 5)
        m = c["m"] if t >= c["mr"] else b["m"] + (c["m"] - b["m"]) * t / c["mr"]
        s1 = s0 * (1 + g / 100)
        rows.append(flow(s0, s1, m, c["capex"], c))
        s0 = s1
    last = flow(s0, s0 * (1 + c["tg"] / 100), c["m"], c["tc"], c)
    pv = sum(r["f"] / (1 + w) ** t for t, r in enumerate(rows, 1))
    tv = last["f"] / (w - c["tg"] / 100) / (1 + w) ** c["n"] if c["w"] > c["tg"] else None
    if tv is None:
        return {"rows": rows, "v": None}
    eq = pv + tv + b["cash"] - b["debt"] - b["minor"]
    return {"rows": rows, "last": last, "pv": pv, "tv": tv, "ev": pv + tv, "eq": eq, "v": eq / b["n"]}


def flow(s0, s1, m, capex, c):
    e, d = s1 * m / 100, s1 * c["dep"] / 100
    tax, cap, wc = max(0, e - d) * c["tax"] / 100, s1 * capex / 100, (s1 - s0) * c["wc"] / 100
    return {"s": s1, "e": e, "tax": tax, "cap": cap, "wc": wc, "f": e - tax - cap - wc}


def lend(b, c):
    """b: bv net worth ₹ crore, n shares. c: roe, pay (share of profit paid out), ke the return owners ask, tg, tr the return after the last year. Net worth plus the profit above what owners ask for."""
    v, k, pv, rows = b["bv"], c["ke"] / 100, 0, []
    for t in range(1, c["n"] + 1):
        p = v * c["roe"] / 100
        x = p - v * k
        pv += x / (1 + k) ** t
        rows.append({"bv": v, "p": p, "x": x})
        v += p * (1 - c["pay"] / 100)
    if c["ke"] <= c["tg"]:
        return {"rows": rows, "v": None}
    tv = v * (c["tr"] / 100 - k) / (k - c["tg"] / 100) / (1 + k) ** c["n"]
    eq = b["bv"] + pv + tv
    return {"rows": rows, "pv": pv, "tv": tv, "eq": eq, "v": eq / b["n"]}


# ---------- what the terms start from ----------
def published():
    return B.mem(("dcfpub", OWN, TERMS.stat().st_mtime_ns, FILED.stat().st_mtime_ns), lambda: (json.loads(TERMS.read_text(encoding="utf-8")), json.loads(FILED.read_text(encoding="utf-8"))))


def beta(con, i):
    """How much the share moves when the Nifty 500 moves 1%, weekly over three years, pulled a third of the way to 1 as is usual."""
    def weeks(e):
        out = {}
        for d, c in con.execute("SELECT date, max(adj_close) FROM price_daily WHERE entity = ? AND adj_close > 0 AND date >= date('now', '-1100 day') GROUP BY date ORDER BY date", (e,)):
            out[date.fromisoformat(d).isocalendar()[:2]] = c
        return out
    m = B.mem(("dcfmkt", OWN, M.mark(con)), lambda: weeks("NIFTY500"))
    s = weeks(i)
    k = [x for x in sorted(m) if x in s]
    p = [(s[b] / s[a] - 1, m[b] / m[a] - 1) for a, b in zip(k, k[1:])]
    if len(p) < 60:
        return None, len(p)
    x, y = [q[1] for q in p], [q[0] for q in p]
    return round(clamp(.67 * st.covariance(x, y) / st.variance(x) + .33, .5, 1.8), 2), len(p)


def tables(i):
    """Every yearly line of the saved accounts page as numbers: {table: {line: {period: value}}}, and the periods in order."""
    import sqlite3
    import zlib
    o = sqlite3.connect(f"file:{A.BOOK.as_posix()}?mode=ro", uri=True)
    r = o.execute("SELECT body, read FROM book WHERE isin = ?", (i,)).fetchone()
    o.close()
    f = lambda x: float(m[0].replace(",", "")) if (m := re.search(r"-?[\d,]*\.?\d+", x or "")) else None
    out = {}
    for k, t in (json.loads(zlib.decompress(r[0]))["tables"] if r else {}).items():
        if not t:
            continue
        out[k] = {x[0].split(" Share of")[0]: {c: f(v) for c, v in zip(t["cols"], x[1:]) if f(v) is not None} for x in t["rows"]}
        out[k]["_"] = t["cols"]
    k = late_split(i, r[1]) if r else 1
    if k != 1 and "EPS in Rs" in out.get("profit-loss", {}):                       # profit a share as if the newest split had always been there, like the prices
        out["profit-loss"]["EPS in Rs"] = {c: round(v * k, 4) for c, v in out["profit-loss"]["EPS in Rs"].items()}
    return out


def late_split(i, read):
    """What one share became through splits and bonus issues that came after the accounts page was saved."""
    import math
    import everybody
    day = everybody.last()
    return math.prod(f for d, f in everybody.factors().get(i, []) if read < d <= day)


def sheet(sym):
    """The newest filed balance sheet and the newest March one, ₹ crore."""
    F = [f for f in S.filings(sym, None) if (f.get("i") or {}).get("Assets")] if sym else []
    if not F:
        return None, None
    cr = lambda f: {"on": f["end"], "url": f["url"], **{k: v / 1e7 for k, v in f["i"].items() if isinstance(v, (int, float))}}
    return cr(F[-1]), cr(next((f for f in reversed(F) if f["end"][5:7] == "03"), F[-1]))


def rates(con, i, tax, debt, cap, interest, was):
    """The yearly return asked for, built from parts the reader can see."""
    P = published()[0]["rates"]
    y = con.execute("SELECT value, period FROM macro_series WHERE series_id IN ('INGS_10Y', 'IN10Y_WEEK') ORDER BY period DESC LIMIT 1").fetchone()
    b, n = beta(con, i)
    b = b or 1
    ke = y[0] - P["spread"] + b * P["premium"]
    kd = clamp(100 * interest / ((debt + was) / 2), 7, 13) if debt + was > 0 and interest else 9
    wd = clamp(debt / (debt + cap), 0, .5) if debt > 0 else 0
    return {"bond": round(y[0], 2), "on": T.day(y[1]), "spread": P["spread"], "prem": P["premium"], "premon": P["year"], "url": P["url"], "beta": b, "weeks": n, "ke": r1(ke), "kd": r1(kd), "wd": round(100 * wd), "w": r1((1 - wd) * ke + wd * kd * (1 - tax / 100))}


def rise(a, b, n):
    return 100 * ((b / a) ** (1 / n) - 1) if a and b and a > 0 and b > 0 and n > 0 else None


def company(con, i, w=0, b=0):
    """Everything the page needs for one company, or a plain reason why the sum does not work."""
    def build():
        sy = con.execute("SELECT alias FROM entity_alias WHERE isin = ? AND alias_type = 'nse_symbol' LIMIT 1", (i,)).fetchone()
        sym = sy[0] if sy else ""
        name = N.person(i, con) or (T.names(con).get(i) or {}).get("name") or sym or i
        ind = con.execute("SELECT basic_industry, broad_industry FROM company_classification WHERE isin = ? ORDER BY snapshot_date DESC LIMIT 1", (i,)).fetchone() or ("", "")
        pub = [n for n in published()[0]["notes"] if n["symbol"] == sym]
        head = {"isin": i, "name": name, "sym": sym, "pub": [{**n, "on": T.day(n["on"])} for n in pub], "filed": published()[1].get(i)}
        if re.search(r"insurance", f"{ind[0]} {ind[1]}", re.I) and not re.search(r"distribut|broker", f"{ind[0]}", re.I):
            return {**head, "miss": "An insurer is valued on the policies it has already sold, called embedded value. Its free cash flow belongs mostly to policyholders, so this sum would mislead"}
        k = A.book(i)
        if not k or not k["pl"]:
            return {**head, "miss": "We hold no accounts for it"}
        a, why = A.sums(con, i)
        return {**head, **(goods(con, i, sym, a, k) if a else lender(con, i, k) if "lender" in (why or "") else {"miss": why[:1].upper() + why[1:]})}
    d = B.mem(("dcf1", OWN, TERMS.stat().st_mtime_ns, FILED.stat().st_mtime_ns, A.BOOK.stat().st_mtime_ns, M.mark(con), i, date.today().isoformat()), build)
    return {**d, "w": w, "b": b}


def goods(con, i, sym, a, k):
    t, (now, mar) = tables(i), sheet(sym)
    pl, bs, cf = t["profit-loss"], t.get("balance-sheet", {}), t.get("cash-flow", {})
    ys = a["ys"]
    g = lambda T_, n, y: (T_.get(n) or {}).get(y)
    hist, prev = [], None
    for y in ys:
        s, o = g(pl, "Sales", y), g(pl, "Operating Profit", y)
        if not s or o is None:
            prev = None
            continue
        ocf, fcf = g(cf, "Cash from Operating Activity", y), g(cf, "Free Cash Flow", y)
        cap = ocf - fcf if None not in (ocf, fcf) else None
        hist.append({"y": y, "s": round(s), "m": r1(100 * o / s), "g": r1(100 * (s / prev - 1)) if prev and prev > 0 else None, "ocf": ocf, "fcf": fcf, "cap": None if cap is None else r1(100 * cap / s), "dep": r1(100 * (g(pl, "Depreciation", y) or 0) / s)})
        prev = s
    if len(hist) < 3:
        return {"miss": "We hold fewer than three full years of accounts, too few to start a sum from"}
    L5 = hist[-5:]
    gs, ms, caps = [h["g"] for h in L5 if h["g"] is not None], [h["m"] for h in L5], [h["cap"] for h in L5 if h["cap"] is not None]
    S_ = [h["s"] for h in hist]
    g5, g10 = rise(S_[-min(6, len(S_))], S_[-1], min(5, len(S_) - 1)), rise(S_[0], S_[-1], len(S_) - 1) if len(S_) > 7 else None
    past = [x for x in (g5, g10) if x is not None]
    if not past or not gs:
        return {"miss": "Its past sales do not form a run we can read"}
    grow = r1(clamp(sum(past) / len(past), 2, 20))
    opm, avg = r1(a["opm"]), r1(st.mean(ms))
    if opm <= 0 and min(ms) <= 0:
        return {"miss": "It lost money before interest and wear over the last four quarters and in past years, so no margin on file can carry a sum"}
    turn = min(ms) <= 0                                                          # it has only just begun to earn: an average with loss years in it says nothing
    hi, lo = r1(st.mean(sorted(ms)[-2:])), r1(st.mean(sorted(ms)[:2]))
    mid = max(.5, opm) if turn else avg
    tax = clamp(a["tax"], 15, 35)
    dep = r1(100 * a["dep"] / a["sales"])
    capex = r1(clamp(st.mean(caps), 0, 40)) if caps else r1(dep * 1.2)
    last = bs.get("_", ["?"])[-1]
    debt = g(bs, "Borrowings", last) or 0
    was = g(bs, "Borrowings", ys[-1]) or debt
    inv = g(bs, "Investments", last) or 0
    loans = (now or {}).get("LoansNoncurrent", 0) + (now or {}).get("LoansCurrent", 0)
    owns = bool(now and loans > .1 * now["Assets"])                               # a group with a lender inside: its loans stand against the debt that pays for them
    money = (now.get("CashAndCashEquivalents", 0) + now.get("BankBalanceOtherThanCashAndCashEquivalents", 0)) if now else None
    minor = (now or {}).get("NonControllingInterest", 0) or 0
    if mar and mar.get("Inventories") is not None and hist[-1]["s"]:
        wc = 100 * ((mar.get("Inventories") or 0) + (mar.get("TradeReceivablesCurrent") or 0) - (mar.get("TradePayablesCurrent") or 0)) / hist[-1]["s"]
        wcw = f"Stock and money owed by customers, less what it owes suppliers, was {r1(wc)}% of sales in {T.month(mar['on'][:7])}"
    else:
        d = g(t.get("ratios", {}), "Working Capital Days", ys[-1])
        wc = 100 * (d or 0) / 365
        wcw = f"From its working capital days in {ys[-1]}" if d is not None else "Not on file, so nothing is counted"
    if wc < 0:
        wcw += ". Suppliers fund it, and we count that as nothing and not as a gain"
    R = rates(con, i, tax, max(0, debt - (loans if owns else 0)), a["mcap"], a["int"], was)
    tg = 5.0
    tc = r1(min(max(capex, dep), dep + 1))
    base = {"g": grow, "m": mid, "mr": 3, "tax": tax, "capex": capex, "dep": dep, "wc": r1(clamp(wc, 0, 60)), "w": R["w"], "tg": tg, "tc": tc, "n": 10}
    f5 = f"{L5[0]['y'][-4:]} to {L5[-1]['y'][-4:]}"
    why = {"g": f"Sales grew {r1(g5)}% a year over the last {min(5, len(S_) - 1)} years" + (f" and {r1(g10)}% over {len(S_) - 1}" if g10 is not None else "") + ". We take the middle, and never more than 20%",
           "m": f"The last four quarters. It made losses in {f5}, so an average would say nothing" if turn else f"The average of the years {f5}. It ran from {min(ms)}% to {max(ms)}%, and is {opm}% over the last four quarters", "tax": "What it paid in the last full year on file",
           "capex": f"Cash spent on plant, the average of {f5}" if caps else "No cash flow on file, so a little above wear", "dep": "The last four quarters", "wc": wcw,
           "w": "Built from the bond yield, the share's own swings and its debt. See the parts below", "tg": "Below the long run growth of the Indian economy before inflation is taken out",
           "tc": "Close to wear, because a company that grows slowly builds less", "n": "Five years at one pace, then five in which growth slows to the long run rate", "mr": "The margin moves there in equal steps"}
    up, dn = r1(clamp(st.quantiles(gs, n=4)[2] if len(gs) > 2 else max(gs), grow + 1, 28)), r1(clamp(st.quantiles(gs, n=4)[0] if len(gs) > 2 else min(gs), -5, grow - 1))
    C = [["past", "Its own past", "Growth, margin and spending go on as in its own past.", {}, {}],
         ["good", "Good years", "It grows as in its better years and keeps the margin of its best two.", {"g": up, "m": max(hi, r1(mid * 1.25)) if turn else hi}, {"g": "The better quarter of its last five years, at most 28%", "m": f"The average of its best two years, {f5}" if not turn or hi >= mid * 1.25 else "A quarter above the last four quarters"}],
         ["hard", "Hard years", "It grows as in its weaker years and keeps only the margin of its worst two.", {"g": dn, "m": r1(mid * .75) if turn else lo}, {"g": "The weaker quarter of its last five years", "m": "A quarter below the last four quarters" if turn else f"The average of its worst two years, {f5}"}],
         ["now", "Today goes on", "The last four quarters repeat: the same margin and the same pace for five years.", {"g": r1(clamp(rise(hist[-1]["s"], a["sales"], .5) if a["ttm"] and a["sales"] != hist[-1]["s"] else hist[-1]["g"] or grow, -10, 28)), "m": max(.5, opm), "mr": 1}, {"g": "The pace of its latest sales, at most 28%", "m": "The last four quarters", "mr": "From the first year"}]]
    bk = S.books(con, i)
    ah = bk.get("ahead") if bk.get("found") else None
    z = (ah or {}).get("rows") or []
    if z and ah.get("same") and z[-1].get("sales"):
        mo = {m: n for n, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
        e, o = (z[-1]["name"].split(), a["to"].split())
        yrs = int(e[1]) + mo[e[0]] / 12 - int(o[1]) - mo[o[0]] / 12 if e[0] in mo and o[0] in mo else 0
        gb = rise(a["sales"], z[-1]["sales"], yrs) if yrs >= .9 else None
        if gb is not None:
            C.append(["brokers", "Brokers' sales", f"Sales reach what brokers expect for {z[-1]['name']}, then follow its own past.", {"y": [r1(clamp(gb, -30, 60))] * 2}, {"y": f"The average of brokers on Yahoo, read {ah['on']}: ₹{z[-1]['sales']:,} crore in {z[-1]['name']}"}])
    sp = A.split(sym, a["opm"])
    if sp and sp["mat"] >= 15:
        C.append(["cost", "Materials 10% dearer", "Materials cost 10% more for good, and customers pay for half of it.", {"m": r1(max(.5, base["m"] - sp["mat"] * .05))}, {"m": f"Materials take ₹{round(sp['mat'])} of every ₹100 of sales. Half of a 10% rise is {r1(sp['mat'] * .05)} points of margin"}])
    C.append(["rates", "Dearer money", "Investors ask for 1.5 points more a year.", {"w": r1(R["w"] + 1.5)}, {"w": "The rate built below, plus 1.5 points"}])
    C.append(["five", "Five years only", "No second stage: growth drops to the long run rate after year five.", {"n": 5}, {"n": "The shorter form many analysts use"}])
    cash = inv + (money or 0)
    return {"kind": "goods", "price": a["price"], "on": a["on"], "cap": round(a["mcap"]), "to": a["to"], "ttm": a["ttm"], "url": a["url"], "hist": hist,
            "base": {"s": round(a["sales"]), "m": opm, "debt": round(debt - (loans if owns else 0)), "cash": round(cash), "minor": round(minor), "n": round(a["mcap"] / a["price"], 4)},
            "sheet": {"on": last, "debt": round(debt), "inv": round(inv), "money": None if money is None else round(money), "loans": round(loans) if owns else None, "url": (now or {}).get("url")},
            "terms": base, "why": why, "rate": R, "cases": finish(C, i, sym, R["w"], tg)}


def finish(C, i, sym, w, tg, rate="w"):
    """The cases that borrow someone else's printed terms: the company's own annual report and brokers' notes."""
    f = published()[1].get(i)
    mid = lambda p: r1(sum(p) / len(p))
    if f and mid(f["rate"]) > mid(f["grow"]) + 2:
        C.append(["own", "The company's own rates", "Its own past, with the rates its annual report uses to test what a business it bought is worth.", {rate: mid(f["rate"]), "tg": mid(f["grow"])}, {rate: f"Annual report {f['year'].replace('FY', 'of March ')}, page {f['page']}" + (". Printed near the words before tax, so it may be a little high" if f["pretax"] else ""), "tg": f"The same page {f['page']}"}])
    seen = set()
    for n in published()[0]["notes"]:
        if n["symbol"] == sym and n["broker"] not in seen:
            seen.add(n["broker"])
            C.append([f"b{len(seen)}", f"{n['broker']}'{'' if n['broker'].endswith('s') else 's'} rates", f"Its own past, with the rates {n['broker']} printed in its valuation of {T.day(n['on'])}" + (f", which used them for {n['part']}." if n.get("part") else "."), {rate: n["rate"], "tg": n["grow"]}, {rate: f"{n['broker']}, {T.day(n['on'])}, page {n['page']}", "tg": "The same page"}])
    return [dict(zip(("id", "name", "say", "set", "why"), c)) for c in C]


def lender(con, i, k):
    t = tables(i)
    pl, bs = t["profit-loss"], t.get("balance-sheet", {})
    ys = [y for y in k["cols"] if re.fullmatch(r"[A-Z][a-z]{2} \d{4}", y)]
    nw = {y: (bs.get("Equity Capital") or {}).get(y, 0) + (bs.get("Reserves") or {}).get(y, 0) for y in bs.get("_", []) if (bs.get("Reserves") or {}).get(y) is not None}
    v = con.execute("SELECT price, mcap_cr, price_date FROM valuation_snapshot WHERE isin = ?", (i,)).fetchone() or (k["price"], k["cap"], k["read"])
    hist = [{"y": b, "p": pl["Net Profit"][b], "bv": round(nw[b]), "roe": r1(100 * pl["Net Profit"][b] / ((nw[a] + nw[b]) / 2)), "pay": (pl.get("Dividend Payout %") or {}).get(b)} for a, b in zip(ys, ys[1:]) if a in nw and b in nw and nw[a] + nw[b] > 0 and b in (pl.get("Net Profit") or {})]
    if len(hist) < 3 or not v[0] or not v[1]:
        return {"miss": "We hold too few years of profit and net worth for it"}
    L5 = hist[-5:]
    R5 = [h["roe"] for h in L5]
    last = list(nw)[-1]
    R = rates(con, i, 25, 0, v[1], 0, 0)
    roe, pay = r1(clamp(st.mean(R5), 1, 30)), round(clamp(st.mean([h["pay"] or 0 for h in L5]), 0, 90))
    tg = 5.0
    T0 = {"roe": roe, "pay": pay, "ke": R["ke"], "tg": tg, "tr": r1(clamp(roe, R["ke"] - 2, R["ke"] + 2)), "n": 10}
    f5 = f"{L5[0]['y'][-4:]} to {L5[-1]['y'][-4:]}"
    why = {"roe": f"Profit for every ₹100 of net worth, the average of {f5}. It ran from {min(R5)}% to {max(R5)}%", "pay": f"The average of {f5}", "ke": "Built from the bond yield and the share's own swings. See the parts below",
           "tg": "Below the long run growth of the Indian economy before inflation is taken out", "tr": "After the last year its return is kept within two points of what owners ask, because rivals catch up", "n": "How long its own return lasts"}
    near = lambda x: r1(clamp(x, R["ke"] - 2, R["ke"] + 2))
    C = [["past", "Its own past", "It earns on its net worth what it earned on average.", {}, {}],
         ["good", "Good years", "It earns the best return of five years.", {"roe": max(R5), "tr": near(max(R5))}, {"roe": f"Its best of {f5}"}],
         ["hard", "Hard years", "It earns the worst return of five years.", {"roe": min(R5), "tr": near(min(R5))}, {"roe": f"Its worst of {f5}"}],
         ["now", "Last year goes on", "It keeps earning what it earned last year.", {"roe": R5[-1], "tr": near(R5[-1])}, {"roe": f"The year to {L5[-1]['y']}"}],
         ["rates", "Dearer money", "Owners ask for 1.5 points more a year.", {"ke": r1(R["ke"] + 1.5)}, {"ke": "The rate built below, plus 1.5 points"}]]
    return {"kind": "lender", "price": v[0], "on": T.day(v[2][:10]), "cap": round(v[1]), "to": last, "url": k["url"] + "#balance-sheet", "hist": hist,
            "base": {"bv": round(nw[last]), "n": round(v[1] / v[0], 4)}, "terms": T0, "why": why, "rate": R, "cases": finish(C, i, "", R["ke"], tg, "ke")}


def run(d, case):
    c = next(x for x in d["cases"] if x["id"] == case)
    return (value if d["kind"] == "goods" else lend)(d["base"], {**d["terms"], **c["set"]})["v"]


def category(con, key):
    def build():
        import front as F
        rows, no = [], []
        for i, u in F.universe(con, key).items():
            d = company(con, i)
            if d.get("miss"):
                no.append([d["name"], d["miss"]])
                continue
            v = {c: run(d, c) for c in ("hard", "past", "good")}
            if any(x is None or not math.isfinite(x) for x in v.values()):
                no.append([d["name"], "the rate asked for is not above its long run growth"])
                continue
            rows.append({"isin": i, "name": d["name"], "seg": u[1], "b": round(u[2], 2), "w": round(u[3], 2), "price": d["price"], "kind": d["kind"], **{k: round(x) for k, x in v.items()}, "pub": len(d["pub"]), "own": bool(d["filed"])})
        return {"rows": rows, "no": no}
    return B.mem(("dcf", OWN, TERMS.stat().st_mtime_ns, FILED.stat().st_mtime_ns, A.BOOK.stat().st_mtime_ns, M.mark(con), key, date.today().isoformat()), build)


def page(con, key, i=None):
    if key not in B.base(con)["schemes"]:
        return {"found": False, "why": "Choose a fund first."}
    P = published()[0]["rates"]
    src = [["Accounts", "company filings as collected by Screener", "https://www.screener.in", "outside"], ["Balance sheets and cost lines", "results filed with the NSE", "https://www.nseindia.com/companies-listing/corporate-filings-financial-results", "filed"],
           ["Bond yield", "Reserve Bank of India", "https://www.rbi.org.in", "outside"], ["Extra return asked of Indian shares", f"{P['who']}, {P['year']}", P["url"], "outside"], ["Values", "sums on the terms shown", "ours"]]
    if not i:
        return {"found": True, "src": src, **category(con, key)}
    import front as F
    u = F.universe(con, key).get(i)
    d = company(con, i, round(u[3], 2) if u else 0, round(u[2], 2) if u else 0)
    return {"found": True, "src": src, "one": d}


def _selftest(con=None):
    b = {"s": 1000, "m": 10, "debt": 100, "cash": 20, "minor": 0, "n": 10}
    c = {"g": 10, "m": 10, "mr": 1, "tax": 25, "capex": 6, "dep": 4, "wc": 10, "w": 12, "tg": 5, "tc": 5, "n": 5}
    r = value(b, c)
    assert abs(r["rows"][0]["f"] - (110 - 16.5 - 66 - 10)) < 1e-9                       # by hand: margin 110, tax on 66, plant 66, working capital 10
    assert value(b, {**c, "w": 13})["v"] < r["v"] < value(b, {**c, "m": 11})["v"] and value(b, {**c, "w": 5})["v"] is None
    flat = lend({"bv": 100, "n": 10}, {"roe": 12, "pay": 30, "ke": 12, "tg": 5, "tr": 12, "n": 10})
    assert abs(flat["v"] - 10) < 1e-9                                                   # earning exactly what owners ask is worth net worth, no more
    if con is None:
        return
    for i in ("INE482A01020", "INE040A01034"):
        d = company(con, i)
        assert not d.get("miss") and run(d, "hard") < run(d, "past") < run(d, "good"), d["name"]
    T.assert_plain(page(con, "s-uti-utitransportationandlogistics", "INE482A01020"), skip=("url", "text", "sym", "symbol", "kind", "id", "src"))


if __name__ == "__main__":
    import sqlite3
    _selftest(sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True))
    print("ok")
