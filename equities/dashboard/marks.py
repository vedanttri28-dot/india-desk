"""Are my trades better or worse? Every choice to buy or sell since the first file, marked against the benchmark, against luck, against what was sold to pay for it, and against the same marks for the rivals.

  a choice   a change of share count that stands out from that month's usual change, so money coming in or going out is not called a decision (mirror.trades)
  right      a share bought that then beat the benchmark, or one sold that then fell behind it, from the end of the month of the file
  luck       the same number of trades in the same months, with each share swapped for one drawn blind from what the category could own. The middle 90 of 100 draws is the band. Inside it, skill cannot be told from chance
  swap       in a month with both, the money weighted rise of what was bought less that of what was sold
  worth      the part of the fund that was traded x how far the share then ran from the benchmark

Files show month ends, so the price paid is not known and trades inside a month are not seen. Before costs and tax.

  page(con, key)   page(con, key, who)   who: a rival's key, to read its trades instead
"""
import random
import sqlite3
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(ROOT / "scripts"),) if p not in sys.path]
import boat as B
import mirror as MR
import notes as N
import rivals as R
import timeline as TL
import today as T

OWN = N.mark(Path(__file__))
SPANS, DRAWS, LEAST = (3, 6, 12), 300, 12                                        # months after; blind draws; fewest trades before a rate is shown
WHAT = {"N": "First purchase", "A": "Added", "T": "Cut", "X": "Sold out"}
r1 = lambda v, n=1: None if v is None or v != v else round(float(v), n)


def board(v):
    """(ran, could): how far share i ran from the benchmark in the h months after p, and the shares the category could own at p."""
    M, memo, pool = TL.tip(v), {}, {}

    def ran(i, p, h):
        if (i, p, h) not in memo:
            j = M.index(p)
            ps = M[j + 1:j + 1 + h] if h else M[j + 1:]
            memo[i, p, h] = MR.rel(v, i, ps) if ps and (not h or len(ps) == h) else None
        return memo[i, p, h]

    def could(p, h):
        if (p, h) not in pool:
            own = set(v["b"].get(p) or {}) | {i for f in v["funds"] if f["files"] for i in (v["w"][f["key"]].get(p) or {})}
            pool[p, h] = {i: x for i in sorted(own) for x in [ran(i, p, h)] if x is not None}
        return pool[p, h]
    return ran, could


def luck(L, could, h, seed=7):
    """What blind picks would have scored on the same trades: (low, usual, high) right in 100.
    A fund often trades one share several months running. Each draw therefore swaps a share for another one everywhere, so those months stay one decision and the band is not too narrow."""
    rnd, T_ = random.Random(seed), [(t["i"], could(t["p"], h), t["buy"]) for t in L]
    T_ = [x for x in T_ if x[1]]
    if not T_:
        return None
    every, lists = sorted({i for _, c, _ in T_ for i in c}), {id(c): list(c) for _, c, _ in T_}
    usual = sum(sum((x > 0) == b for x in c.values()) / len(c) for _, c, b in T_) / len(T_)
    got = []
    for _ in range(DRAWS):
        swap, n = {}, 0
        for i, c, b in T_:
            j = swap.get(i)
            if j is None:
                j = swap[i] = every[int(rnd.random() * len(every))]
            if j not in c:                                                       # that one was not to be had then: another for this month
                j = lists[id(c)][int(rnd.random() * len(c))]
            n += (c[j] > 0) == b
        got.append(100 * n / len(T_))
    got.sort()
    return [round(got[int(DRAWS * .05)]), round(100 * usual), round(got[int(DRAWS * .95) - 1])]


def mark(L, ran, could, h):
    """One line of marks for a list of trades."""
    D = [(t, x) for t in L for x in [ran(t["i"], t["p"], h)] if x is not None]
    if len(D) < LEAST:
        return {"n": len(D)}
    side = [(x if t["buy"] else -x) for t, x in D]
    return {"n": len(D), "right": round(100 * sum(x > 0 for x in side) / len(D)), "luck": luck([t for t, _ in D], could, h), "mid": r1(st.median(side)), "worth": r1(sum((t["bp"] or 0) * x / 1e4 for t, x in D), 2)}


