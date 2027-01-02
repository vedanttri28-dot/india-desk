"""What the shares that multiplied had in common before they did, against the ones that went nowhere.

  accounts   every company with ten years of accounts, at five starting points (June 2019 to June 2023), using only what was published by then, and the three years after
  why        the rise since June 2022 split into more sales, fatter margins and a higher price for each rupee of profit
  calls      what managements said before June 2022 (config/pattern_calls.json, built by scripts/pattern_calls.py) and whether it held in other sectors later
  now        who shows the same signs today. A sign is not a forecast.

  page(con, key, sector="Automobiles")
"""
import json
import math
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
import today as T

OWN = N.mark(Path(__file__))
CALLS = ROOT / "config/pattern_calls.json"
STARTS, SPAN, MAIN = (2019, 2020, 2021, 2022, 2023), 36, 2022
BIG, FLAT = 4.0, 1.5                                                             # since June 2022: rose four times or more; rose by half or less
SPLIT = {"INE640A01023": "2025-10"}                                              # moved a large business into a new company; not in the exchange's list of demergers on file
M = {  # name, what it is, more or less, how to print
    "ps": ("Cheap for its sales", "market value for each rupee of sales", -1, "x"), "size": ("Small", "yearly sales in ₹ crore", -1, "cr"), "inst": ("Few big owners", "held by funds, insurers and foreign funds", -1, "%"),
    "pe": ("Cheap for its profit", "price for each rupee of yearly profit", -1, "x"), "grew": ("Little new plant before", "plant today against three years before", -1, "x"), "build": ("Little plant half built", "plant under construction against plant in use", -1, "%"),
    "droce": ("Returns rising", "change in return on capital over three years", 1, "pts"), "past": ("Sales already growing", "sales against three years before", 1, "x"), "cash": ("Cash collected", "operating cash out of operating profit", 1, "%"),
    "prom": ("Promoters own more", "held by promoters", 1, "%"), "dprom": ("Promoters added", "change in promoter holding over two years", 1, "pts"),
    "roce": ("Low return on capital", "yearly return on the money in the business", -1, "%"), "margin": ("Thin margins", "operating profit out of sales", -1, "%"), "debt": ("More debt", "borrowings against owners' money", 1, "x")}
WEAK = {"roce", "margin", "debt", "size"}                                        # the list is today's companies: weak ones that failed are gone, and small ones are on it because they grew
r2 = lambda v, n=2: None if v is None or v != v else round(float(v), n)


def at(row, y):
    """The figure of the year that ended by March of y."""
    for k in (f"Mar {y}", f"Dec {y - 1}", f"Sep {y - 1}", f"Jun {y - 1}"):
        for lab in (k, k + " (S)"):
            if row and row.get(lab) is not None:
                return row[lab]


def traits(t, y, price, new=False):
    P, L, K, R, H = (t.get(k) or {} for k in ("profit-loss", "balance-sheet", "cash-flow", "ratios", "shareholding-year"))
    bank = "Financing Profit" in P or "Deposits" in L
    S, O, NP, EPS = P.get("Sales") or P.get("Revenue") or {}, P.get("Operating Profit") or {}, P.get("Net Profit") or {}, P.get("EPS in Rs") or {}
    over = lambda a, b: a / b if a is not None and b is not None and b > 0 else None
    less = lambda a, b: a - b if a is not None and b is not None else None
    s, n, e = [(r.get("TTM") if new and r.get("TTM") is not None else at(r, y)) for r in (S, NP, EPS)]
    roce = R.get("ROCE %") or R.get("ROE %")
    own = [at(H.get(k), y) for k in ("FIIs", "DIIs")]
    x = {"size": s, "past": over(s, at(S, y - 3)), "roce": at(roce, y), "droce": less(at(roce, y), at(roce, y - 3)), "pe": over(price, e), "ps": over(price * n / e, s) if e and n and n / e > 0 else None,
         "prom": at(H.get("Promoters"), y), "dprom": less(at(H.get("Promoters"), y), at(H.get("Promoters"), y - 2)), "inst": sum(v or 0 for v in own) if any(v is not None for v in own) else None}
    if not bank:
        o, eq, fa = at(O, y), (at(L.get("Equity Capital"), y) or 0) + (at(L.get("Reserves"), y) or 0), at(L.get("Fixed Assets"), y)
        pc = lambda v: None if v is None else 100 * v
        x |= {"margin": pc(over(o, s)), "cash": pc(over(at(K.get("Cash from Operating Activity"), y), o)), "debt": over(at(L.get("Borrowings"), y), eq), "build": pc(over(at(L.get("CWIP"), y), fa)), "grew": over(fa, at(L.get("Fixed Assets"), y - 3))}
    return x


