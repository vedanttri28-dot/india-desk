"""Puts the newest closes (closes.py, shared with Sales) under every page of this half without changing a saved file.

Each connection sees price_daily, ohlc and valuation_snapshot as the saved table plus the sessions after it. The sessions live in a small file of their own; the saved closes stay as they are."""
import gzip
import json
import sqlite3
import sys
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
import brokerday                                                                 # noqa: E402
import closes                                                                    # noqa: E402
import newer                                                                     # noqa: E402

BOX = HERE / "data/cache"
FROM = HERE / "data/research.db"
DAY = "closes_day.json.gz"                                                        # the last complete reading: one in the repository (refresh.yml), one this machine made itself
_at, _lock = {"day": None, "file": None, "more": None, "turn": 0}, threading.Lock()


def real():
    return getattr(sqlite3, "real", sqlite3.connect)


def moved(r, close, day, cut):
    """One row of valuation_snapshot at a newer close: whatever is a multiple of the price moves with it."""
    k = close / cut / r["price"]
    up = lambda n: r[n] and r[n] * k
    out = {"price": close, "price_date": day, "mcap_cr": up("mcap_cr"), "pe": up("pe"), "pb": up("pb"), "fcf_yield": r["fcf_yield"] and r["fcf_yield"] / k}
    a, debt = r["ev_ebitda"], r["netdebt_ebitda"]                                # of the company's whole price only the shares move, not the net debt
    out["ev_ebitda"] = a if a is None else (a - debt) * k + debt if debt is not None else a * k
    for n, rate in (("implied_g_11", .11), ("implied_g_12", .12), ("implied_g_13", .13)):
        out[n] = r[n]
        if r[n] is not None and r["fcf_base"] and a and debt is not None and a != debt:
            out[n] = needs((r["mcap_cr"] * (k + debt / (a - debt))) / r["fcf_base"], rate, r[n])
    return out


def needs(times, rate, was):
    """The ten year growth in cash flow at which paying this many times today's cash flow returns `rate` a year, with 5% growth after that: the rule the saved figures were made by."""
    def worth(g):
        q = (1 + g) / (1 + rate)
        return sum(q ** t for t in range(1, 11)) + q ** 10 * 1.05 / (rate - .05)
    lo, hi = -.6, 1.5
    if not worth(lo) < times < worth(hi):
        return was
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if worth(mid) < times else (lo, mid)
    return round(lo, 4)


def bar(t):
    """[(day, open, high, low, close, volume)] since the saved closes, and a month at least, for one Yahoo name; [] when it does not answer."""
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?range={closes.span()}&interval=1d"
    for wait in (0, 2):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as r:
                x = json.load(r)["chart"]["result"][0]
            q = x["indicators"]["quote"][0]
            return [(datetime.fromtimestamp(d, closes.IST).date().isoformat(), *v) for d, *v in zip(x.get("timestamp") or [], q["open"], q["high"], q["low"], q["close"], q["volume"])]
        except Exception:
            pass
    return []


_bars, _barl = {"read": None, "whole": None, "bars": {}, "file": False}, threading.Lock()


def gather():
    """The closes, and each share's highs, lows and volumes: some twenty seconds of asking, done before anything on show is touched. Asked again at the next reading only while Yahoo still leaves the newest day empty for many shares, as it does for some hours after the bell."""
    with _barl:
        if not _bars["file"]:                                                      # start from the reading on file: when its day is still the newest one, nothing but the closes is asked
            _bars["file"] = True
            d = kept()
            if d:
                _bars.update(read=d["read"], whole=d["day"], bars=bars_of(d))
        got = closes.latest()
        if got and _bars["read"] != got["read"] and _bars["whole"] != got["day"]:
            T = {i: t for i, t in closes.tickers().items() if i in got["rows"] and i not in closes.INDEX}
            with ThreadPoolExecutor(16) as p:
                _bars.update(read=got["read"], bars={i: {b[0]: b for b in L} for i, L in zip(T, p.map(bar, T.values()))})
            has = sum((_bars["bars"][i].get(got["day"]) or [None])[-1] is not None for i in T)
            _bars["whole"] = got["day"] if has > .9 * len(T) else None
            keep(BOX, got)
        return got, _bars["bars"]


def keep(box, got):
    """Put a complete reading on file, so that the next start opens on this day at once. Only the sessions after the saved closes, and the saved day itself, which shows a split."""
    old = closes.saved()["day"]
    if _bars["whole"] != got["day"]:
        return False
    out = {**got, "rows": {i: [x for x in r if x[0] >= old] for i, r in got["rows"].items()}, "bars": {i: [b for d, b in B.items() if d > old] for i, B in _bars["bars"].items()}}
    f = Path(box) / DAY
    f.with_suffix(".new").write_bytes(gzip.compress(json.dumps({**out, "rows": {i: r for i, r in out["rows"].items() if r}}, separators=(",", ":")).encode(), 6, mtime=0))
    f.with_suffix(".new").replace(f)
    return True


