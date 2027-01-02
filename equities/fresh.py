"""Puts the newest closes (closes.py, shared with Sales) under every page of this half without changing a saved file.

Each connection sees price_daily, ohlc and valuation_snapshot as the saved table plus the sessions after it. The sessions live in a small file of their own; the saved closes stay as they are."""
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
import closes                                                                    # noqa: E402
import newer                                                                     # noqa: E402

BOX = HERE / "data/cache"
FROM = HERE / "data/research.db"
_at, _lock = {"day": None, "file": None, "more": None}, threading.Lock()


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


def write(got):
    """The sessions after the saved ones, as a small database beside the stored figures."""
    con = real()(f"file:{FROM.as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    dst = BOX / f"closes-{got['day']}-{got['read'][:16].replace(':', '')}-{int(time.time())}.db"
    dst.unlink(missing_ok=True)
    new = real()(dst)
    try:
        cols = [r[1] for r in con.execute("PRAGMA table_info(price_daily)")]
        new.execute(con.execute("SELECT sql FROM sqlite_master WHERE name = 'price_daily'").fetchone()[0])
        T = {i: t for i, t in closes.tickers().items() if i in got["rows"] and i not in closes.INDEX}
        with ThreadPoolExecutor(8) as p:
            bars = {i: {b[0]: b for b in L} for i, L in zip(T, p.map(bar, T.values()))}
        new.execute("CREATE TABLE ohlc (isin, date, o, h, l, c, v, val, PRIMARY KEY (isin, date)) WITHOUT ROWID")
        last = {r["entity"]: r for r in con.execute("SELECT entity, ticker, kind, date, close, adj_close FROM price_daily WHERE date = (SELECT max(date) FROM price_daily WHERE kind = 'stock')")}
        P, old = closes.prices(), closes.saved()["close"]
        for i, r in got["rows"].items():
            for d, c in r if i in old else ():                                   # the chart's bars: open, high, low and volume where Yahoo has them, else the close alone
                if d > old[i][1]:
                    b = bars.get(i, {}).get(d) or (d, *[None] * 5)
                    new.execute("INSERT INTO ohlc VALUES (?,?,?,?,?,?,?,?)", (i, d, *b[1:4], c, b[5], c * b[5] if b[5] else None))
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
FIRST = ["page?", "f_macro?f={}", "f_day?f={}", "f_span?f={}&n=6", "fund?key={}", "next?key={}", "cover?key={}", "portfolio?key={}", "f_reading?f={}", "f_trades?f={}", "f_list?f={}", "f_quant?f={}", "f_breakouts?f={}"]
_mine = threading.local()                                                        # the thread that prepares the next closes sees them before anybody else does


def reset():
    """New saved figures came in: what was laid over the old ones is no longer right."""
    _at.update(day=None, file=None, more=None)


def renew(server):
    """When a new session has closed: read its prices, work out behind the readers' backs what rests on them, and only then show both at once. Takes some minutes. True when something changed."""
    newer.hourly()                                                               # flows, yields, the ECB and fund NAVs: a slow or silent source only delays this thread
    got, more = closes.latest(), newer.stamp()
    if not got or (_at["day"], _at["more"]) == (got["day"], more):
        return False
    with _lock:
        t, B, was = time.time(), server.boat, _at["file"]
        f, cols = write(got)
        _at["cols"] = ",".join(cols)
        family = lambda k: k[0] if isinstance(k, tuple) else k
        new = {k: v for k, v in list(B.STORE["now"].items()) if family(k) not in PRICED}
        _mine.file, B.BUILD.at = f, (new, threading.RLock())
        try:
            for u in FIRST:
                name, _, q = u.format(server.front.HOME).partition("?")
                try:
                    server.plain(name, server.parse_qs(q))
                except Exception as e:                                           # one page's figures must not cost the others theirs: this one is worked out when somebody opens it
                    print("newer closes:", name, type(e).__name__, str(e)[:120], flush=True)
        finally:
            _mine.file = B.BUILD.at = None
        with B.STORE["lock"]:
            B.STORE["now"] = new
            _at.update(file=f, day=got["day"], more=more)
        with server.HOTL:
            server.HOT.clear()
        sweep(f, was)
        print(f"closes of {got['day']} are on the pages, {time.time() - t:.0f} s", flush=True)
    return True


def sweep(*keep):
    """Remove the files of earlier readings. The one just replaced stays a while longer: a page may still be reading it."""
    for f in BOX.glob("closes-*.db"):
        if f not in keep:
            try:
                f.unlink()
            except OSError:
                pass


def day():
    """The session the pages are on, and the newer one still being prepared, if any."""
    new = closes.day()
    return _at["day"], new if new and new != _at["day"] else None


def over(con, db):
    """Lay the newer sessions over one connection."""
    db, f = str(db).split("?")[0], getattr(_mine, "file", None) or _at["file"]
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
