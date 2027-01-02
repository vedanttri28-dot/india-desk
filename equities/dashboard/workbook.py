"""The model page: one company as a workbook of profit, balance sheet, cash flow and DCF, by year and by quarter, where every term can be moved.

  page(con, key, isin)    the filed years and quarters, what the sums open from, its filed shares of fuel and currency, and what followed the company years most like it

The sums themselves are in web/assets/model.js. With nothing moved they give the same value as the DCF page (dcf.value) and the same statements as forward.goods.
What history suggests comes from scripts/precedents.py, which also tested it: see `test` in config/precedents.json.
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
import dcf as D
import drivers as V
import forward as F
import model as M
import notes as N
import precedents as P

OWN = N.mark(Path(__file__))
RULES = ROOT / "config/policy_cases.json"
r1 = lambda v, n=1: None if v is None else round(v, n)


def record():
    return B.mem(("precedents", P.OUT.stat().st_mtime_ns), lambda: json.loads(P.OUT.read_text(encoding="utf-8")))


def like(i, goods, L):
    """What followed the company years most like this company's latest year."""
    R = record()
    full = [x for x in L if x["s"]]
    if len(full) < 4:
        return None
    a, b, c = full[-1], full[-2], full[-4]
    if min(a["s"], b["s"], c["s"]) <= 0:
        return None
    me = (math.log10(a["s"]), a["m"], 100 * (a["s"] / b["s"] - 1), 100 * ((a["s"] / c["s"]) ** (1 / 3) - 1))
    near = P.near([r for r in R["rows"] if r[0] != i], me, int(goods))
    f = P.after(near)
    five = [100 * (math.prod(1 + g / 100 for g in r[7]) ** .2 - 1) for r in near if all(g is not None for g in r[7])]
    five_m = [r[8][-1] for r in near if r[8][-1] is not None]
    q = lambda v: [r1(x) for x in st.quantiles(v, n=4)] if len(v) >= 20 else None
    return {"me": [r1(x) for x in me[1:]], "n": len(near), "firms": len({r[0] for r in near}), "g": f["g"], "m": f["m"], "g5": q(five), "n5": len(five), "m5": q(five_m),
            "test": [t for t in R["test"] if t["goods"] == int(goods)], "on": R["on"], "span": [min(r[1] for r in near), max(r[1] for r in near)]}


def world(con):
    """Oil, the rupee and metals: today's level, where each stood a year after any month on file, and its yearly averages."""
    W, out = record()["world"], {}
    now = {"oil": "BRENT_FUT", "fx": "USDINR", "alu": "ALUMINIUM_FUT", "cop": "COPPER_FUT", "gas": "NATGAS_FUT"}
    for k, e in now.items():
        if k in W:
            r = con.execute("SELECT close, date FROM price_daily WHERE entity = ? AND close > 0 ORDER BY date DESC LIMIT 1", (e,)).fetchone()
            out[k] = {**{x: W[k][x] for x in ("name", "from", "n", "q", "stay", "goes", "fy")}, "now": r and round(r[0], 2), "on": r and N.day(r[1]) if hasattr(N, "day") else r and r[1]}
    return out


