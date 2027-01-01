"""The daily closes the research side uses, for the rated stocks: market.json beside this folder (made by make_market.py). Upside is always the target against that close,
never against the price typed beside a rating."""
import json
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(os.path.dirname(HERE), "market.json")
STALE = "Rating may be stale"
_kept = {}


def stamp():
    return os.path.getmtime(PATH) if os.path.exists(PATH) else 0


def read():
    s = stamp()
    if _kept.get("s") != s:
        got = {"close": {}, "views": {}, "consensus": {}, "day": None}
        if s:
            with open(PATH, encoding="utf-8") as f:
                got = json.load(f)
        _kept.update(s=s, got=got)
    return _kept["got"]


def codes():
    """{BB code: ISIN}"""
    if "codes" not in _kept:
        a = lambda f: os.path.join(HERE, "assets", f)
        n = pd.read_csv(a("nse_symbols.csv"), usecols=["BB code", "symbol"]).dropna().drop_duplicates("BB code")
        u = pd.read_csv(a("universe.csv"), usecols=["symbol", "isin"]).drop_duplicates("symbol").set_index("symbol")["isin"]
        i = n["symbol"].str.removesuffix(".NS").map(u)
        _kept["codes"] = dict(zip(n["BB code"][i.notna()], i.dropna()))
    return _kept["codes"]


def price(cov):
    """cov with cmp, cmp_date and upside from the last close. The sheet's price stays as cmp_sheet. A stock without a close keeps the sheet's price, says so, and gets no upside."""
    close = read()["close"]
    if not close or cov.empty:
        return cov.assign(cmp_sheet=cov["cmp"], cmp_date="from the sheet", upside=float("nan"))
    got = [close.get(codes().get(t)) for t in cov["ticker"]]
    now = pd.Series([g[0] if g else float("nan") for g in got], index=cov.index)
    tp = pd.to_numeric(cov["tp"], errors="coerce")
    return cov.assign(cmp_sheet=cov["cmp"], cmp=now.fillna(pd.to_numeric(cov["cmp"], errors="coerce")), upside=(tp / now - 1) * 100,
                      cmp_date=[f"{pd.Timestamp(g[1]):%d %b %Y}" if g else "from the sheet" for g in got])


def odd(rating, upside):
    """The rating and the upside point opposite ways. A Hold does when its target is more than a tenth below the price."""
    r = str(rating).upper().strip()
    return bool(upside == upside and (r in ("BUY", "ACCUMULATE") and upside <= 0 or r in ("REDUCE", "SELL") and upside >= 0 or r == "HOLD" and upside < -10))


def notes(d):
    return [STALE if odd(r, u) else "" for r, u in zip(d["rating"], d["upside"])]


def asof():
    """For the top of a page: which day's prices it uses."""
    d = read()["day"]
    return f" · prices as of {pd.Timestamp(d).day} {pd.Timestamp(d):%b %Y}" if d else ""


def said():
    """The line under a table with an upside."""
    d = read()["day"]
    return f"Upside is the target against the close of {pd.Timestamp(d).day} {pd.Timestamp(d):%b %Y}, not the live price. " if d else "No closing prices are on file, so no upside is shown. "
