"""Writes market.json, what Sales takes from the research side: the last close of every stock and what each brokerage last said about it (from public headlines, unverified).
The research files are 1.3 GB and Sales never opens them; this is the small part a broker needs. Run by refresh.yml: python make_market.py [folder with the research files]"""
import bisect
import importlib.util
import json
import pickle
import sqlite3
import statistics
import sys
import tempfile
import threading
from datetime import datetime, timedelta
from pathlib import Path

import brokerday

HERE = Path(__file__).resolve().parent
OUT, YEAR = HERE / "market.json", 370                              # an older rating no longer counts, as on the research side
SESSIONS = 63                                                      # three months of trading
NEED = ["data/ohlc.db", "data/research.db", "data/cache/boat.pkl"]


def download(box):
    """The two files from the release the research site itself uses, or None when market.json already has them."""
    spec = importlib.util.spec_from_file_location("research_app", HERE / "equities/streamlit_app.py")
    sys.path.append(str(HERE / "equities"))
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    app.HERE = Path(box)
    new = app.newest(json.loads((HERE / "equities/db/manifest.json").read_text(encoding="utf-8")))
    if not new or OUT.exists() and json.loads(OUT.read_text(encoding="utf-8"))["built"] == new["built"]:
        return None
    app.fetch({"lock": threading.Lock(), "done": 0}, new, NEED)
    return Path(box) / "next/data", new["built"]


def sectors():
    """The sector of each stock by its BB code, as the fund houses' own holdings file it (the ratings carry none)."""
    import csv
    import gzip
    out = {}
    for p in sorted((HERE / "sales/data").glob("*/ratings_book.csv.gz")):
        with gzip.open(p, "rt", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["BB"] and r["Sector"]:
                    out.setdefault(r["BB"], r["Sector"])
    return out


def says(data):
    """{ISIN: [case, answers for, answers against, its line]}: what Equities' six questions say of each company, so Sales can set it beside a call. Empty when the stored pages are not there."""
    p = data / "cache/boat.pkl"
    if not p.exists():
        return {}
    kept = pickle.loads(p.read_bytes())[1]                           # our own file, its check sum already compared
    d = next((v for k, v in kept.items() if isinstance(k, tuple) and k[0] == "readings"), {})
    return {i: [r["case"], r["yes"], r["no"], r["line"]] for i, r in d.items()}


def record(r):
    """{broker: {rating: [calls, how many beat the Nifty 500 over the next three months, the middle gap in points]}} and "all": what came of every rating old enough to judge.
    A rating repeated by the same broker counts once. Prices carry splits, bonuses and dividends."""
    ix = dict(r.execute("SELECT date, close FROM price_daily WHERE entity = 'NIFTY500' AND close > 0"))
    days, px, was, got = sorted(ix), {}, {}, {}
    for i, b, rating, on in r.execute("SELECT isin, broker, rating, substr(published_at, 1, 10) FROM broker_view WHERE rating IS NOT NULL ORDER BY published_at"):
        if was.get((i, b)) == rating:
            continue
        was[i, b] = rating
        if i not in px:
            px[i] = r.execute("SELECT date, max(adj_close) FROM price_daily WHERE entity = ? AND adj_close > 0 GROUP BY date ORDER BY date", (i,)).fetchall()
        k, m = bisect.bisect_right(px[i], (on, 9e99)), bisect.bisect_right(days, on)                 # bought at the next close, so nobody is given a price from before the news
        if k + SESSIONS >= len(px[i]) or m + SESSIONS >= len(days):
            continue
        gap = 100 * (px[i][k + SESSIONS][1] / px[i][k][1] - ix[days[m + SESSIONS]] / ix[days[m]])
        for who in (b, "all"):
            got.setdefault(who, {}).setdefault(rating, []).append(gap)
    return {b: {k: [len(v), sum(x > 0 for x in v), round(statistics.median(v), 1)] for k, v in d.items()} for b, d in got.items()}


def make(data, built):
    o, r = (sqlite3.connect(f"file:{(data / f).as_posix()}?mode=ro", uri=True) for f in ("ohlc.db", "research.db"))
    day = o.execute("SELECT max(date) FROM ohlc").fetchone()[0]
    close = {i: [round(c, 2), d] for i, d, c in o.execute("SELECT isin, max(date), c FROM ohlc WHERE date > ? AND c > 0 GROUP BY isin", ((datetime.fromisoformat(day) - timedelta(days=10)).strftime("%Y-%m-%d"),))}
    views, since = {}, (datetime.fromisoformat(day) - timedelta(days=YEAR)).strftime("%Y-%m-%d")
    for i, b, rating, target, url, at in r.execute("SELECT isin, broker, rating, target, url, published_at FROM broker_view WHERE published_at > ? AND (rating IS NOT NULL OR target IS NOT NULL) ORDER BY published_at DESC", (since,)):
        v = views.setdefault(i, {}).setdefault(b, {"rating": None, "target": None, "on": at[:10], "url": url})
        if v["rating"] is None and rating:
            v["rating"], v["rating_on"] = rating, at[:10]
        if v["target"] is None and target:
            v["target"], v["target_on"] = target, at[:10]
    told = [list(x) for x in r.execute("SELECT isin, broker, substr(published_at, 1, 10), rating, action, target, headline, publisher, url FROM broker_view WHERE published_at > ? ORDER BY published_at DESC", ((datetime.fromisoformat(day) - timedelta(days=2 * YEAR)).strftime("%Y-%m-%d"),))]
    rec = record(r)
    o.close(), r.close()
    return {"built": built, "day": day, "close": close, "views": views, "told": told, "record": rec, "consensus": brokerday.consensus(), "sectors": sectors(), "says": says(data)}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as box:
        got = (Path(sys.argv[1]), json.loads((HERE / "equities/db/manifest.json").read_text(encoding="utf-8"))["built"]) if len(sys.argv) > 1 else download(box)
        if got:
            m = make(*got)
            assert len(m["close"]) > 800 and len(m["views"]) > 80, "too little read: the old file stays"
            OUT.write_text(json.dumps(m, separators=(",", ":")), encoding="utf-8")
            print(m["day"], len(m["says"]), "Equities readings", len(m["close"]), "closes", len(m["views"]), "stocks with broker views")
        else:
            m = json.loads(OUT.read_text(encoding="utf-8"))
            c, s = brokerday.consensus(), sectors()
            if c and (c, s) != (m.get("consensus"), m.get("sectors")):
                OUT.write_text(json.dumps({**m, "consensus": c, "sectors": s}, separators=(",", ":")), encoding="utf-8")
                print("newer consensus or sectors,", len(c), "stocks")
            else:
                print("nothing newer")
