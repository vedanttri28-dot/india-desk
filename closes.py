"""The latest close of every stock, for both halves of the app: one reading of Yahoo Finance, kept a few hours, so Sales and Equities always show the same day.

The closes saved with the app (market.json, equities/data) are never changed. They are what a stock falls back to when Yahoo does not answer for it, and its page says so."""
import csv
import json
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
IST = timezone(timedelta(hours=5, minutes=30))
HOURS, AGAIN = 3, 600                                  # hours a good reading is kept; seconds before a failed one is tried again
INDEX = {"NIFTY50": "^NSEI", "NIFTY500": "^CRSLDX", "SENSEX": "^BSESN", "INDIAVIX": "^INDIAVIX"}
SPLIT = .2                                             # Yahoo restates old closes after a split or bonus: a saved close this far from Yahoo's for the same day is on the old share count
URL = "https://query1.finance.yahoo.com/v7/finance/spark?"


def saved():
    """The closes that came with the app: {"close": {ISIN: [close, day]}, "day": ...}"""
    try:
        return json.loads((HERE / "market.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"close": {}, "day": None}


def tickers():
    """{ISIN, or the name of an index: Yahoo's name for it}"""
    with open(HERE / "sales/assets/universe.csv", encoding="utf-8", newline="") as f:
        sym = {r["isin"]: r["symbol"] + ".NS" for r in csv.DictReader(f)}
    return {**{i: sym[i] for i in saved()["close"] if i in sym}, **INDEX}


def span(now=None):
    """How far back to ask, so that no session between the saved closes and today is missing: the track record is scored day by day."""
    d = saved().get("day")
    old = ((now or datetime.now(IST)).date() - datetime.fromisoformat(d).date()).days if d else 0
    return next((r for n, r in ((25, "1mo"), (80, "3mo"), (170, "6mo"), (350, "1y")) if old <= n), "2y")


def ask(names):
    """Yahoo's answer for up to twenty names."""
    q = urllib.parse.urlencode({"symbols": ",".join(names), "range": span(), "interval": "1d"})
    with urllib.request.urlopen(urllib.request.Request(URL + q, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as r:
        return json.load(r)["spark"]["result"] or []


def finished(day, now):
    """Is that day's close final? Yahoo's last figure of a session is, half an hour after the bell."""
    return day < now.date().isoformat() or (now.hour, now.minute) >= (16, 0)


def rows(x, now):
    """[[day, close], ...] of one answer, finished sessions only, oldest first."""
    r = x["response"][0]
    at = lambda t: datetime.fromtimestamp(t, IST).date().isoformat()
    got = {at(t): c for t, c in zip(r.get("timestamp") or [], (r["indicators"]["quote"] or [{}])[0].get("close") or []) if c}
    m = r.get("meta") or {}
    if m.get("regularMarketPrice") and m.get("regularMarketTime"):                 # the newest session's bar stays empty for some hours; its price is here
        got[at(m["regularMarketTime"])] = m["regularMarketPrice"]
    return [[d, round(float(c), 4)] for d, c in sorted(got.items()) if c > 0 and finished(d, now)]


def read(now=None):
    """{"rows": {ISIN: [[day, close], ...]}, "day": the newest session, "missing": how many did not answer}. Raises when Yahoo gives nothing at all."""
    now, T = now or datetime.now(IST), tickers()
    back = {t: i for i, t in T.items()}

    def part(names):
        for wait in (0, 1, 3):
            time.sleep(wait)
            try:
                return ask(names)
            except Exception as e:
                said = e
        print("closes: no answer for", len(names), "stocks:", type(said).__name__, flush=True)
        return []
    L = list(back)
    out = {}
    with ThreadPoolExecutor(6) as p:
        for got in p.map(part, [L[k:k + 20] for k in range(0, len(L), 20)]):
            for x in got:
                try:
                    r = rows(x, now)
                except (KeyError, IndexError, TypeError):
                    continue
                if r and x["symbol"] in back:
                    out[back[x["symbol"]]] = r
    if len(out) < len(T) / 10:
        raise RuntimeError("Yahoo gave no closes")
    days = [r[-1][0] for i, r in out.items() if i not in INDEX]
    return {"rows": out, "day": max(set(days), key=days.count), "missing": len(T) - len(out), "read": now.isoformat(timespec="minutes")}


_state, _lock = {"got": None, "next": 0.0, "ask": None, "failed": False}, threading.Lock()


def latest():
    """The newest reading. None when there has never been one: the saved closes then stand, each with its own day."""
    if time.time() < _state["next"]:
        return _state["got"]
    with _lock:
        if time.time() < _state["next"]:
            return _state["got"]
        try:
            if not _state["ask"]:
                import streamlit as st
                _state["ask"] = st.cache_data(ttl=HOURS * 3600, show_spinner=False)(read)
            _state.update(got=_state["ask"](), next=time.time() + 60, failed=False)                # the cache hands out a fresh copy each time, which is slow: once a minute is enough
        except Exception as e:                                                       # an older reading is better than none
            print("closes:", type(e).__name__, str(e)[:120], flush=True)
            _state.update(next=time.time() + AGAIN, failed=True)
    return _state["got"]


def known():
    """(the newest session read so far, did the last attempt fail), at once: nobody waits for Yahoo here."""
    return _state["got"] and _state["got"]["day"], _state["failed"]


def prices(got=None):
    """{ISIN: (close, day, is it the newest session, what the share count changed by since the saved close)} for every stock with any close."""
    got, old = got or latest(), saved()["close"]
    out = {i: (c, d, False, 1.0) for i, (c, d) in old.items()}
    for i, r in (got or {"rows": {}})["rows"].items():
        if i in INDEX or i in old and r[-1][0] < old[i][1]:
            continue
        same = dict(r).get(old[i][1]) if i in old else None
        cut = same / old[i][0] if same and abs(same / old[i][0] - 1) > SPLIT else 1.0
        out[i] = (r[-1][1], r[-1][0], r[-1][0] >= got["day"], cut)
    return out


def day():
    """The day both halves put beside "Prices as of"."""
    got = latest()
    return got["day"] if got else saved()["day"]


def said(d):
    return f"{int(d[8:])} {datetime.fromisoformat(d):%b %Y}"


def note(d):
    return f"Price from {said(d)}, live fetch failed"


if __name__ == "__main__":
    t = time.time()
    g = read()
    print(g["day"], len(g["rows"]), "read,", g["missing"], "missing", f"{time.time() - t:.1f} s", g["rows"].get("INE066P01011", [])[-2:])
    _state.update(got=g, next=time.time() + 60)
    P = prices()
    print("not the newest day:", [(i, p[1]) for i, p in P.items() if not p[2]][:30], "| share count changed:", [(i, round(p[3], 3)) for i, p in P.items() if p[3] != 1])