def one(con, i):
    def build():
        d = F.start(con, i)
        if d.get("miss"):
            return d
        t, goods = D.tables(i), d["kind"] == "goods"
        pl, bs, cf, qs = t["profit-loss"], t["balance-sheet"], t.get("cash-flow") or {}, t.get("quarters") or {}
        ys = [y for y in pl["_"] if re.fullmatch(r"[A-Z][a-z]{2} \d{4}", y) and y in bs["_"]]
        at = lambda T, k, cols: [(T.get(k) or {}).get(c) for c in cols]
        two = lambda a, b: [None if x is None else x + (y or 0) for x, y in zip(a, b)]
        less = lambda a, b: [None if x is None or y is None else x - y for x, y in zip(a, b)]
        last = d["last"]
        col, bal = [*ys, *(["TTM"] if "TTM" in pl["_"] else [])], [*ys, *([last] if "TTM" in pl["_"] else [])]
        if goods:
            H = {"s": at(pl, "Sales", col), "e": at(pl, "Operating Profit", col), "cost": at(pl, "Expenses", col), "fa": two(at(bs, "Fixed Assets", bal), at(bs, "CWIP", bal)), "inv": at(bs, "Investments", bal), "net": less(at(bs, "Other Assets", bal), at(bs, "Other Liabilities", bal)), "debt": at(bs, "Borrowings", bal)}
        else:
            H = {"s": at(pl, "Revenue", col), "ex": two(at(pl, "Expenses", col), at(pl, "Depreciation", col)), "a": at(bs, "Total Assets", bal), "fund": two(at(bs, "Borrowing", bal), at(bs, "Deposits", bal)), "due": at(bs, "Other Liabilities", bal)}
        H |= {"dep": at(pl, "Depreciation", col), "oi": at(pl, "Other Income", col), "int": at(pl, "Interest", col), "pbt": at(pl, "Profit before tax", col), "np": at(pl, "Net Profit", col), "eps": at(pl, "EPS in Rs", col), "pay": at(pl, "Dividend Payout %", col),
              "eq": two(at(bs, "Reserves", bal), at(bs, "Equity Capital", bal)), "ocf": at(cf, "Cash from Operating Activity", ys), "icf": at(cf, "Cash from Investing Activity", ys), "ccf": at(cf, "Cash from Financing Activity", ys)}
        qc = [c for c in qs.get("_", []) if re.fullmatch(r"[A-Z][a-z]{2} \d{4}", c)]
        qv = lambda k: at(qs, k, qc)
        Q = {"cols": qc, "s": qv("Sales" if goods else "Revenue"), "e": qv("Operating Profit"), "cost": qv("Expenses"), "dep": qv("Depreciation"), "oi": qv("Other Income"), "int": qv("Interest"), "pbt": qv("Profit before tax"), "np": qv("Net Profit"), "eps": qv("EPS in Rs")}
        Q["ex"] = two(Q["cost"], Q["dep"])
        ok = len(qc) >= 4 and all((x or 0) > 0 for x in Q["s"][-4:])
        share = [x / sum(Q["s"][-4:]) for x in Q["s"][-4:]] if ok else [.25] * 4
        sea = [0] * 4                                                             # how far the margin of each quarter usually is from its year's
        if goods and ok and len(qc) >= 8:
            full = len(qc) // 4
            G = [[], [], [], []]
            for k in range(1, full + 1):
                a, b = len(qc) - 4 * k, len(qc) - 4 * (k - 1)
                s, e = Q["s"][a:b], Q["e"][a:b]
                if all((x or 0) > 0 for x in s) and all(x is not None for x in e):
                    y = 100 * sum(e) / sum(s)
                    for j in range(4):
                        G[j].append(100 * e[j] / s[j] - y)
            if G[0]:
                sea = [st.mean(g) for g in G]
                off = sum(a * b for a, b in zip(sea, share))
                sea = [round(x - off, 3) for x in sea]
                sea[3] = -sum(a * b for a, b in zip(sea[:3], share)) / share[3]       # the four together move nothing in the year
        ex = V.filed(con, [i]).get(i, {})
        base = D.company(con, i)["terms"]                                       # the DCF page's own terms: a lender's rate and end return are not among the statement terms
        sh = lambda k: ex.get(k) and {"v": ex[k][0], "url": ex[k][1], "on": ex[k][2], "page": ex[k][3]}
        out = {**d, "dcf": base, "hcols": ["Last 4 quarters" if c == "TTM" else c for c in col], "H": H, "Q": Q, "share": share, "sea": sea, "cost": A.split(d.get("sym"), d["base"]["m"]) if goods else None,
               "ex": {"fuel": sh("BU.fuel_cost_share"), "fxr": sh("BU.fx_revenue_share"), "fxc": sh("BU.fx_cost_share"), "raw": sh("BU.raw_material_share")}, "rules": [r for r in json.loads(RULES.read_text(encoding="utf-8")) if r["kind"] == d["kind"]]}
        if goods:
            L = [{"s": s, "m": 100 * e / s if s and e is not None else None} for c, s, e in zip(col, H["s"], H["e"]) if c != "TTM"]
        else:
            L = [{"s": a, "m": 100 * n / a if a and n is not None else None} for c, a, n in zip(col, H["a"], H["np"]) if c != "TTM"]
        out["like"] = like(i, goods, [x for x in L if x["m"] is not None])
        out["world"] = world(con)
        return out
    return B.mem(("book3", OWN, F.OWN, D.OWN, D.TERMS.stat().st_mtime_ns, D.FILED.stat().st_mtime_ns, A.BOOK.stat().st_mtime_ns, P.OUT.stat().st_mtime_ns, RULES.stat().st_mtime_ns, M.mark(con), i, date.today().isoformat()), build)


def page(con, key, i=None):
    f = F.page(con, key, i)
    return f if not i or not f.get("found") else {**f, "one": {**one(con, i), "w": f["one"]["w"], "b": f["one"]["b"]}}
