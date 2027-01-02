"""Insurers' old monthly factsheets (PDF) -> data/<house>/ratings_history.pq. Run:  py scripts/old_insurers.py [house ...] [--try N] [--build]

inbox/_pdf/<house>/YYYY-MM.pdf holds the files as the insurer publishes them, with links.json saying where each came from. Every file is read by
providers/insurer_pdf.py, so a fund counts only when its named shares and 'Others' add up to the equity it prints. What each file gave is kept beside it
(.json), so a later run reads only new files. The month is the one printed inside; a file dated more than a month away from its name is left out.

Insurers print their largest shares only. A share missing from a month may still be held, and the History tab says so.
"""
import argparse
import glob
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE]
import past  # noqa: E402

BOX = os.path.join(HERE, "inbox", "_pdf")
no = lambda m: int(m[:4]) * 12 + int(m[5:7])


def one(a):
    house, p = a
    from providers import insurer_pdf as P
    with open(p, "rb") as f:
        data = f.read()
    try:
        funds, left = P.read(house, data)
    except Exception as e:
        funds, left = [], [f"{type(e).__name__}: {e}"[:200]]
    got = [dict(fund=f["fund"], sfin=f["sfin"], month=f"{f['as_of']:%Y-%m}", total=f["total"], rows=f["rows"]) for f in funds if f["as_of"] is not None and pd.notna(f["as_of"])]
    with open(p[:-4] + ".json", "w", encoding="utf-8") as f:
        json.dump({"funds": got, "left": left}, f, ensure_ascii=False)
    return house, os.path.basename(p), len(got), sum("no ISIN" not in x for x in left), sorted({g["month"] for g in got}), [x for x in left if "no ISIN" not in x][:3]


def frame(house):
    """Every month read, one file a month (the one with most funds), a fund under its newest name: the SFIN never changes, the name does."""
    best, log = {}, []
    for p in sorted(glob.glob(os.path.join(BOX, house, "*.json"))):
        g = re.match(r"(\d{4}-\d\d)", os.path.basename(p))
        if not g:
            continue
        with open(p, encoding="utf-8") as f:
            funds = json.load(f)["funds"]
        by = {}
        for f in funds:
            by.setdefault(f["month"], []).append(f)
        for m, fs in by.items():
            if abs(no(m) - no(g[1])) > 1:
                log.append(f"{os.path.basename(p)}: {len(fs)} funds are dated {m}, left out")
            elif len(fs) > len(best.get(m, [])):
                best[m] = fs
    last = {f["sfin"]: f["fund"] for m in sorted(best) for f in best[m]}
    rows = [(m, last[f["sfin"]], n, i, None, w, None, None) for m, fs in best.items() for f in fs for n, i, w in f["rows"]]
    return pd.DataFrame(rows, columns=past.COLS), log


def build(house):
    import history as HI
    d, log = frame(house)
    if d.empty:
        print(house, "nothing read")
        return
    name = HI.names()
    d["Company"] = [name.get(i[:9], n) for i, n in zip(d["ISIN"], d["Company"])]
    have = {f.lower(): f for f in past.current(house)["Fund"].unique()}            # the same fund, in capitals one month and not the next
    d["Fund"] = [have.get(f.lower(), f) for f in d["Fund"]]
    out = past.write(house, d)
    print(house, out["Month"].min(), "to", out["Month"].max(), out["Month"].nunique(), "months,", out["Fund"].nunique(), "funds,", len(out), "rows |", *log[:5])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("houses", nargs="*")
    ap.add_argument("--try", type=int, default=0, dest="few", help="read this many files of each house, spread over its years, and build nothing")
    ap.add_argument("--build", action="store_true")
    a = ap.parse_args()
    jobs = []
    for h in a.houses or sorted(os.listdir(BOX)):
        ps = sorted(glob.glob(os.path.join(BOX, h, "*.pdf")))
        ps = [p for p in (ps[::max(1, len(ps) // a.few)] if a.few else ps) if a.few or not os.path.exists(p[:-4] + ".json")]
        jobs += [(h, p) for p in ps]
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(one, jobs):
            print(*r, flush=True)
    for h in (a.houses or sorted(os.listdir(BOX))) if a.build else []:
        build(h)
