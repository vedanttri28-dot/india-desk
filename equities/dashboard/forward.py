"""Three statements carried forward: profit, balance sheet and cash flow for the next five years, tied to each other, on the same cases and terms as the DCF page.

  page(con, key)          every company of the category, five years on its own past
  page(con, key, isin)    one company: the filed years, the newest balance sheet the sum opens from, and where every extra term comes from

A company that sells goods or services: sales, margin, wear, tax and plant come from the DCF case. Dividends, interest and debt paid back are added here, so the free cash of this page is the free cash of the DCF.
A lender: what it earns, pays and spends on every 100 rupees of assets; deposits and borrowings fill what its own money does not.
Year one is the twelve months after the newest four quarters. Every year must balance, and the page says so. `goods` and `bank` are the twins of the same functions in web/assets/forward.js.
Arithmetic on stated terms, never a forecast.
"""
import math
import re
import statistics as st
from datetime import date
from pathlib import Path

import assume as A
import boat as B
import dcf as D
import model as M
import notes as N

OWN = N.mark(Path(__file__))
YEARS = 5
clamp, r1 = D.clamp, D.r1


# ---------- the sums ----------
def goods(b, o, c, x):
    """b, c: the base and terms of the DCF. o: the opening balance sheet, ₹ crore. x: pay, oi, kd, rep, pe."""
    s, q, rows = b["s"], dict(o), []
    for t in range(1, YEARS + 1):
        y = c.get("y") or []
        g = y[t - 1] if t <= len(y) else c["g"]
        m = c["m"] if t >= c["mr"] else b["m"] + (c["m"] - b["m"]) * t / c["mr"]
        f = D.flow(s, s * (1 + g / 100), m, c["capex"], c)
        dep, oi, it = f["s"] * c["dep"] / 100, (q["inv"] + q["cash"]) * x["oi"] / 100, q["debt"] * x["kd"] / 100
        pbt = f["e"] - dep + oi - it
        tax = max(0, pbt) * c["tax"] / 100
        np_ = pbt - tax
        own = np_ * o["own"]
        div, rep = max(0, own) * x["pay"] / 100, min(q["debt"], o["debt"] * x["rep"] / 100)
        ocf = np_ + dep + it - oi - f["wc"]                                       # cash from the business, before interest and before what its money earns
        left = q["cash"] + ocf - f["cap"] + oi - it - div - rep
        new = max(0, -left)                                                       # it borrows only what it needs to not run out of cash
        q = {**q, "fa": q["fa"] + f["cap"] - dep, "net": q["net"] + f["wc"], "cash": left + new, "debt": q["debt"] - rep + new, "eq": q["eq"] + np_ - div}
        rows.append({"s": f["s"], "g": g, "m": m, "e": f["e"], "dep": dep, "oi": oi, "int": it, "pbt": pbt, "tax": tax, "np": np_, "own": own, "eps": own / b["n"], "div": div, "wc": f["wc"], "ocf": ocf, "cap": f["cap"], "rep": rep, "new": new, "f": f["f"], "fa": q["fa"], "inv": q["inv"], "cash": q["cash"], "net": q["net"], "debt": q["debt"], "eq": q["eq"]})
        s = f["s"]
    return rows


def bank(b, o, c, x):
    """Everything on the average of the year's opening and closing assets. What its own money and other dues do not pay for is borrowed or taken as deposits."""
    a, eq, rows = o["a"], o["eq"], []
    for t in range(1, YEARS + 1):
        z = a * (1 + c["grow"] / 100)
        v = (a + z) / 2
        rev, it, oi, ex = v * c["yld"] / 100, v * c["cof"] / 100, v * c["oth"] / 100, v * c["exp"] / 100
        pbt = rev - it + oi - ex
        tax = max(0, pbt) * c["tax"] / 100
        np_ = pbt - tax
        own = np_ * o["own"]
        div = max(0, own) * c["pay"] / 100
        e1 = eq + np_ - div
        due = z * o["due"] / o["a"]
        rows.append({"s": rev, "int": it, "oi": oi, "ex": ex, "pbt": pbt, "tax": tax, "np": np_, "own": own, "eps": own / b["n"], "div": div, "a": z, "eq": e1, "due": due, "fund": z - e1 - due, "roe": 200 * np_ / (eq + e1) if eq + e1 > 0 else None, "roa": 100 * np_ / v, "safe": 100 * e1 / z})
        a, eq = z, e1
    return rows