def swaps(L, ran, h):
    """Months in which the fund both bought and sold by choice: [month, what was bought, what was sold, the difference]."""
    by = defaultdict(lambda: ([], []))
    for t in L:
        x = ran(t["i"], t["p"], h)
        if x is not None and t["cr"]:
            by[t["p"]][0 if t["buy"] else 1].append((abs(t["cr"]), x))
    avg = lambda z: sum(c * x for c, x in z) / sum(c for c, _ in z)
    return [[p, r1(avg(a)), r1(avg(b)), r1(avg(a) - avg(b))] for p, (a, b) in sorted(by.items()) if a and b]


def page(con, key, who=None):
    B.fresh(con)
    if key not in B.base(con)["schemes"]:
        return {"found": False, "why": "Choose a fund with a portfolio file first."}
    v = R.versus(con, key)
    who = who if who and any(f["key"] == who and f["files"] for f in v["funds"]) else key
    return B.mem(("marks", OWN, key, who), lambda: _page(con, v, key, who))


def _page(con, v, key, who):
    ran, could = board(v)
    ks = [f for f in v["funds"] if f["files"]]
    T0 = {f["key"]: MR.trades(v, f["key"])[0] for f in ks}
    L, seg = T0[who], lambda t: v["rows"][t["i"]][2]
    span = {}
    for h in SPANS:
        cut = lambda f: {"all": mark(f, ran, could, h), "buy": mark([t for t in f if t["buy"]], ran, could, h), "sell": mark([t for t in f if not t["buy"]], ran, could, h)}
        segs = defaultdict(list); [segs[seg(t)].append(t) for t in L]
        yrs = defaultdict(list); [yrs[t["p"][:4]].append(t) for t in L]
        part = [["What it was", [[WHAT[w], mark([t for t in L if t["what"] == w and t["buy"] == (w in "NA")], ran, could, h)] for w in "NATX"]],
                ["Size of the trade", [[n, mark([t for t in L if a <= abs(t["bp"] or 0) < z], ran, could, h)] for n, a, z in (("Under 0.1% of the fund", 0, 10), ("0.1% to 0.5%", 10, 50), ("0.5% or more", 50, 1e9))]],
                ["Part of the industry", [[s, mark(x, ran, could, h)] for s, x in sorted(segs.items(), key=lambda z: -len(z[1]))]], ["Year", [[y, mark(x, ran, could, h)] for y, x in sorted(yrs.items())]]]
        W = swaps(L, ran, h)
        span[h] = {"funds": [{"key": f["key"], "name": f["name"], "me": f["key"] == key, "who": f["key"] == who, **cut(T0[f["key"]]), "swap": (lambda s: {"n": len(s), "won": sum(x[3] > 0 for x in s), "mid": r1(st.median(x[3] for x in s))} if len(s) >= 6 else {"n": len(s)})(swaps(T0[f["key"]], ran, h))} for f in ks],
                   "parts": [[n, [[a, m] for a, m in rows if m.get("right") is not None]] for n, rows in part], "swaps": W}
    rows = []
    M = TL.tip(v)
    for t in L:
        j = M.index(t["p"]); near = set(M[max(0, j - 1):j + 2]); did = [0, 0]
        for f in ks:
            if f["key"] != who:
                d = [x for x in T0[f["key"]] if x["i"] == t["i"] and x["p"] in near]
                if d:
                    did[0 if d[-1]["buy"] == t["buy"] else 1] += 1
        r = v["rows"][t["i"]]
        rows.append({"isin": r[3], "name": r[1], "seg": r[2], "p": t["p"], "what": WHAT[t["what"]], "buy": t["buy"], "ch": r1(t["ch"], 0) if t["what"] in "AT" else None, "cr": r1(t["cr"]), "bp": r1((t["bp"] or 0) / 100, 2), "a": {h: r1(ran(t["i"], t["p"], h)) for h in (*SPANS, 0)}, "with": did[0], "against": did[1]})
    rows.reverse()
    me = next(f for f in v["funds"] if f["key"] == who)
    return {"found": True, "me": who == key, "key": who, "name": me["name"], "full": me["full"], "from": T.month(me["months"][0]), "to": T.month(me["months"][-1]), "spans": {str(h): s for h, s in span.items()}, "rows": rows, "funds": [[f["key"], f["name"], f["key"] == key] for f in ks], "bench": v["bench"]["name"],
            "say": {str(h): story(span[h], who == key, me["name"], h) for h in SPANS}, "src": [["Trades", "share counts in each house's monthly portfolio file, adjusted for splits and bonuses", None, "filed"], ["What the share did next", "NSE closing prices against the benchmark index", "https://www.nseindia.com/", "filed"], ["Right, luck and swaps", "our sums", None, "ours"]]}


