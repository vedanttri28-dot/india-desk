"""What the brokers say of each share, read once a day from Yahoo Finance: average, highest and lowest target, how many brokers, and what they expect the company to earn.

  broker_day.json.gz                          the newest reading, made by refresh.yml; the readings before it stay in the repository's history
  equities/data/raw/estimates/<day>/          the same, one file a share, laid beside the older readings, which stay as they are. Both halves of the app read these folders

A share Yahoo does not answer for keeps its older reading, with that reading's own day.
Usage: python brokerday.py [how many shares]      all of them when no number is given; with a number it only tries, and writes nothing"""
import gzip
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILE, BOX = HERE / "broker_day.json.gz", HERE / "equities/data/raw/estimates"
IST = timezone(timedelta(hours=5, minutes=30))
FIELDS = ("analyst_price_targets", "earnings_estimate", "revenue_estimate", "eps_trend", "eps_revisions", "recommendations_summary")      # as in the older readings
_next, _lock = {"at": 0.0}, threading.Lock()


def days():
    return sorted(p for p in BOX.glob("20??-??-??") if p.is_dir())


def one(sym, day):
    """One share, in the shape of the older readings; None when Yahoo knows nothing of it or does not answer."""
    import yfinance as yf
    t, out = yf.Ticker(f"{sym}.NS"), {"symbol": sym, "ticker": f"{sym}.NS", "snapshot_date": day, "source": "yahoo via yfinance " + yf.__version__, "verification": "unverified"}
    for k in FIELDS:
        try:
            v = getattr(t, k)
            out[k] = v if v is None or isinstance(v, dict) else json.loads(v.to_json(orient="index", date_format="iso"))
        except Exception as e:                                                   # one field that fails must not cost the others theirs
            out[k] = {"error": type(e).__name__}
    votes = [x for x in (out["recommendations_summary"] or {}).values() if isinstance(x, dict)]
    return out if (out["analyst_price_targets"] or {}).get("mean") or votes else None


def read(n=None):
    """{"on": today, "rows": {symbol: reading}}. The shares are those of every older reading."""
    day, L = datetime.now(IST).date().isoformat(), sorted({p.stem for d in days() for p in d.glob("*.json")})[:n]
    with ThreadPoolExecutor(4) as p:
        rows = {s: x for s, x in zip(L, p.map(lambda s: one(s, day), L)) if x}
    return {"on": day, "asked": len(L), "rows": rows}


def whole(got):
    """Good enough to stand as the day's reading? Yahoo knows nothing of some small shares; when it answers for fewer than two in three, it was refusing."""
    return len(got["rows"]) > got["asked"] * .6


def keep(got):
    """Lay one day's reading beside the older ones. The folder appears only when it is complete."""
    dst = BOX / got["on"]
    if dst.exists() or not got["rows"]:
        return False
    tmp = BOX / (got["on"] + ".part")
    tmp.mkdir(parents=True, exist_ok=True)
    for s, x in got["rows"].items():
        (tmp / f"{s}.json").write_text(json.dumps(x), encoding="utf-8")
    tmp.replace(dst)
    return True


def lay():
    """Unpack the reading that came with the app, if it is not there yet."""
    try:
        with _lock:
            return keep(json.loads(gzip.decompress(FILE.read_bytes()))) if FILE.exists() else False
    except (OSError, ValueError) as e:
        print("broker views:", type(e).__name__, str(e)[:120], flush=True)
        return False


def daily():
    """In the running app: when the reading that came with it is not today's, take today's. Two minutes, behind everybody's back; tried again after six hours."""
    lay()
    have = days()
    if have and have[-1].name >= datetime.now(IST).date().isoformat() or time.time() < _next["at"]:
        return False
    _next["at"] = time.time() + 6 * 3600
    got = read()
    return whole(got) and keep(got)


def stamp():
    """Changes when a newer reading comes in."""
    d = days()
    return d[-1].name if d else ""


def consensus():
    """{ISIN: votes, targets and expected profit a share}, each from that share's newest reading, with its day."""
    import csv
    with open(HERE / "sales/assets/universe.csv", encoding="utf-8") as f:
        isin = {r["symbol"]: r["isin"] for r in csv.DictReader(f)}
    new = {}
    for d in days():
        for p in d.glob("*.json"):
            new[p.stem] = p
    out = {}
    for s, p in sorted(new.items()):
        j = json.loads(p.read_text(encoding="utf-8"))
        t, r = j.get("analyst_price_targets") or {}, j.get("recommendations_summary") or {}
        v = next((x for x in (r.values() if isinstance(r, dict) else r) if isinstance(x, dict) and x.get("period") == "0m"), {})
        buy, hold, sell = (sum(int(v.get(k) or 0) for k in ks) for ks in (("strongBuy", "buy"), ("hold",), ("sell", "strongSell")))
        if isin.get(s) and (t.get("mean") or buy + hold + sell):
            e = j.get("earnings_estimate") or {}
            now, nxt = e.get("0y") or {}, e.get("+1y") or {}
            eps = [now.get("yearAgoEps"), now.get("avg"), nxt.get("avg")] if now.get("currency") == "INR" else [None] * 3          # last year's actual, this year's and next year's average estimate
            out[isin[s]] = {"eps": [None if x is None else round(x, 2) for x in eps], "n": buy + hold + sell, "buy": buy, "hold": hold, "sell": sell, "on": p.parent.name, **{k: round(t[k], 2) if t.get(k) else None for k in ("mean", "median", "high", "low")}}
    return out


if __name__ == "__main__":
    t, n = time.time(), int(sys.argv[1]) if len(sys.argv) > 1 else None
    if not n and FILE.exists() and json.loads(gzip.decompress(FILE.read_bytes()))["on"] == datetime.now(IST).date().isoformat():
        sys.exit("today's broker views are already here")
    got = read(n)
    print(got["on"], len(got["rows"]), "of", got["asked"], "shares answered,", round(time.time() - t), "s")
    if not whole(got):
        sys.exit("too few answers: the older reading stays")
    if not n:
        FILE.write_bytes(gzip.compress(json.dumps(got, separators=(",", ":"), sort_keys=True).encode(), 9, mtime=0))