def worth(rows, pe, price, n, t):
    """A yearly return to year t when the share then trades at pe times its profit, dividends added and not reinvested."""
    v = max(0, pe * rows[t - 1]["eps"]) + sum(r["div"] for r in rows[:t]) / n
    return 100 * ((v / price) ** (1 / t) - 1) if v > 0 and price > 0 else -100


# ---------- what it opens from ----------
def start(con, i):
    def build():
        d = D.company(con, i)
        if d.get("miss"):
            return d
        t = D.tables(i)
        P, L, K = t["profit-loss"], t["balance-sheet"], t.get("cash-flow") or {}
        last = L["_"][-1]
        full = [y for y in P["_"] if re.fullmatch(r"[A-Z][a-z]{2} \d{4}", y) and y in L["_"]][-3:]
        if len(full) < 2:
            return {**d, "miss": "We hold fewer than two full years of its accounts"}
        g = lambda T, n, y: (T.get(n) or {}).get(y)
        z = lambda T, n, y: g(T, n, y) or 0
        now = "TTM" if g(P, "Net Profit", "TTM") is not None else full[-1]
        n = d["base"]["n"]
        np_, eps = z(P, "Net Profit", now), g(P, "EPS in Rs", now)
        own = clamp(eps * n / np_, .3, 1) if np_ > 0 and eps and eps > 0 else 1   # the part of the profit that belongs to this company's own shareholders
        eq = z(L, "Equity Capital", last) + z(L, "Reserves", last)
        paid = [v for y in full if (v := g(P, "Dividend Payout %", y)) is not None]
        pay = round(clamp(st.mean(paid), 0, 90)) if paid else 0
        now_eps = np_ * own / n
        pe0 = d["price"] / now_eps if now_eps > 0 else None
        pe = r1(clamp(pe0, 5, 60)) if pe0 else 20
        pw = "It earned nothing over the last four quarters, so 20 is only a number to start from" if not pe0 else f"Today's price for ₹1 of the last four quarters' profit{'' if 5 <= pe0 <= 60 else f' is ₹{pe0:.0f}. We keep this between 5 and 60'}"
        cols = [*full, "now"]
        at = lambda T, nm, bal=False: [g(T, nm, (last if bal else now) if y == "now" else y) for y in cols]
        out = {**d, "cols": cols, "last": last, "span": "the last four quarters" if now == "TTM" else f"the year to {now}"}
        if d["kind"] == "goods":
            debt, inv, other = z(L, "Borrowings", last), z(L, "Investments", last), z(L, "Other Assets", last)
            cash = min(d["sheet"]["money"] or 0, other)
            o = {"fa": z(L, "Fixed Assets", last) + z(L, "CWIP", last), "inv": inv, "cash": cash, "net": other - cash - z(L, "Other Liabilities", last), "debt": debt, "eq": eq, "own": round(own, 4)}
            was = (debt + z(L, "Borrowings", full[-1])) / 2
            held = (inv + cash + z(L, "Investments", full[-1]) + cash) / 2
            kd = r1(clamp(100 * z(P, "Interest", now) / was, 2, 15)) if was > 0 and z(P, "Interest", now) else 9.0
            oi = r1(clamp(100 * z(P, "Other Income", now) / held, 0, 12)) if held > 0 else 6.0
            x = {"pay": pay, "oi": oi, "kd": kd, "rep": 0, "pe": pe}
            why = {"pay": f"The average of {len(paid)} years", "oi": "Other income of the last four quarters against what it held, kept between nothing and 12%", "kd": "Interest of the last four quarters against its debt, kept between 2% and 15%. Lease payments are in it",
                   "rep": "Nothing is paid back until you say so, and cash builds up instead", "pe": pw}
            H = {"s": at(P, "Sales"), "e": at(P, "Operating Profit"), "dep": at(P, "Depreciation"), "oi": at(P, "Other Income"), "int": at(P, "Interest"), "pbt": at(P, "Profit before tax"), "np": at(P, "Net Profit"), "eps": at(P, "EPS in Rs"),
                 "fa": [None if a is None else a + (b or 0) for a, b in zip(at(L, "Fixed Assets", True), at(L, "CWIP", True))], "inv": at(L, "Investments", True), "oa": at(L, "Other Assets", True), "ol": at(L, "Other Liabilities", True), "debt": at(L, "Borrowings", True),
                 "eq": [None if a is None else a + (b or 0) for a, b in zip(at(L, "Reserves", True), at(L, "Equity Capital", True))], "tot": at(L, "Total Assets", True),
                 "ocf": [*(g(K, "Cash from Operating Activity", y) for y in full), None], "icf": [*(g(K, "Cash from Investing Activity", y) for y in full), None], "ccf": [*(g(K, "Cash from Financing Activity", y) for y in full), None]}
            return {**out, "open": o, "x": x, "xwhy": why, "h": H}
        # a lender: every figure for 100 rupees of average assets
        allY = [y for y in P["_"] if re.fullmatch(r"[A-Z][a-z]{2} \d{4}", y) and y in L["_"]]
        tot = lambda y: z(L, "Total Assets", y)
        R = []
        for a, y in zip(allY, allY[1:]):
            v = (tot(a) + tot(y)) / 2
            if v > 0 and tot(a) > 0:
                R.append({"y": y, "yld": 100 * z(P, "Revenue", y) / v, "cof": 100 * z(P, "Interest", y) / v, "oth": 100 * z(P, "Other Income", y) / v, "exp": 100 * (z(P, "Expenses", y) + z(P, "Depreciation", y)) / v, "grow": 100 * (tot(y) / tot(a) - 1)})
        R = R[-5:]
        if len(R) < 3:
            return {**d, "miss": "We hold too few years of its balance sheet"}
        v = tot(full[-1]) if last != full[-1] and last.startswith("Sep") else (tot(full[-2]) + tot(last)) / 2       # four quarters to September centre on March
        T0 = {"yld": 100 * z(P, "Revenue", now) / v, "cof": 100 * z(P, "Interest", now) / v, "oth": 100 * z(P, "Other Income", now) / v, "exp": 100 * (z(P, "Expenses", now) + z(P, "Depreciation", now)) / v}
        T0 = {k: round(w, 2) for k, w in T0.items()} | {"grow": r1(clamp(st.median(r["grow"] for r in R), 2, 22)), "tax": clamp(g(P, "Tax %", full[-1]) or 25, 15, 35), "pay": pay, "pe": pe}
        made = lambda r: r["yld"] - r["cof"] + r["oth"] - r["exp"]
        best, worst = max(R, key=made), min(R, key=made)
        pick = lambda r: {k: round(r[k], 2) for k in ("yld", "cof", "oth", "exp")}
        avg = {k: round(st.mean(r[k] for r in R), 2) for k in ("yld", "cof", "oth", "exp")}
        say = lambda w: {k: w for k in ("yld", "cof", "oth", "exp")}
        cases = [{"id": "now", "name": "Today goes on", "say": "It earns, pays and spends on each rupee of assets what it did over the last four quarters, and grows as in its latest full year.", "set": {"grow": r1(clamp(R[-1]["grow"], 2, 22))}, "why": {"grow": f"The year to {R[-1]['y']}, kept between 2% and 22%"}},
                 {"id": "past", "name": "Its own past", "say": "The average of its last years.", "set": avg, "why": say(f"The average of the years {R[0]['y'][-4:]} to {R[-1]['y'][-4:]}")},
                 {"id": "good", "name": "Its best year", "say": f"Every year is like the year to {best['y']}.", "set": pick(best), "why": say(f"The year to {best['y']}")},
                 {"id": "hard", "name": "Its worst year", "say": f"Every year is like the year to {worst['y']}.", "set": pick(worst), "why": say(f"The year to {worst['y']}")},
                 {"id": "loss", "name": "More bad loans", "say": "Every year, one rupee more is lost on each ₹100 of assets.", "set": {"exp": round(T0["exp"] + 1, 2)}, "why": {"exp": "The last four quarters, plus ₹1"}}]
        q = "The last four quarters, for ₹100 of assets"
        why = {"yld": q, "cof": q, "oth": q, "exp": q + ". Staff, branches, bad loans and wear together, because the yearly table does not split them", "grow": f"The middle one of its last {len(R)} years, so one merger does not set it. Kept between 2% and 22%", "tax": f"What it paid in the year to {full[-1]}", "pay": f"The average of {len(paid)} years", "pe": pw}
        debt = [None if g(L, "Total Assets", y) is None else z(L, "Borrowing", y) + z(L, "Deposits", y) for y in [*full, last]]
        H = {"s": at(P, "Revenue"), "int": at(P, "Interest"), "oi": at(P, "Other Income"), "ex": [None if a is None else a + (b or 0) for a, b in zip(at(P, "Expenses"), at(P, "Depreciation"))], "pbt": at(P, "Profit before tax"), "np": at(P, "Net Profit"), "eps": at(P, "EPS in Rs"),
             "a": at(L, "Total Assets", True), "fund": debt, "due": at(L, "Other Liabilities", True), "eq": [None if a is None else a + (b or 0) for a, b in zip(at(L, "Reserves", True), at(L, "Equity Capital", True))]}
        return {**out, "open": {"a": tot(last), "eq": eq, "due": z(L, "Other Liabilities", last), "fund": debt[-1], "own": round(own, 4)}, "terms": T0, "why": why, "cases": cases, "h": H, "roe5": d["terms"]["roe"]}
    return B.mem(("fwd1", OWN, D.OWN, D.TERMS.stat().st_mtime_ns, D.FILED.stat().st_mtime_ns, A.BOOK.stat().st_mtime_ns, M.mark(con), i, date.today().isoformat()), build)


