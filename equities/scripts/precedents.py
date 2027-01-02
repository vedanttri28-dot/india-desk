"""What usually came next: every company year on file, with the five years that followed it. Writes config/precedents.json, which the model page reads.

  py -X utf8 scripts/precedents.py            read the saved accounts and the monthly prices of oil, the rupee and metals, test the method, write the file

A company is compared with the company years most like it: growth over the three years before, growth of the last year, margin and size.
The test uses, for every year, only what was already over by then. Companies that failed and left the list are missing, so the record leans high.
"""
import json
import math
import re
import sqlite3
import statistics as st
import sys
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "dashboard"), str(ROOT / "scripts"), str(ROOT)]
import assume as A
import dcf as D

OUT = ROOT / "config/precedents.json"
K, AHEAD = 200, 5
WORLD = {"oil": ("BZ=F", "Brent crude, $ a barrel"), "fx": ("INR=X", "Rupees for one US dollar"), "alu": ("ALI=F", "Aluminium, $ a tonne"), "cop": ("HG=F", "Copper, $ a pound"), "gas": ("NG=F", "Natural gas, $"), "steel": ("HRC=F", "US steel coil, $ a ton")}


def years():
    """[isin, year, goods?, sales, margin, growth 1y, growth 3y] for each full year; for a lender assets stand for sales and profit on assets for margin."""
    o = sqlite3.connect(f"file:{A.BOOK.as_posix()}?mode=ro", uri=True)
    ids = [r[0] for r in o.execute("SELECT isin FROM book ORDER BY isin")]
    o.close()
    out = {}
    for i in ids:
        try:
            t = D.tables(i)
        except Exception:
            continue
        P, L = t.get("profit-loss") or {}, t.get("balance-sheet") or {}
        goods = "Operating Profit" in P and "Sales" in P
        s = P.get("Sales") if goods else L.get("Total Assets")
        e = P.get("Operating Profit") if goods else P.get("Net Profit")
        if not s or not e:
            continue
        r = {int(y[-4:]): (s[y], 100 * e[y] / s[y]) for y in P["_"] if re.fullmatch(r"Mar \d{4}", y) and (s.get(y) or 0) > 0 and y in e}
        if len(r) > 3:
            out[i] = (goods, r)
    return out


def rows(Y):
    R = []
    for i, (goods, r) in Y.items():
        for y in sorted(r):
            if not all(k in r for k in (y - 1, y - 2, y - 3)):
                continue
            s, m = r[y]
            g1, g3 = 100 * (s / r[y - 1][0] - 1), 100 * ((s / r[y - 3][0]) ** (1 / 3) - 1)
            if abs(m) > 100 or g3 > 200 or g1 > 300:
                continue
            gs, ms = [], []
            for h in range(1, AHEAD + 1):
                ok = y + h in r and y + h - 1 in r
                gs.append(round(100 * (r[y + h][0] / r[y + h - 1][0] - 1), 1) if ok else None)
                ms.append(round(r[y + h][1] - m, 1) if y + h in r else None)
            R.append([i, y, int(goods), round(math.log10(s), 2), round(m, 1), round(g1, 1), round(g3, 1), gs, ms])
    return R


def near(R, me, goods, n=K):
    """The n company years most like this one. me: log10 sales, margin, growth 1y, growth 3y."""
    P = [r for r in R if r[2] == goods]
    w = [max(.1, st.pstdev([r[k] for r in P])) for k in (3, 4, 5, 6)]
    d = lambda r: (.25 * ((r[3] - me[0]) / w[0]) ** 2 + ((r[4] - me[1]) / w[1]) ** 2 + .5 * ((r[5] - me[2]) / w[2]) ** 2 + ((r[6] - me[3]) / w[3]) ** 2)
    return sorted(P, key=d)[:n]


def after(N):
    """For years 1 to 5: the middle and the middle half of growth, and of the change in margin."""
    out = {"g": [], "m": []}
    for k, at in (("g", 7), ("m", 8)):
        for h in range(AHEAD):
            v = sorted(r[at][h] for r in N if r[at][h] is not None)
            q = st.quantiles(v, n=4) if len(v) >= 20 else None
            out[k].append([round(q[1], 1), round(q[0], 1), round(q[2], 1), len(v)] if q else None)
    return out


