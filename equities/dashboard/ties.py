"""Where private companies meet listed ones, as each prospectus states it.

  data(con)        every tie on file: a listed company that owned the newcomer, and the listed companies the newcomer names as its rivals
  page(con, U)     both lists for the New listings page; U is the category's universe, for what the reader holds
  of(con, isin)    the ties of one listed company, for its How it connects page

The owners stand on the cover as promoters, or in the table of holders who sell. The rivals stand under "Basis for Offer Price". Both are read by scripts/ipo_rivals.py.
A rival named there is the newcomer's own choice, often of companies it would like to be priced like, so it is a place to look and not a finding.
"""
import json
import re
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import boat as B
import ipo as I
import notes as N
import today as T

ROOT = Path(__file__).resolve().parents[1]
FILE, OWN = ROOT / "data/processed/ipo_rivals.json", N.mark(Path(__file__))
WAS = {("INE1TAE01010", "2025-10"): "INE155A01022"}                              # before its split the seller named Tata Motors was the company now called Tata Motors Passenger Vehicles
then = lambda i, on: next((new for (old, until), new in WAS.items() if i == old and on < until), i)
key = lambda s: re.sub(r"\b(ltd|limited|the)\b|[^a-z0-9]", "", s.lower())


def data(con):
    def build():
        if not FILE.exists():
            return {"own": [], "rival": [], "made": None}
        R, raw = json.loads(FILE.read_text(encoding="utf8")), json.loads(I.DEEP.read_text(encoding="utf8"))["issues"]
        F, cap = B.facts(con), dict(con.execute("SELECT isin, mcap_cr FROM valuation_snapshot"))
        by, go = {key(f["name"]): i for i, f in F.items()}, {z["deep"]["id"]: z["id"] for z in I.book()["live"] if z["deep"]}
        own, rival = [], []
        for u, d in I.book()["deep"].items():
            x, r = raw[u], R["issues"].get(u, {})
            base = {"id": go.get(d["id"], d["id"]), "name": d["name"], "on": d["on"], "total": d["total"], "fresh": d["fresh"]}
            sold = defaultdict(lambda: [0, None, 0])
            for n, _, cr, cost, shares in x.get("sellers") or []:
                i = by.get(key(n))
                if i and i != d["isin"]:
                    z = sold[then(i, d["on"])]
                    z[0], z[1], z[2] = z[0] + cr, cost, z[2] + (shares or 0)
            for i in dict.fromkeys([*(then(i, d["on"]) for i, _ in r.get("own") or []), *sold]):
                if i not in F or i == d["isin"]:
                    continue
                cr, cost, n = sold.get(i, (0, None, 0))
                sure = i in sold or not d["sale"] or (x.get("shown") or 0) >= .97     # "sold nothing" needs a cover without a sale by holders, or a whole table without its name
                each = cr * 1e7 / n if n else None
                own.append({**base, "isin": i, "who": F[i]["name"], "control": i in [then(a, d["on"]) for a, _ in r.get("own") or []] or any(k == "promoter" and by.get(key(a)) == i for a, k, *_ in x.get("sellers") or []),
                            "sold": round(cr, 1) if sure else None, "times": round(each / cost, 1) if each and cost and cost >= .01 else None, "part": round(100 * cr / cap[i], 1) if cr and cap.get(i) else None})
            L = [i for i, _ in r.get("rivals") or [] if i in F and i != d["isin"]]
            if L:
                rival.append({**base, "page": r.get("page"), "pdf": d["pdf"], "rivals": [[i, F[i]["name"]] for i in L]})
        new = lambda L: sorted(L, key=lambda z: z["on"], reverse=True)
        return {"own": new(own), "rival": new(rival), "made": T.day(R["made"])}
    return B.mem(("ties", OWN, I.stamp(), N.mark(FILE) if FILE.exists() else 0, date.today().isoformat()), build)


def page(con, U):
    d, since = data(con), (date.today() - timedelta(days=366)).isoformat()
    w = lambda i: round(U[i][3], 2) if i in U else 0
    face = {}
    for z in d["rival"]:
        for i, n in z["rivals"] if z["on"] >= since else []:
            face.setdefault(i, {"isin": i, "name": n, "w": w(i), "b": round(U[i][2], 2) if i in U else 0, "new": []})["new"].append({k: z[k] for k in ("id", "name", "on", "total", "fresh")})
    R = [{**f, "n": len(f["new"]), "fresh": round(sum(z["fresh"] for z in f["new"]))} for f in face.values()]
    return {"own": [{**z, "w": w(z["isin"])} for z in d["own"]], "face": sorted(R, key=lambda f: (-f["n"], -f["fresh"])), "made": d["made"]}


def of(con, i):
    d = data(con)
    return {"own": [z for z in d["own"] if z["isin"] == i], "rival": [{k: z[k] for k in ("id", "name", "on", "total", "fresh", "pdf", "page")} for z in d["rival"] if any(a == i for a, _ in z["rivals"])]}


def _selftest(con):
    assert then("INE1TAE01010", "2023-12-13") == "INE155A01022" and then("INE1TAE01010", "2026-01-01") == "INE1TAE01010"
    d = data(con)
    assert len(d["own"]) >= 15 and len(d["rival"]) >= 100
    for z in d["own"]:
        assert z["isin"] and (z["sold"] or 0) <= z["total"] + 1 and (z["part"] or 0) < 60, z
    for z in d["rival"]:
        assert len({a for a, _ in z["rivals"]}) == len(z["rivals"]), z
    assert [z["sold"] for z in d["own"] if z["name"].startswith("Inox Green")] == [None]             # it did sell, but the table of sellers could not be read
    assert any(z["name"].startswith("Mahanadi") for z in of(con, "INE522F01014")["own"])           # Coal India sold part of it in November 2026
    print("ties selftest ok: owners", len(d["own"]), "offers that name a rival on the desk", len(d["rival"]))
