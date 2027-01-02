"""The latest close of every rated stock (closes.py, shared with Equities), and what came with the app in market.json (made by make_market.py): the saved closes it falls back to,
the brokers' views and the consensus. Upside is always the target against the close, never against the price typed beside a rating."""
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.dirname(HERE))
import brokerday  # noqa: E402
import closes  # noqa: E402
import untested  # noqa: E402
PATH = os.path.join(os.path.dirname(HERE), "market.json")
STALE = "Rating may be stale"
_kept = {}


def stamp():
    """Changes with the saved file and with every new reading of the closes."""
    return f"{os.path.getmtime(PATH) if os.path.exists(PATH) else 0}-{(closes.latest() or {}).get('read', '')}-{brokerday.stamp()}"


def read():
    """market.json with the latest closes in it. late: {ISIN: what to say} where only an older close is known. cut: what a split or bonus since the saved close did to the share."""
    brokerday.lay()
    s = stamp()
    if _kept.get("s") != s:
        got = {"close": {}, "views": {}, "consensus": {}, "day": None}
        if os.path.exists(PATH):
            with open(PATH, encoding="utf-8") as f:
                got = json.load(f)
        P = closes.prices()
        got = {**got, "consensus": {**got.get("consensus", {}), **brokerday.consensus()}, "close": {i: [c, d] for i, (c, d, _, _) in P.items()}, "day": closes.day() or got["day"],
               "late": {i: closes.note(d) for i, (_, d, new, _) in P.items() if not new}, "cut": {i: k for i, (*_, k) in P.items() if k != 1}}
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
    m = read()
    close, late, cut = m["close"], m.get("late", {}), m.get("cut", {})
    if not close or cov.empty:
        return cov.assign(cmp_sheet=cov["cmp"], cmp_date="from the sheet", price_note="", upside=float("nan"))
    ids = [codes().get(t) for t in cov["ticker"]]
    got = [close.get(i) for i in ids]
    now = pd.Series([g[0] if g else float("nan") for g in got], index=cov.index)
    tp = pd.to_numeric(cov["tp"], errors="coerce") * pd.Series([cut.get(i, 1.0) for i in ids], index=cov.index)          # a target set before a split is on the old share count
    return cov.assign(cmp_sheet=cov["cmp"], cmp=now.fillna(pd.to_numeric(cov["cmp"], errors="coerce")), upside=(tp / now - 1) * 100, price_note=[late.get(i, "") if g else "" for i, g in zip(ids, got)],
                      cmp_date=[f"{pd.Timestamp(g[1]):%d %b %Y}" if g else "from the sheet" for g in got])


def odd(rating, upside):
    """The rating and the upside point opposite ways. A Hold does when its target is more than a tenth below the price."""
    r = str(rating).upper().strip()
    return bool(upside == upside and (r in ("BUY", "ACCUMULATE") and upside <= 0 or r in ("REDUCE", "SELL") and upside >= 0 or r == "HOLD" and upside < -10))


def notes(d):
    """What a reader must know beside each rating: it may be stale, or its price is not the newest."""
    late = d["price_note"].fillna("") if "price_note" in d else [""] * len(d)
    return [". ".join(x for x in (STALE if odd(r, u) else "", n) if x) for r, u, n in zip(d["rating"], d["upside"], late)]


def asof():
    """For the top of a page: which day's prices it uses."""
    d = read()["day"]
    return f" · Prices as of {pd.Timestamp(d).day} {pd.Timestamp(d):%b %Y}" if d else ""


def said():
    """The line under a table with an upside."""
    d = read()["day"]
    return f"Upside is the target against the close of {pd.Timestamp(d).day} {pd.Timestamp(d):%b %Y}, not a price during the day. " if d else "No closing prices are on file, so no upside is shown. "
