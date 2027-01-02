"""Who is winning market share, in the industries the chosen fund is in.

  page(con, key)   every listed company of each industry the fund or its benchmark holds: sales of thirteen quarters, margin, and what the fund, its benchmark and its rivals hold

Share is a company's sales out of the sales of the listed companies here that filed both quarters. Unlisted companies and imports are not in it, and the page says so.
The page does the sums, so any quarter can be picked. Figures: filed quarterly accounts as collected by Screener (proof.accounts). Change the fund and the industries change with it.
"""
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

import boat as B
import notes as N
import proof as X
import rivals as R
import today as T

ROOT = Path(__file__).resolve().parents[1]
OWN = N.mark(Path(__file__))
WHEELS = {"Cars and SUVs", "Two and three wheelers", "Trucks and buses", "Tractors"}
SAY = {"Computers - Software & Consulting": "IT services", "Non Banking Financial Company (NBFC)": "Lenders that are not banks", "Residential, Commercial Projects": "Property developers", "Private Sector Bank": "Private banks", "Public Sector Bank": "Government banks",
       "IT Enabled Services": "IT enabled services", "Cement & Cement Products": "Cement", "LPG/CNG/PNG/LNG Supplier": "City gas", "Telecom - Cellular & Fixed line services": "Telecom services", "Real Estate Investment Trusts (REITs)": "Property trusts (REITs)",
       "Business Process Outsourcing (BPO)/ Knowledge Process Outsourcing (KPO)": "Outsourced office work", "Depositories, Clearing Houses and Other Intermediaries": "Depositories and clearing houses"}


def groups(con, A):
    """isin -> its industry. A part of an industry with fewer than three companies here is no market to win: it goes by the wider industry instead."""
    seg, wide = R.segments(con), dict(con.execute("SELECT isin, broad_industry FROM company_classification"))
    n = Counter(seg.get(i) for i in A)
    return {i: s if n[s] > 2 or not wide.get(i) else wide[i] for i in A if (s := seg.get(i))}


def page(con, key):
    B.fresh(con)
    if key not in B.base(con)["schemes"]:
        return {"found": False}
    return B.mem(("turf", OWN, X.OWN, key, T.now().date().isoformat()), lambda: _page(con, key))


def _page(con, key):
    v, A = R.versus(con, key), X.accounts(con)
    if not v.get("found"):
        return {"found": False}
    last, G = v["months"][-1], groups(con, A)
    isin = {j: r[3] for j, r in enumerate(v["rows"])}
    hold = lambda w: {isin[j]: x for j, x in (w or {}).items()}
    me, b = hold(v["w"][key].get(last) or v["w"][key].get(v["months"][-2] if len(v["months"]) > 1 else last)), hold(v["b"].get(last))
    L = [hold(v["w"][f["key"]].get(f["months"][-1])) for f in v["funds"] if f["files"] and f["months"] and f["key"] != key]
    qs = sorted({q for i in A for q in A[i]["q"]})[-17:]
    wm, wb, rows = defaultdict(float), defaultdict(float), defaultdict(list)
    for i, g in G.items():
        wm[g] += me.get(i, 0)
        wb[g] += b.get(i, 0)
    for i, g in G.items():
        if wm[g] + wb[g] <= 0:
            continue
        q = A[i]["q"]
        s = [round(x) if (x := (q.get(k) or {}).get("sales")) is not None else None for k in qs]
        if sum(x is not None for x in s) < 5:
            continue
        m = [None if A[i]["lender"] else None if (x := (q.get(k) or {}).get("opm")) is None else round(x, 1) for k in qs]
        rows[g].append({"isin": i, "name": A[i]["name"], "s": s, "m": m, "w": round(me.get(i, 0), 2), "b": round(b.get(i, 0), 2), "peer": round(sum(x.get(i, 0) for x in L) / len(L), 2) if L else None, "url": A[i]["url"]})
    K = [{"name": SAY.get(g, g), "w": round(wm[g], 1), "b": round(wb[g], 1), "lender": all(A[r["isin"]]["lender"] for r in rows[g]), "rows": sorted(rows[g], key=lambda r: -(next((x for x in reversed(r["s"]) if x), 0)))} for g in rows]
    K.sort(key=lambda k: (-k["w"], -k["b"]))
    gone = round(sum(x for i, x in me.items() if not any(r["isin"] == i for g in rows.values() for r in g)), 1)
    return {"found": True, "bench": v["bench"]["name"], "funds": len(L), "on": T.month(last), "q": qs, "kinds": K, "gone": gone, "wheels": sum(wm[g] + wb[g] for g in WHEELS) >= 5,
            "src": [["Quarterly accounts", "Company filings as collected by Screener", "https://www.screener.in/", "filed"], ["Industries", "NSE's own classification of each company", "https://www.nseindia.com/", "filed"], ["Shares of each industry", "Our own sums of the filed sales", None, "ours"]]}


def _selftest():
    con = sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True)
    import front
    a, b = page(con, front.HOME), page(con, "s-nippon-nipponpharma")
    assert a["found"] and a["wheels"] and not b["wheels"] and b["kinds"][0]["name"] == "Pharmaceuticals" and a["kinds"][0]["name"] != "Pharmaceuticals"
    for p in (a, b):
        assert all(len(r["s"]) == len(p["q"]) for k in p["kinds"] for r in k["rows"]) and sum(k["w"] for k in p["kinds"]) + p["gone"] < 101
    print("turf selftest ok", [(k["name"], k["w"], len(k["rows"])) for k in a["kinds"]][:6], a["gone"], "|", [(k["name"], k["w"], len(k["rows"])) for k in b["kinds"]][:5], b["gone"])


if __name__ == "__main__":
    _selftest()