def verdict(m):
    """better, worse or the same as blind picks."""
    return None if m.get("right") is None or not m["luck"] else 1 if m["right"] > m["luck"][2] else -1 if m["right"] < m["luck"][0] else 0


def story(s, me, name, h):
    """The answer in plain words. Nothing here is called skill unless it stands outside the band."""
    f = next(x for x in s["funds"] if x["who"]); a, you, your = f["all"], "You" if me else name, "Your" if me else f"{name}'s"
    if a.get("right") is None:
        return [f"There are too few trades old enough to judge over {h} months."]
    g = verdict(a)
    say = [f"{'Better than blind picks.' if g == 1 else 'Worse than blind picks.' if g == -1 else 'Neither better nor worse than blind picks.'} {a['right']} of every 100 trades were right after {h} months. Picking blind from the same shares in the same months would have given {a['luck'][1]}, and anything from {a['luck'][0]} to {a['luck'][2]} can be luck."]
    b, c = f["buy"], f["sell"]
    if b.get("right") is not None and c.get("right") is not None:
        d = (b["right"] - b["luck"][1]) - (c["right"] - c["luck"][1])
        if abs(d) >= 6:
            say.append(f"{your} {'purchases' if d > 0 else 'sales'} were the better half: {(b if d > 0 else c)['right']} in 100 right, against {(c if d > 0 else b)['right']} for the {'sales' if d > 0 else 'purchases'}.")
    w = f["swap"]
    if w.get("won") is not None:
        say.append(f"In {w['won']} of {w['n']} months what was bought went on to beat what was sold.")
    R_ = sorted((x for x in s["funds"] if x["all"].get("right") is not None), key=lambda x: -(x["all"]["right"] - x["all"]["luck"][1]))
    if len(R_) > 2:
        n = [x["key"] for x in R_].index(f["key"]) + 1
        say.append(f"Measured against its own luck, that is number {n} of the {len(R_)} funds here.")
    return say


def _selftest(con=None):
    v = {"start": "2025-12", "months": ["2026-01", "2026-02", "2026-03", "2026-04"], "b": {"2026-01": {0: 50, 1: 50}}, "bench": {"month": {m: 0 for m in ("2026-01", "2026-02", "2026-03", "2026-04")}}, "funds": [], "r": {m: {0: 10, 1: -10} for m in ("2026-01", "2026-02", "2026-03", "2026-04")}}
    ran, could = board(v)
    assert round(ran(0, "2026-01", 3), 1) == 33.1 and ran(0, "2026-02", 3) is None and len(could("2026-01", 3)) == 2
    L = [{"p": "2026-01", "i": 0, "buy": True, "bp": 100, "cr": 5}, {"p": "2026-01", "i": 1, "buy": False, "bp": -100, "cr": -5}]
    assert luck(L, could, 3)[1] == 50 and swaps(L, ran, 3)[0][3] > 50
    m = mark(L * 6, ran, could, 3)
    assert m["right"] == 100 and m["worth"] > 0 and verdict(m) == 1                  # a right sale counts in the seller's favour: minus times minus
    if con is None:
        return
    d = page(con, "s-uti-utitransportationandlogistics")
    assert len(d["rows"]) > 100 and len(d["funds"]) >= 5
    for s in d["say"].values():
        for x in s:
            T.assert_plain(x)


if __name__ == "__main__":
    _selftest(sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True))
    print("ok")
