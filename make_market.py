"""Writes market.json, what Sales takes from the research side: the last close of every stock and what each brokerage last said about it (from public headlines, unverified).
The research files are 1.3 GB and Sales never opens them; this is the small part a broker needs. Run by refresh.yml: python make_market.py [folder with the research files]"""
import importlib.util
import json
import sqlite3
import sys
import tempfile
import threading
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT, YEAR = HERE / "market.json", 370                              # an older rating no longer counts, as on the research side
NEED = ["data/ohlc.db", "data/research.db"]


def download(box):
    """The two files from the release the research site itself uses, or None when market.json already has them."""
    spec = importlib.util.spec_from_file_location("research_app", HERE / "equities/streamlit_app.py")
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    app.HERE = Path(box)
    new = app.newest(json.loads((HERE / "equities/db/manifest.json").read_text(encoding="utf-8")))
    if not new or OUT.exists() and json.loads(OUT.read_text(encoding="utf-8"))["built"] == new["built"]:
        return None
    app.fetch({"lock": threading.Lock(), "done": 0}, new, NEED)
    return Path(box) / "next/data", new["built"]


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
    o.close(), r.close()
    return {"built": built, "day": day, "close": close, "views": views}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as box:
        got = (Path(sys.argv[1]), json.loads((HERE / "equities/db/manifest.json").read_text(encoding="utf-8"))["built"]) if len(sys.argv) > 1 else download(box)
        if got:
            m = make(*got)
            assert len(m["close"]) > 800 and len(m["views"]) > 80, "too little read: the old file stays"
            OUT.write_text(json.dumps(m, separators=(",", ":")), encoding="utf-8")
            print(m["day"], len(m["close"]), "closes", len(m["views"]), "stocks with broker views")
        else:
            print("nothing newer")