def run(d, case="past"):
    c = next(k for k in d["cases"] if k["id"] == case)
    t = {**d["terms"], **c["set"]}
    return goods(d["base"], d["open"], t, d["x"]) if d["kind"] == "goods" else bank(d["base"], d["open"], t, None)


def category(con, key):
    def build():
        import front as F
        rows, no = [], []
        for i, u in F.universe(con, key).items():
            d = start(con, i)
            if d.get("miss"):
                no.append([d["name"], d["miss"]])
                continue
            r, n = run(d), d["base"]["n"]
            pe = (d["x"] if d["kind"] == "goods" else d["terms"])["pe"]
            e0 = d["h"]["np"][-1] * d["open"]["own"] / n
            rows.append({"isin": i, "name": d["name"], "seg": u[1], "b": round(u[2], 2), "w": round(u[3], 2), "kind": d["kind"], "pe": pe, "ret": r1(worth(r, pe, d["price"], n, YEARS)), "low": r1(worth(r, pe * .7, d["price"], n, YEARS)),
                         "eg": r1(100 * ((r[-1]["eps"] / e0) ** (1 / YEARS) - 1)) if e0 > 0 and r[-1]["eps"] > 0 else None, "d0": round(d["open"]["debt"]) if d["kind"] == "goods" else None, "d1": round(r[-1]["debt"]) if d["kind"] == "goods" else None, "c1": round(r[-1]["cash"]) if d["kind"] == "goods" else None,
                         "cov": r1(min(a["e"] / a["int"] for a in r)) if d["kind"] == "goods" and all(a["int"] > 0 for a in r) else None, "safe": r1(r[-1]["safe"]) if d["kind"] == "lender" else None})
        return {"rows": rows, "no": no}
    return B.mem(("fwd", OWN, D.OWN, A.BOOK.stat().st_mtime_ns, M.mark(con), key, date.today().isoformat()), build)


