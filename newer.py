"""What changes every day and is not a share price: foreign and domestic flows, government bond yields, the ECB's rates, NSE's indices and fund NAVs, for the days after the saved figures end.

  newer.json              made by refresh.yml, so the days a source shows only once (NSE's flows) are kept
  equities/data/cache/newer.json   what this running copy has read since; never committed

The saved figures are not touched. equities/fresh.py lays these days over them, and a day the saved figures already have is left as it is.
A source that does not answer, or refuses, costs only its own figures. Nobody is asked twice within the hour.

Usage: python newer.py            read everything into newer.json
       python newer.py codes      list the funds whose NAVs the app uses (needs equities/data), into nav_codes.json"""
import csv
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEPT, MINE, CODES = HERE / "newer.json", HERE / "equities/data/cache/newer.json", HERE / "nav_codes.json"
IST = timezone(timedelta(hours=5, minutes=30))
NSE, ECB, RBI, AMFI = "https://www.nseindia.com/api/fiidiiTradeReact", "https://api.frankfurter.dev/v1/", "https://www.rbi.org.in/", "https://portal.amfiindia.com/DownloadNAVHistoryReport_Po.aspx?frmdt={}&todt={}"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Accept": "*/*"}
INDEX = "https://nsearchives.nseindia.com/content/indices/ind_close_all_{:%d%m%Y}.csv"


def get(u, wait=60):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=wait) as r:
        return r.read().decode("utf-8", "replace")


def load(*files):
    """The days of every file together: {"macro": {series: {day: row}}, "nav": {code: {day: nav}}, "index": {day: {name: row}}}. The first print of a day stands."""
    out = {"macro": {}, "nav": {}, "index": {}, "read": ""}
    for f in files or (KEPT, MINE):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for k in ("macro", "nav", "index"):
            for s, v in d.get(k, {}).items():
                mine = out[k].setdefault(s, {})
                mine.update({p: x for p, x in v.items() if p not in mine})
        out["read"] = max(out["read"], d["read"])
    return out


def since():
    """The day the saved figures end."""
    return json.loads((HERE / "market.json").read_text(encoding="utf-8")).get("day") or (date.today() - timedelta(14)).isoformat()


def flows(now, have):
    """NSE's own table: the latest session only, so each one has to be read on its day."""
    for r in json.loads(get(NSE)):
        who = "FII" if r["category"].upper().startswith("FII") else "DII"
        d = datetime.strptime(r["date"], "%d-%b-%Y").date().isoformat()
        yield f"{who}_NET_CASH", d, float(str(r["netValue"]).replace(",", "")), "INR cr", "B", "exchange", "NSE provisional FII/DII cash", NSE


def ecb(now, have):
    d = json.loads(get(f"{ECB}{since()}..?base=USD&symbols=INR,EUR,GBP,JPY,CNY"))
    for day, v in d["rates"].items():
        for c, x in v.items():
            yield f"ECB_USD{c}", day, float(x), f"{c} per USD", "E", "regulator", "ECB reference rate via frankfurter.dev", ECB


def yields(now, have):
    """RBI's front page, read by the same rules as the saved figures (equities/scripts/fetch_gsec.py)."""
    sys.path.insert(0, str(HERE / "equities/scripts"))
    import fetch_gsec as G
    x = G.box(get(RBI))
    if len(x["bonds"]) < 3 or not all(2 < v < 15 for _, _, v in x["bonds"]):
        raise ValueError("the bond figures do not look like yields")
    for c, m, v in x["bonds"]:
        if t := G.SPAN.get(m - int(x["on"][:4])):
            yield f"INGS_{t}Y", x["on"], v, "% a year", "A", "regulator", f"RBI front page, {c}% GS {m}", RBI
    for k, s in (("repo", "IN_REPO"), ("tbill91", "IN91D"), ("sdf", "IN_SDF"), ("crr", "IN_CRR")):
        if x[k] is not None:
            yield s, x["on"], x[k], "% a year", "A", "regulator", "RBI front page", RBI


def navs(text, codes):
    """{code: {day: nav}} of AMFI's own file. Columns are found by their headings."""
    out, at = {}, {}
    for line in text.splitlines():
        p = [x.strip() for x in line.split(";")]
        if p[0] == "Scheme Code":
            at = {h: i for i, h in enumerate(p)}
        elif p[0] in codes and at and len(p) == len(at) and re.fullmatch(r"[\d,]+(\.\d+)?", p[at["Net Asset Value"]]):
            v = float(p[at["Net Asset Value"]].replace(",", ""))
            if v > 0:
                out.setdefault(p[0], {})[datetime.strptime(p[at["Date"]], "%d-%b-%Y").date().isoformat()] = v
    return out


def indices(text, day):
    """{name: [close, P/E, P/B, dividend yield, turnover in crore]} of one of NSE's daily files; {} when the file is for another session."""
    num = lambda x: float(x) if re.fullmatch(r"-?[\d,]*\.?\d+", x := (x or "").strip().replace(",", "")) else None
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        r = {k.strip(): v for k, v in r.items() if k}
        if r.get("Index Date", "").strip() == f"{day:%d-%m-%Y}" and num(r["Closing Index Value"]):
            out[r["Index Name"].strip()] = [num(r.get(k)) for k in ("Closing Index Value", "P/E", "P/B", "Div Yield", "Turnover (Rs. Cr.)")]
    return out


def top_up(to=MINE, log=print):
    """Read every source once and write what is new. True when something was."""
    old, now = load(), datetime.now(IST)
    mine = load(to)
    n = 0
    for f in (flows, ecb, yields):
        try:
            for s, d, *rest in f(now, old):
                if d > since() and d not in old["macro"].get(s, {}):
                    mine["macro"].setdefault(s, {})[d] = [*rest, now.isoformat(timespec="seconds")]
                    n += 1
        except (Exception, SystemExit) as e:
            log("newer:", f.__name__, type(e).__name__, str(e)[:120], flush=True)
    d = date.fromisoformat(since()) + timedelta(1)
    while d <= now.date():
        k = d.isoformat()
        if d.weekday() < 5 and (k < now.date().isoformat() or now.hour >= 19) and (k not in old["index"] or (now.date() - d).days < 3 and not any("G-Sec" in x for x in old["index"][k])):     # the bond indices join a day's file late in the evening
            try:
                v = indices(get(INDEX.format(d)), d)
                if len(v) > max(50, len(old["index"].get(k, {}))):
                    mine["index"][k] = v
                    n += 1
            except urllib.error.HTTPError as e:                                  # a holiday has no file
                if e.code != 404:
                    log("newer: indices", k, e.code, flush=True)
            except Exception as e:
                log("newer: indices", k, type(e).__name__, str(e)[:120], flush=True)
        d += timedelta(1)
    try:
        codes = set(json.loads(CODES.read_text(encoding="utf-8")))
        newest = max((d for v in old["nav"].values() for d in v), default=since())
        a, b = date.fromisoformat(newest) - timedelta(3), now.date() - timedelta(1 if now.hour < 23 else 0)        # three days again: funds holding foreign shares print a day late
        last = b - timedelta(max(0, b.weekday() - 4))                            # no NAV on a Saturday or a Sunday
        if newest < last.isoformat():
            while a <= b:                                                        # AMFI answers for ninety days at a time
                for c, v in navs(get(AMFI.format(f"{a:%d-%b-%Y}", f"{min(b, a + timedelta(80)):%d-%b-%Y}"), 150), codes).items():
                    for d, x in v.items():
                        if d > since() and d not in old["nav"].get(c, {}):
                            mine["nav"].setdefault(c, {})[d] = x
                            n += 1
                a += timedelta(81)
    except Exception as e:
        log("newer: navs", type(e).__name__, str(e)[:120], flush=True)
    if n:
        mine["read"] = now.isoformat(timespec="minutes")
        to.parent.mkdir(parents=True, exist_ok=True)
        tmp = to.with_suffix(".part")
        tmp.write_text(json.dumps(mine, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")
        tmp.replace(to)
    return n > 0


_next = {"at": 0.0}


def hourly():
    if time.time() >= _next["at"]:
        _next["at"] = time.time() + 3600
        top_up()


def stamp():
    return tuple(f.stat().st_mtime_ns if f.exists() else 0 for f in (KEPT, MINE))


def lay(con, new):
    """Write the days after the saved ones into `new`, in the shape of the saved tables. con: the saved figures."""
    got = load()
    for t in ("macro_series", "fund_nav", "index_daily"):
        new.execute(con.execute("SELECT sql FROM sqlite_master WHERE name = ?", (t,)).fetchone()[0])
    new.execute("CREATE TABLE nav (code INTEGER NOT NULL, d TEXT NOT NULL, nav REAL NOT NULL, PRIMARY KEY (code, d)) WITHOUT ROWID")
    top = con.execute("SELECT max(id) FROM macro_series").fetchone()[0] or 0
    for s, v in got["macro"].items():
        last = con.execute("SELECT max(period) FROM macro_series WHERE series_id = ?", (s,)).fetchone()[0] or ""
        for d, (x, unit, layer, kind, src, url, seen) in sorted(v.items()):
            if d <= last:
                continue
            top += 1
            new.execute("INSERT INTO macro_series (id, series_id, period, value, unit, layer, source_type, source, source_url, as_of, announced_at, fetched_at, verification) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,'verified')", (top, s, d, x, unit, layer, kind, src, url, d, seen, seen))
            if s == "INGS_10Y" and d > (con.execute("SELECT max(date) FROM price_daily WHERE entity = 'IN10Y_YIELD'").fetchone()[0] or ""):
                new.execute("""INSERT OR IGNORE INTO price_daily (entity, ticker, kind, date, close, adj_close, source_type, source, source_url, announced_at, fetched_at, vendor_vintage, verification)
                               VALUES ('IN10Y_YIELD','RBI','rate',?,?,?,'regulator','RBI',?,?,?,'rbi|v1','verified')""", (d, x, x, url, seen, seen))
    last = con.execute("SELECT max(date) FROM index_daily").fetchone()[0]
    for d, v in got["index"].items():
        if d > last:
            new.executemany("INSERT INTO index_daily (date, index_name, close, pe, pb, div_yield, turnover_cr, source_file, fetched_at) VALUES (?,?,?,?,?,?,?,?,?)", [(d, k, *x, f"ind_close_all_{d[8:]}{d[5:7]}{d[:4]}.csv", got["read"]) for k, x in v.items()])
    ends, today = dict(con.execute("SELECT code, max(nav_date) FROM fund_nav GROUP BY code")), datetime.now(IST).strftime("%Y-%m")
    for c, v in got["nav"].items():
        new.executemany("INSERT INTO nav VALUES (?,?,?)", [(int(c), d, x) for d, x in v.items()])
        if int(c) in ends:                                                       # this table holds month-ends: a month goes in when it is over
            for m in {d[:7] for d in v if d[:7] < today and d[:7] > ends[int(c)][:7]}:
                d = max(x for x in v if x[:7] == m)
                new.execute("INSERT INTO fund_nav (code, nav_date, nav, announced_at, verification) VALUES (?,?,?,?,'verified')", (int(c), d, v[d], d))


def codes():
    import sqlite3
    a, b = (sqlite3.connect(f"file:{(HERE / 'equities/data' / n).as_posix()}?mode=ro", uri=True) for n in ("nav.db", "research.db"))
    L = {str(c) for c, in a.execute("SELECT code FROM fund")} | {str(c) for c, in b.execute("SELECT code FROM fund_nav_scheme")}
    CODES.write_text(json.dumps(sorted(L, key=int), separators=(",", ":")), encoding="utf-8")
    print(len(L), "funds")


if __name__ == "__main__":
    if "codes" in sys.argv:
        codes()
    else:
        print("something new" if top_up(KEPT) else "nothing new")