def rank(v):
    """Places from 0 to 1, ties shared."""
    s = sorted(v); n = len(v) - 1
    lo, hi = {}, {}
    for k, a in enumerate(s):
        lo.setdefault(a, k); hi[a] = k
    return [(lo[a] + hi[a]) / 2 / n for a in v]


def tie(a, b):
    ma, mb = st.fmean(a), st.fmean(b)
    d = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / d if d else 0.0


def split(t, a, z):
    """How the price got from a to z: sales, margin, and what is paid for a rupee of operating profit. Each as a multiple; the three multiply to the whole."""
    P = t.get("profit-loss") or {}
    S, O = P.get("Sales") or {}, P.get("Operating Profit") or {}
    s0, o0, s1, o1 = at(S, MAIN), at(O, MAIN), S.get("TTM") or S.get("Mar 2026"), O.get("TTM") or O.get("Mar 2026")
    if not all(v and v > 0 for v in (s0, o0, s1, o1)):
        return None
    g, m = s1 / s0, (o1 / s1) / (o0 / s0)
    return [r2(g), r2(m), r2(z / a / g / m)]


def every(con):
    def build():
        F, px = B.facts(con), E.prices(con)
        D = {i: t for i in F if i in px for t in [DC.tables(i)] if t and t.get("profit-loss")}
        gone = defaultdict(list)
        for i, d in con.execute("SELECT isin, effective_at FROM mechanical_event WHERE kind='demerger'"):
            gone[i].append(d[:7])
        for i, d in SPLIT.items():
            gone[i].append(d)
        cols = {i: px[i] for i in D}; ix = {m: k for k, m in enumerate(px.index)}; end = len(px) - 1
        def sample(y, span):
            a = ix.get(f"{y}-06"); z = min(a + span, end) if a is not None else None
            out = {}
            for i, t in D.items() if a is not None else ():
                p, q = cols[i].iloc[a], cols[i].iloc[z]
                if p == p and q == q and not any(px.index[a] < d <= px.index[z] for d in gone[i]):
                    out[i] = {"m": q / p, "x": traits(t, y, p)}
            return out
        by = {y: sample(y, SPAN) for y in STARTS}
        long = sample(MAIN, 10 ** 6)
        now = {i: traits(t, int(px.index[-1][:4]), cols[i].dropna().iloc[-1], True) for i, t in D.items() if len(cols[i].dropna())}
        # one test per measure and start: place within the sector before, place within the sector after
        def places(smp, k, least=8):
            sec = defaultdict(list)
            for i, r in smp.items():
                if r["x"].get(k) is not None:
                    sec[F[i]["sector"]].append(i)
            a, b = {}, {}
            for v in sec.values():
                if len(v) >= least:
                    a.update(zip(v, rank([smp[i]["x"][k] for i in v]))); b.update(zip(v, rank([smp[i]["m"] for i in v])) if "m" in smp[v[0]] else {})
            return a, b
        P, links = {}, {}
        for k in M:
            links[k] = []
            for y in STARTS:
                a, b = places(by[y], k); P[(k, y)] = a
                links[k].append(r2(tie(list(a.values()), [b[i] for i in a])) if len(a) > 30 else None)
        held = [k for k in M if all(v is not None and v * M[k][2] > .03 for v in links[k]) and abs(st.fmean(links[k])) >= .08]
        use = [k for k in held if k not in WEAK]
        def signs(pl, i):
            have = [k for k in use if i in pl[k]]
            return [k for k in have if (pl[k][i] if M[k][2] > 0 else 1 - pl[k][i]) >= 2 / 3], len(have)
        proof = []
        for y in STARTS:                                                         # the signs are chosen from the other four years, then tried on this one
            rest = [k for k in M if k not in WEAK and all(links[k][n] is not None and links[k][n] * M[k][2] > .03 for n, z in enumerate(STARTS) if z != y)]
            score = {i: st.fmean(v) for i in by[y] for v in [[P[(k, y)][i] if M[k][2] > 0 else 1 - P[(k, y)][i] for k in rest if i in P[(k, y)]]] if len(v) >= 3}
            o = sorted(score, key=score.get); q = max(1, len(o) // 5); g = lambda v: [r2(st.median(by[y][i]["m"] for i in v)), round(100 * sum(by[y][i]["m"] >= 3 for i in v) / len(v))]
            cut = st.median(r["x"]["size"] for r in by[y].values() if r["x"]["size"])
            big = [i for i in o if (by[y][i]["x"]["size"] or 0) >= cut]; bq = max(1, len(big) // 5)
            proof.append({"y": y, "n": len(o), "most": g(o[-q:]), "least": g(o[:q]), "all": g(o), "big": [g(big[-bq:]), g(big[:bq])]})       # the larger half would be on the list whether or not they rose
        NP = {k: places({i: {"x": x} for i, x in now.items()}, k)[0] for k in M}
        return {"F": {i: (F[i]["name"], F[i]["sector"]) for i in D}, "long": long, "links": links, "held": held, "use": use, "proof": proof, "n": [len(by[y]) for y in STARTS],
                "now": {i: signs(NP, i) for i in now}, "nowx": now, "why": {i: split(D[i], cols[i].iloc[ix[f"{MAIN}-06"]], cols[i].iloc[end]) for i in long}, "to": px.index[-1]}
    return B.mem(("patterns", OWN), build)


def calls():
    return B.mem(("pattern_calls", N.mark(CALLS)), lambda: json.loads(CALLS.read_text(encoding="utf8"))) if CALLS.exists() else None


def page(con, key, sector="Automobiles"):
    x = every(con); L, F = x["long"], x["F"]
    secs = sorted({F[i][1] for i in L}, key=lambda s: -sum(F[i][1] == s for i in L))
    secs = [s for s in secs if sum(F[i][1] == s for i in L) >= 10 and s != "Not classified"]
    sector = sector if sector in secs else "Automobiles"
    me = sorted((i for i in L if F[i][1] == sector), key=lambda i: -L[i]["m"])
    grp = lambda m: 1 if m >= BIG else -1 if m <= FLAT else 0
    win, flat = [i for i in me if grp(L[i]["m"]) > 0], [i for i in me if grp(L[i]["m"]) < 0]
    mid = lambda v, k: r2(st.median(z), 2) if len(z := [L[i]["x"][k] for i in v if L[i]["x"].get(k) is not None]) >= 3 else None
    rows = [{"k": k, "win": mid(win, k), "flat": mid(flat, k), "links": x["links"][k], "held": k in x["held"], "weak": k in WEAK} for k in M]
    w = mine(con, key)
    rise = [{"isin": i, "name": F[i][0], "m": r2(L[i]["m"], 1), "g": grp(L[i]["m"]), "why": x["why"].get(i)} for i in me]
    parts = [r["why"] for r in rise if r["g"] > 0 and r["why"]]
    avg = [r2(math.exp(st.fmean(math.log(p[n]) for p in parts))) for n in range(3)] if len(parts) >= 2 else None
    C, said = calls(), None
    late = {r[0]: r for r in C["late"]} if C else {}
    notes = [{**z, "name": F[z["isin"]][0], "m": r2(L[z["isin"]]["m"], 1), "g": 1 if L[z["isin"]]["m"] >= (BIG * FLAT) ** .5 else -1, "call": T.month(z["call"])} for z in C["notes"] if z["isin"] in L and F[z["isin"]][1] == sector] if C else []
    if notes:                                                                   # read side by side, even where too few companies are on file to count words
        said = {"rows": [], "notes": notes, "n": [sum(z["g"] > 0 for z in notes), sum(z["g"] < 0 for z in notes)]}
    if C and sector in C["test"]:
        K = list(C["themes"]); g = defaultdict(list)
        for r in C["early"]:
            g[r[0]].append(r[2:])
        med = {i: [st.median(z[n] for z in v) for n in range(len(K))] for i, v in g.items() if i in L and F[i][1] == sector}
        a, b = [i for i in med if grp(L[i]["m"]) > 0], [i for i in med if grp(L[i]["m"]) < 0]
        t, luck = C["test"][sector], 1.96 / math.sqrt(max(len(med) - 1, 1))      # a link weaker than this turns up by luck one time in twenty or more
        link = lambda n: r2(tie(rank([v[n] for v in med.values()]), rank([L[i]["m"] for i in med])))
        if len(a) >= 5 and len(b) >= 5:
            said = {"rows": [{"k": k, "name": C["themes"][k], "win": r2(st.fmean(med[i][n] for i in a), 1), "flat": r2(st.fmean(med[i][n] for i in b), 1), "here": link(n), "there": t[k], "sure": abs(link(n)) > luck} for n, k in enumerate(K)],
                    "n": [len(a), len(b), len(med), sum(len(g[i]) for i in med)], "test": [t["calls"], t["companies"]],
                    "notes": notes}
    talk = {}
    if C:
        K = list(C["themes"])
        grpd = defaultdict(list)
        for i, r in late.items():
            if i in F:
                grpd[F[i][1]].append(i)
        for v in grpd.values():
            if len(v) >= 6:
                for k in ("orders", "target"):
                    for i, p in zip(v, rank([late[i][2 + K.index(k)] for i in v])):
                        if p >= 2 / 3:
                            talk.setdefault(i, []).append(k)
    now = []
    for i in (i for i in x["now"] if F[i][1] == sector):
        s, of = x["now"][i]
        if of >= 3:
            now.append({"isin": i, "name": F[i][0], "signs": s, "of": of, "talk": talk.get(i, []), "heard": i in late, "w": r2(w.get(i)), "pe": r2(x["nowx"][i].get("pe"), 0), "ps": r2(x["nowx"][i].get("ps"), 1)})
    now.sort(key=lambda r: (-len(r["signs"]) - len(r["talk"]), r["name"]))
    return {"found": True, "sector": sector, "sectors": secs, "from": f"June {MAIN}", "to": T.month(x["to"]), "starts": list(STARTS), "names": {k: list(v) for k, v in M.items()}, "themes": C["themes"] if C else {}, "rows": rows, "use": x["use"],
            "count": [len(win), len(flat), len(me)], "rise": rise, "avg": avg, "proof": x["proof"], "said": said, "now": now, "n": x["n"], "src": SRC}


def mine(con, key):
    """{isin: weight} of the chosen fund."""
    import mine as MI, pm
    un = pm.unit(con, key, None) if key in B.base(con)["schemes"] else None
    return {i: v[0] for i, v in MI.ours(con, un, 0).items() if v[0]} if un else {}


SRC = [["Accounts and who owns the company", "yearly filings as collected by Screener", "https://www.screener.in/", "outside"], ["Prices", "month end closes, splits and bonus shares taken out", "https://www.nseindia.com/all-reports", "filed"],
       ["What managements said", "call transcripts filed with the exchanges or on company sites", "https://www.bseindia.com/corporates/ann.html", "filed"], ["Places, splits of the rise and tests", "sums on the above", None, "ours"]]


def _selftest(con=None):
    assert rank([3, 1, 2]) == [1, 0, .5] and rank([1, 1, 2]) == [.25, .25, 1]
    assert abs(tie([0, .5, 1], [1, .5, 0]) + 1) < 1e-9
    t = {"profit-loss": {"Sales": {"Mar 2022": 100, "TTM": 200}, "Operating Profit": {"Mar 2022": 10, "TTM": 40}}}
    assert split(t, 10, 60) == [2, 2, 1.5] and at({"Mar 2022 (S)": 5}, 2022) == 5
    if con is None:
        return
    d = page(con, "s-uti-utitransportationandlogistics")
    assert d["found"] and d["count"][0] >= 5 and len(d["use"]) >= 2
    for v in d["names"].values():
        T.assert_plain(v[0]); T.assert_plain(v[1])
    for s in ("Consumer goods", "Consumer durables", "Consumer services", "Metals and mining", "Chemicals", "Construction"):
        w = page(con, "s-uti-utitransportationandlogistics", s)["said"]
        assert w["notes"] and not w["rows"] and all(n["m"] >= BIG - .1 or n["m"] <= FLAT + .05 for n in w["notes"]), s
        for n in w["notes"]:
            T.assert_plain(n["why"])
    for s in calls()["test"]:
        w = page(con, "s-uti-utitransportationandlogistics", s)["said"]
        assert w and w["n"][0] >= 5 and w["n"][1] >= 5 and {n["g"] for n in w["notes"]} == {1, -1}, s
        assert all(n["m"] >= BIG - .1 if n["g"] > 0 else n["m"] <= FLAT + .05 for n in w["notes"]), [(n["name"], n["m"]) for n in w["notes"]]
        for n in w["notes"]:
            T.assert_plain(n["why"])