def page(con, key, i=None):
    if key not in B.base(con)["schemes"]:
        return {"found": False, "why": "Choose a fund first."}
    src = [["Accounts", "company filings as collected by Screener", "https://www.screener.in", "outside"], ["Cash in the bank", "half yearly balance sheets filed with the NSE", "https://www.nseindia.com/companies-listing/corporate-filings-financial-results", "filed"], ["The years ahead", "sums on the terms shown", "ours"]]
    if not i:
        return {"found": True, "src": src, **category(con, key)}
    import front as F
    u = F.universe(con, key).get(i)
    return {"found": True, "src": src, "one": {**start(con, i), "w": round(u[3], 2) if u else 0, "b": round(u[2], 2) if u else 0}}


def agree(d, rows):
    """The largest gap between the two sides of any year's balance sheet, ₹ crore."""
    return max(abs(r["fa"] + r["inv"] + r["cash"] + r["net"] - r["debt"] - r["eq"]) if d["kind"] == "goods" else abs(r["a"] - r["eq"] - r["due"] - r["fund"]) for r in rows)


def _selftest(con=None):
    b, c = {"s": 1000, "m": 10, "n": 10}, {"g": 10, "m": 10, "mr": 1, "tax": 25, "capex": 6, "dep": 4, "wc": 10}
    o = {"fa": 400, "inv": 50, "cash": 50, "net": 100, "debt": 200, "eq": 400, "own": 1}
    r = goods(b, o, c, {"pay": 20, "oi": 6, "kd": 10, "rep": 0, "pe": 20})[0]
    # by hand: sales 1100, operating profit 110, wear 44, other income 6, interest 20, before tax 52, tax 13, profit 39, dividend 7.8
    assert [round(r[k], 6) for k in ("pbt", "np", "div", "ocf")] == [52, 39, 7.8, 87] and abs(r["cash"] - (50 + 87 - 66 + 6 - 20 - 7.8)) < 1e-9
    poor = goods(b, {**o, "cash": 0, "inv": 0, "net": 150}, {**c, "capex": 30}, {"pay": 0, "oi": 0, "kd": 10, "rep": 0, "pe": 20})
    assert all(q["cash"] >= 0 for q in poor) and poor[0]["new"] > 0
    k = bank({"n": 10}, {"a": 1000, "eq": 100, "due": 50, "fund": 850, "own": 1}, {"grow": 10, "yld": 9, "cof": 5, "oth": 1, "exp": 3, "tax": 25, "pay": 20}, None)[0]
    assert abs(k["np"] - 1050 * .02 * .75) < 1e-9 and abs(k["a"] - k["eq"] - k["due"] - k["fund"]) < 1e-9
    assert abs(worth([{"eps": 10, "div": 0}], 11, 100, 1, 1) - 10) < 1e-9
    if con is None:
        return
    import sqlite3
    o = sqlite3.connect(f"file:{A.BOOK.as_posix()}?mode=ro", uri=True)
    n = 0
    for (i,) in o.execute("SELECT isin FROM book").fetchall():
        d = start(con, i)
        if d.get("miss"):
            continue
        for k in d["cases"]:
            rows = run(d, k["id"])
            assert agree(d, rows) < max(3, .002 * (d["h"].get("tot") or d["h"].get("a"))[-1]), (d["name"], k["id"], agree(d, rows))          # the filed sheet itself is rounded to a crore
            assert all(math.isfinite(v) for r in rows for v in r.values() if isinstance(v, float)), d["name"]
            if d["kind"] == "goods":
                f = [x["f"] for x in D.value(d["base"], {**d["terms"], **k["set"]})["rows"][:YEARS]]
                assert all(abs(a - r["f"]) < 1e-6 for a, r in zip(f, rows)), d["name"]                                                       # the same free cash as the DCF
                t = {**d["terms"], **k["set"]}
                for r in rows:                                                                                                              # and it can be walked from this page's own lines
                    assert abs(r["ocf"] - r["cap"] - (max(0, r["e"] - r["dep"]) * t["tax"] / 100 - r["tax"]) - r["f"]) < 1e-6, d["name"]
        n += 1
    assert n > 400, n