def test(R, Y):
    """Sales h years later: the miss of this method, of carrying on the company's own pace, and of one middle number for everyone."""
    out = []
    for goods in (1, 0):
        for h in (1, 3):
            mine, own, flat, mm, same = [], [], [], [], []
            for y in range(2019, 2026 - h + 1):
                known = [[*r[:7], [g if r[1] + k + 1 <= y else None for k, g in enumerate(r[7])], [g if r[1] + k + 1 <= y else None for k, g in enumerate(r[8])]] for r in R if r[2] == goods and r[1] < y]
                known = [r for r in known if r[7][h - 1] is not None]
                if len(known) < 300:
                    continue
                mid = [st.median([r[7][k] for r in known if r[7][k] is not None]) for k in range(h)]
                for r in (r for r in R if r[2] == goods and r[1] == y and all(x is not None for x in r[7][:h])):
                    got = math.prod(1 + x / 100 for x in r[7][:h])
                    N = near([x for x in known if x[0] != r[0]], r[3:7], goods, 100)
                    f = after(N)
                    say = lambda G: 100 * abs(math.prod(1 + x / 100 for x in G) ** (1 / h) - got ** (1 / h))
                    pace = st.median([math.prod(1 + x / 100 for x in n[7][:h]) ** (1 / h) for n in N if all(x is not None for x in n[7][:h])])
                    mine.append(100 * abs(pace - got ** (1 / h)))                # the middle pace of the whole stretch, as the page suggests it
                    own.append(say([max(2, min(20, r[6]))] * h))
                    flat.append(say(mid))
                    mm.append(abs(f["m"][h - 1][0] - r[8][h - 1]))
                    same.append(abs(r[8][h - 1]))
            if mine:
                out.append({"goods": goods, "h": h, "n": len(mine), "mine": round(st.mean(mine), 1), "own": round(st.mean(own), 1), "flat": round(st.mean(flat), 1), "m": round(st.median(mm), 2), "msame": round(st.median(same), 2)})
                print(out[-1], flush=True)
    return out


def months(sym):
    """The last close of every month, from daily closes: the monthly feed leaves whole months out."""
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(sym)}?period1=946684800&period2=4102444800&interval=1d"
    r = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read())["chart"]["result"][0]
    v = {}
    for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]):
        if c and c > 0:
            v[datetime.fromtimestamp(t + r["meta"].get("gmtoffset", 0), timezone.utc).strftime("%Y-%m")] = round(c, 4)
    return dict(sorted(v.items()))


def force(k):
    """How far it stood twelve months later, every month on file; the yearly averages to March; and whether the pace of the last year told anything."""
    v = months(WORLD[k][0])
    M = list(v)
    L = [v[x] for x in M]
    year = lambda m: f"{int(m[:4]) + 1}{m[4:]}"
    by = {year(m): 100 * (v[year(m)] / v[m] - 1) for m in M if year(m) in v}   # by month, so a missing month never turns a year into thirteen
    ch = list(by.values())
    both = [(by[year(m)], x) for m, x in by.items() if year(m) in by]                # the move of a year, and the move of the year before it
    stay = [abs(x) for x, _ in both]
    goes = [abs(x - y) for x, y in both]
    fy = {}
    for m, x in v.items():
        fy.setdefault(int(m[:4]) + (int(m[5:]) > 3), []).append(x)
    fy = {y: round(st.mean(x), 4) for y, x in fy.items() if len(x) >= 10}
    q = [round(st.quantiles(ch, n=20)[j], 1) for j in (1, 4, 9, 14, 18)]
    return {"name": WORLD[k][1], "sym": WORLD[k][0], "from": M[0], "to": M[-1], "last": L[-1], "n": len(ch), "q": q, "stay": round(st.mean(stay), 1), "goes": round(st.mean(goes), 1), "fy": fy}


def main():
    Y = years()
    R = rows(Y)
    print(len(Y), "companies", len(R), "company years", flush=True)
    T = test(R, Y)
    W = {}
    for k in WORLD:
        try:
            W[k] = force(k)
            print(k, {x: W[k][x] for x in ("from", "to", "n", "q", "stay", "goes")}, flush=True)
        except Exception as e:
            print(k, "not read:", e)
    OUT.write_text(json.dumps({"on": date.today().isoformat(), "companies": len(Y), "rows": R, "test": T, "world": W}, separators=(",", ":")), encoding="utf-8")
    print("wrote", OUT.stat().st_size)


if __name__ == "__main__":
    main()