def kept():
    """The newest complete reading on file, when it is newer than the saved closes; None otherwise."""
    best = None
    for f in (HERE.parent / DAY, BOX / DAY):
        try:
            d = json.loads(gzip.decompress(f.read_bytes()))
            if d["day"] > closes.saved()["day"] and (not best or d["day"] > best["day"]):
                best = d
        except (OSError, EOFError, ValueError, KeyError):
            pass
    return best


def first(server):
    """Open on the last complete reading, without waiting for anybody. The live one follows, and when its closes are the same nothing changes on the pages."""
    d = None if _bars["whole"] and closes.known()[0] else kept()
    return bool(d) and renew(server, (d, bars_of(d)))


def bars_of(d):
    return {i: {b[0]: b for b in B} for i, B in d["bars"].items()}


def write(got, bars):
    """The sessions after the saved ones, as a small database beside the stored figures."""
    con = real()(f"file:{FROM.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    dst = BOX / f"closes-{got['day']}-{got['read'][:16].replace(':', '')}-{time.time_ns()}.db"
    dst.unlink(missing_ok=True)
    new = real()(dst)
    try:
        cols = [r[1] for r in con.execute("PRAGMA table_info(price_daily)")]
        new.execute(con.execute("SELECT sql FROM sqlite_master WHERE name = 'price_daily'").fetchone()[0])
        new.execute("CREATE TABLE ohlc (isin, date, o, h, l, c, v, val, PRIMARY KEY (isin, date)) WITHOUT ROWID")
        last = {r["entity"]: r for r in con.execute("SELECT entity, ticker, kind, date, close, adj_close FROM price_daily WHERE date = (SELECT max(date) FROM price_daily WHERE kind = 'stock')")}
        P, old = closes.prices(got), closes.saved()["close"]
        for i, r in got["rows"].items():
            for d, c in r if i in old else ():                                   # the chart's bars: a day without a high, a low or a volume is left out, for the chart readings cannot do without them
                b = bars.get(i, {}).get(d)
                if d > old[i][1] and b and None not in (*b[1:4], b[5]):
                    new.execute("INSERT INTO ohlc VALUES (?,?,?,?,?,?,?,?)", (i, d, *b[1:4], c, b[5], c * b[5]))
            o = last.get(i)
            if not o or not o["close"]:
                continue
            cut = P[i][3] if i in P else 1.0
            for d, c in r:
                if d > o["date"]:
                    x = dict.fromkeys(cols)
                    b = bars.get(i, {}).get(d)
                    x.update(entity=i, ticker=o["ticker"], kind=o["kind"], date=d, close=c, adj_close=c / cut * (o["adj_close"] or o["close"]) / o["close"], volume=b and b[5], source_type="vendor_reported", source="yahoo", announced_at=f"{d}T15:30:00+05:30", fetched_at=got["read"], vendor_vintage="latest close", verification="unverified")
                    new.execute(f"INSERT INTO price_daily ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", [x[c] for c in cols])
        new.execute("CREATE INDEX live_kind ON price_daily (kind, date)")
        vc = [r[1] for r in con.execute("PRAGMA table_info(valuation_snapshot)")]
        V = con.execute("SELECT * FROM valuation_snapshot").fetchall()
        new.execute(f"CREATE TABLE valuation_snapshot ({','.join(vc)}, PRIMARY KEY (isin))")
        for r in V:
            x = dict(r)
            p = P.get(r["isin"])
            if p and r["price"] and p[1] > (r["price_date"] or ""):
                x.update(moved(r, p[0], p[1], p[3]))
            new.execute(f"INSERT INTO valuation_snapshot VALUES ({','.join('?' * len(vc))})", [x[c] for c in vc])
        newer.lay(con, new)
        new.commit()
    finally:
        new.close(), con.close()
    return dst, cols


# what is worked out from prices and kept in the store (boat.py): made again when a new session has closed. Found on 2 Jan 2027 by building the store on both sets of closes and comparing them.
# Studies of past years (lab, labs, labpage, claims, whatif) stay as they came with the figures: they print the day they were made.
PRICED = set("""moves boat_flows boat_facts pm_list pm_daily company_universe px_all counts val_now mandate_ix mandate mcap owned pm_fund pm_ship ffund streaks chartmark caps pm_next fno hx hrisk ixold
    why_tagged why_day why_seg why_recut readings reading versus fday bestfunds finds fnames fsources tech fscan fwhat proof proofacc proofgrown proofweeks shortlist trades mirror span quant quantmap edge impactcost times listtrend
    month_ends boat_market boat_navs ixd ixday nifty500days alldays sensex_w sensex_f sensex_q lchart rec book3 bonds bondfelt eco mreach mtold drivers driver dcf dcf1 dcfmkt fwd fwd1 results ranks bk_today bk_board bk_past eb_prices patterns chain_set chain_all""".split())

_mine = threading.local()                                                        # the closes the question in this thread is being answered on


def reset():
    """New saved figures came in: what was laid over the old ones is no longer right."""
    _at.update(day=None, file=None, more=None, turn=_at["turn"] + 1)


def renew(server, have=None):
    """Put the newest closes, and the newest days of what is not a share price (newer.py), under every page at once. True when something changed.
    Whatever rested on the older ones is let go and worked out again when it is asked for, so no page mixes two days and the two are never in memory together."""
    got, bars = have or gather()
    brokerday.lay()
    with _lock:
        more = (newer.stamp(), got and hash((_bars["whole"] == got["day"] or "bars" in got, *((i, *r[-1]) for i, r in sorted(got["rows"].items()) if r))), brokerday.stamp())      # the closes themselves, and whether their highs and lows are all in
        if not got or (_at["day"], _at["more"]) == (got["day"], more):
            return False
        t, B = time.time(), server.boat
        f, cols = write(got, bars)
        family = lambda k: k[0] if isinstance(k, tuple) else k
        with B.STORE["lock"]:
            B.STORE["now"] = {k: v for k, v in list(B.STORE["now"].items()) if family(k) not in PRICED}
            _at.update(file=f, cols=",".join(cols), day=got["day"], more=more, turn=_at["turn"] + 1)
        with server.HOTL:
            server.HOT.clear()
        sweep(f)
        print(f"closes of {got['day']} are on the pages, {time.time() - t:.1f} s", flush=True)
    return True


def warm(server):
    """The one page that takes half a minute on new closes (2 Jan 2027: 32 s, the others 0 to 8), worked out before somebody asks. On a list and a lock of its own, so nobody waits for it."""
    B, turn = server.boat, _at["turn"]
    was = B.STORE["now"]
    _mine.file, B.BUILD.at = _at["file"], (dict(was), threading.RLock())
    try:
        for name in ("f_reading", "f_trades"):
            server.plain(name, {"f": [server.front.HOME]})
        made = B.BUILD.at[0]
    finally:
        del _mine.file
        B.BUILD.at = None
    with B.STORE["lock"]:
        if turn == _at["turn"] and B.STORE["now"] is was:
            for k, v in made.items():
                was.setdefault(k, v)


def steady(server):
    """Every question is answered on one set of closes from start to end. When newer ones were laid while it was being worked out, it is worked out once more, so nothing old is kept as new."""
    plain, B = server.plain, server.boat

    def one(name, qs):
        if getattr(B.BUILD, "at", None):
            return plain(name, qs)
        for _ in range(2):
            turn = _at["turn"]
            _mine.file, B.BUILD.at = _at["file"], (B.STORE["now"], B.STORE["lock"])
            try:
                out = plain(name, qs)
            finally:
                del _mine.file
                B.BUILD.at = None
            if turn == _at["turn"]:
                break
        return out
    server.plain = one


def sweep(keep):
    """Remove the files of earlier readings. Those of the last ten minutes stay: a page may still be reading one."""
    for f in BOX.glob("closes-*.db"):
        try:
            if f != keep and time.time() - f.stat().st_mtime > 600:
                f.unlink()
        except OSError:
            pass


def state():
    """(the newer session still on its way, if any; True when Yahoo did not answer and the saved closes stand). Never waits for an answer itself."""
    new, failed = closes.known()
    return new if new and new != _at["day"] else None, failed and not (new and _at["day"])


def over(con, db):
    """Lay the newer sessions over one connection."""
    db, f = str(db).split("?")[0], getattr(_mine, "file", _at["file"])
    if f and db.endswith("data/research.db"):
        con.execute("ATTACH ? AS live", (str(f),))
        con.execute(f"CREATE TEMP VIEW price_daily AS SELECT rowid AS rowid, {_at['cols']} FROM main.price_daily UNION ALL SELECT NULL, {_at['cols']} FROM live.price_daily")
        con.execute("CREATE TEMP VIEW valuation_snapshot AS SELECT rowid AS rowid, * FROM live.valuation_snapshot")
        con.execute("CREATE TEMP VIEW index_daily AS SELECT rowid AS rowid, * FROM main.index_daily UNION ALL SELECT 1000000000 + rowid, * FROM live.index_daily")
        for t in ("macro_series", "fund_nav"):
            con.execute(f"CREATE TEMP VIEW {t} AS SELECT * FROM main.{t} UNION ALL SELECT * FROM live.{t}")
    elif f and db.endswith("data/nav.db"):
        con.execute("ATTACH ? AS live", (str(f),))
        con.execute("CREATE TEMP VIEW nav AS SELECT code, d, nav FROM main.nav UNION ALL SELECT n.code, n.d, n.nav FROM live.nav n WHERE n.d > (SELECT max(d) FROM main.nav)")
    elif f and db.endswith("data/ohlc.db"):
        con.execute("ATTACH ? AS live", (str(f),))
        con.execute("CREATE TEMP VIEW ohlc AS SELECT isin, date, o, h, l, c, v, val FROM main.ohlc UNION ALL SELECT isin, date, o, h, l, c, v, val FROM live.ohlc")
    return con


if __name__ == "__main__":                                                       # refresh.yml, and by hand: the newest complete day, for the repository
    had, (got, _) = kept(), gather()
    there = HERE.parent / DAY
    new = got and _bars["whole"] == got["day"] and (not there.exists() or not had or got["day"] > had["day"])
    print(got and got["day"], "written" if new and keep(HERE.parent, got) else "nothing newer, or not every share answered")
