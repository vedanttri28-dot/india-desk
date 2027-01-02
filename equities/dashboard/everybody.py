"""Every house the Sales half follows, read for the Equities pages: mutual funds, life insurers and pension funds, by fund and month.

  frame(con)     one row per fund, month and share for the last 14 months: f (fund number), m (month number), i (share number), w (weight), q (shares today's count), v (₹ crore)
  funds(con)     what each fund number is: house, kind, name, category, managers, record
  prices(con)    month-end closes for every share on file, put on today's share count

The files are public disclosures in sales/data. Insurers print weights only, so their buying cannot be told from a price move alone; `q` is empty there and every page says so.
"""
import csv
import json
import re
import sqlite3
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(ROOT / "scripts"),) if p not in sys.path]
import boat as B
import notes as N
import today as T

SALES = ROOT.parent / "sales"
OWN = N.mark(Path(__file__))
PASSIVE = re.compile(r"\bindex\b|\betf\b|nifty|sensex|arbitrage|equal weight|\bbse\b|momentum 30|low volatility|quality 30|equity savings", re.I)
FIRST = {"icici": ("ICICI Prudential Life", "Life insurer"), "sbi": ("SBI Life", "Life insurer"), "invesco": ("Invesco Mutual Fund", "Mutual fund")}
PARTIAL = {}                                                                     # houses that print only their largest shares: a name missing there is not a sale
KINDS = ["Mutual fund", "Life insurer", "Pension fund"]
CAT = [(r"hybrid|balanced|asset allocat|savings|retirement|children|pension|solution", "Mixed"), (r"large *(&|and) *mid", "Large and mid"), (r"large|blue *chip|top ?100", "Large"), (r"small", "Small"), (r"mid", "Mid"),
       (r"flexi|multi ?cap|focus|value|contra|elss|tax|dividend|equity fund$|growth|opportunit|maximi|pure|bluechip", "Across sizes"), (r"sector|themat", "One theme")]


def houses():
    """house folder -> (name, kind)."""
    def build():
        out = dict(FIRST)
        p = SALES / "providers/amc_registry.py"
        if p.exists():
            m = {}
            exec(compile(p.read_text(encoding="utf-8").split("\nimport houses")[0], str(p), "exec"), m)      # the table only: its last lines need the rest of the Sales half
            PARTIAL.update(m.get("PARTIAL", {}))
            for k, a in m["AMCS"].items():
                t = a.get("kind") or ""
                out[k] = (a.get("house") or a["name"], "Life insurer" if "insur" in t.lower() else "Pension fund" if "pension" in t.lower() else "Mutual fund")
        return out
    return B.mem("eb_houses", build)


def files():
    return sorted((SALES / "data").glob("*/ratings_history.pq")) if SALES.exists() else []


def mark():
    """Changes when any house's file does."""
    F = files()
    return (len(F), max((p.stat().st_mtime_ns for p in F), default=0), date.today().isoformat())


def rows_(p):
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


plain = lambda s: re.sub(r"[^a-z0-9]", "", re.sub(r"\b(ltd|limited|the|company|co|india|of|and)\b", "", re.sub(r"\(.*?\)", " ", (s or "").lower())))


def named():
    """spelling of a company -> isin, for the houses that print no code."""
    def build():
        isin = {r["symbol"]: r["isin"] for r in rows_(SALES / "assets/universe.csv") if r["isin"]}
        out = {}
        for r in rows_(SALES / "assets/company_names.csv"):
            if r["symbol"] in isin:
                for n in (r["spelling"], r["Company"]):
                    out.setdefault(n, isin[r["symbol"]]); out.setdefault(plain(n), isin[r["symbol"]])
        return out
    return B.mem(("eb_named", mark()), build)


def raw(months=None, least=None):
    """The files as one pandas table: house, Fund, Month, ISIN, Weight, Shares, Value_cr. months: only these."""
    import pandas as pd
    L = []
    for p in files():
        f = [("Month", "in", list(months))] if months else [("Month", ">=", least)] if least else None
        d = pd.read_parquet(p, columns=["Month", "Fund", "Company", "ISIN", "Weight", "Shares", "Value_cr"], filters=f)
        if len(d):
            L.append(d.assign(house=p.parent.name))
    if not L:
        return None
    D = pd.concat(L, ignore_index=True)
    no = D.ISIN.isna() | ~D.ISIN.astype("string").str.match(r"^IN[A-Z0-9]{10}$", na=False)
    look = dict(zip(D.Company[~no].map(plain), D.ISIN[~no])) | named()
    u = D.Company[no].drop_duplicates()
    hit = {c: look.get(c) or look.get(plain(c)) for c in u}
    D["ISIN"] = D.ISIN.astype(object).where(~no, D.Company.map(hit))
    return D[D.ISIN.notna() & (D.Weight > 0)]


def factors():
    """isin -> [(ex-date, factor)]: what one old share became, so that a split is not read as buying."""
    def build():
        out = defaultdict(list)
        try:
            o = sqlite3.connect(f"file:{(ROOT / 'data/ohlc.db').as_posix()}?mode=ro", uri=True)
            for i, d, f in o.execute("SELECT isin, date, factor FROM action WHERE factor IS NOT NULL AND factor > 0 AND factor <> 1 ORDER BY date"):
                out[i].append((d, f))
            o.close()
        except sqlite3.Error:
            pass
        return dict(out)
    return B.mem("eb_factors", build)


def onto(i, month, last):
    """Multiply a share count of `month` by this to compare it with one of `last`."""
    k = 1.0
    for d, f in factors().get(i, []):
        if month < d[:7] <= last:
            k /= f
    return k


def last():
    """The last day prices are on file for."""
    def build():
        try:
            o = sqlite3.connect(f"file:{(ROOT / 'data/ohlc.db').as_posix()}?mode=ro", uri=True)
            d = o.execute("SELECT max(date) FROM done").fetchone()[0]
            o.close()
            return d or ""
        except sqlite3.Error:
            return ""
    return B.mem("eb_last", build)


def prices(con):
    """(months, isins, table of adjusted month-end closes): every share the exchange files hold, not only today's index."""
    import numpy as np
    import pandas as pd
    def build():
        o = sqlite3.connect(f"file:{(ROOT / 'data/ohlc.db').as_posix()}?mode=ro", uri=True)
        days = [d for (d,) in o.execute("SELECT date FROM done WHERE date IS NOT NULL ORDER BY date")]
        end = {}
        for d in days:
            end[d[:7]] = d
        q = list(end.values())
        d = pd.read_sql(f"SELECT isin, date, c FROM ohlc WHERE date IN ({','.join('?' * len(q))}) AND c > 0", o, params=q)
        d["m"], kept = d.date.str[:7], days[-1]
        if any(r[1] == "live" for r in o.execute("PRAGMA database_list")):        # sessions after the saved ones (fresh.py): the month's newest close wins
            new = pd.read_sql("SELECT isin, date, c FROM live.ohlc WHERE c > 0 AND date > ? ORDER BY date", o, params=[kept])
            new = new.assign(m=new.date.str[:7])
            end.update(new.groupby("m").date.max()); days += sorted(set(new.date))
            d = pd.concat([d, new]).drop_duplicates(["isin", "m"], keep="last")
        o.close()
        t = d.pivot(index="m", columns="isin", values="c").astype("float64")
        if t.index[-1] > kept[:7]:                                               # a new month has begun: a share without a newer close keeps its last one
            t.loc[kept[:7]:] = t.loc[kept[:7]:].ffill()
        on = dict(zip(t.index, [end[m] for m in t.index]))
        for i, L in factors().items():
            if i in t:
                for day, f in L:                                                    # earlier closes come down to today's share
                    before = [on[m] < day <= max(days) for m in t.index]
                    t.loc[before, i] *= f
        return t
    p = ROOT / "data/ohlc.db"
    return B.mem(("eb_prices", p.stat().st_mtime_ns if p.exists() else 0), build)


def frame(con):
    """The last 14 months, small enough to keep: codes instead of words, and share counts put on the newest month's basis."""
    import pandas as pd
    def build():
        last = max((max(m) for m in [pd.read_parquet(p, columns=["Month"]).Month.unique() for p in files()[:3]]), default=None)
        if not last:
            return None
        D = raw(least=B.back(last, 13))
        D["h"] = D.house + "|" + D.Fund
        D = D.groupby(["h", "Month", "ISIN"], as_index=False, observed=True)[["Weight", "Shares", "Value_cr"]].sum(min_count=1).rename(columns={"Weight": "w", "Shares": "q", "Value_cr": "v"})
        ms = sorted(D.Month.unique())
        cut = {(i, m): k for i, L in factors().items() if any(ms[0] < d[:7] <= last for d, _ in L) for m in ms if (k := onto(i, m, last)) != 1}
        if cut:
            hit = D.ISIN.isin({i for i, _ in cut})
            D.loc[hit, "q"] *= [cut.get(x, 1.0) for x in zip(D.ISIN[hit], D.Month[hit])]
        fu, mo, sh = (sorted(D[c].unique()) for c in ("h", "Month", "ISIN"))
        out = pd.DataFrame({"f": pd.Categorical(D.h, fu).codes, "m": pd.Categorical(D.Month, mo).codes, "i": pd.Categorical(D.ISIN, sh).codes, "w": D.w.astype("float32"), "q": D.q.astype("float64"), "v": D.v.astype("float32")}).sort_values(["i", "f", "m"], ignore_index=True)
        return {"D": out, "funds": fu, "months": mo, "shares": sh, "at": {s: n for n, s in enumerate(sh)}}
    return B.mem(("eb_frame", OWN, mark()), build)


def gaps():
    """{(house|fund, month)}: lists that were cut short at the source by 2% of the fund or more. A name missing there proves nothing."""
    def build():
        out = set()
        for p in (SALES / "data").glob("*/data_gaps.csv"):
            for r in rows_(p):
                try:
                    if float(r.get("Missing_pct") or 0) >= 2:
                        out.add((f"{p.parent.name}|{r['Fund']}", r["Month"]))
                except ValueError:
                    pass
        return out
    return B.mem(("eb_gaps", mark()), build)


def category(t):
    return next((c for p, c in CAT if re.search(p, t or "", re.I)), "One theme")


def funds(con):
    """One line for each fund number of frame()."""
    def build():
        F, H = frame(con), houses()
        if not F:
            return []
        rec = {(r["house"], r["fund"].lower()): r for r in rows_(SALES / "assets/amfi_performance.csv")}
        who, cat = {}, {}
        for h in {x.split("|")[0] for x in F["funds"]}:
            last = {}
            for r in rows_(SALES / "data" / h / "fund_managers.csv"):
                k = (h, r["Fund"])
                if r["Month"] >= last.get(k, ""):
                    if r["Month"] > last.get(k, ""):
                        last[k], who[k] = r["Month"], []
                    n = (r["Manager"] or "").strip()
                    if n and not re.search(r"overseas|foreign|not read|debt|fixed income", f"{r['Role']} {n}", re.I):
                        who[k].append((T.person(n), r["Managing_since"] or ""))
            p = SALES / "data" / h / "mandates.json"
            if p.exists():
                for f, m in json.loads(p.read_text(encoding="utf-8")).items():
                    cat[h, f] = (m.get("sebiCategory") or "", m.get("mandateType") or "")
        full = defaultdict(lambda: defaultdict(int))                             # one person printed with and without a middle name
        for (h, _), L in who.items():
            for n, _ in L:
                w = n.lower().split()
                if len(w) > 1:
                    full[h, w[0], w[-1]][n] += 1
        one = lambda h, n: max(g, key=g.get) if len(w := n.lower().split()) > 1 and (g := full.get((h, w[0], w[-1]))) and len({x.lower().split()[1] for x in g if len(x.split()) > 2}) < 2 else n
        who = {k: [(one(k[0], n), s) for n, s in L] for k, L in who.items()}
        since = {(h, f.lower(), one(h, T.person(m))): s for h, f, m, s in con.execute("SELECT house, fund, manager, min(since) FROM fund_manager_role WHERE since IS NOT NULL AND since <> '' GROUP BY 1, 2, 3")}
        out = []
        for x in F["funds"]:
            h, f = x.split("|", 1)
            r, c = rec.get((h, f.lower())), cat.get((h, f), ("", ""))
            t = (r and r["category"]) or c[0]
            num = lambda k: float(r[k]) if r and r.get(k) else None
            ex = lambda y: None if num(f"direct_{y}y") is None or num(f"bench_{y}y") is None else num(f"direct_{y}y") - num(f"bench_{y}y")
            name, kind = H.get(h, (h, "Mutual fund"))
            P = {}
            for n, s in who.get((h, f), []):
                P[n] = P.get(n) or s
            P = list(P.items())
            out.append({"house": h, "hname": name, "kind": kind, "fund": f, "cat": "Mixed" if re.search("hybrid", c[1], re.I) else category(f"{t} {f}" if not t else t), "label": t or c[0], "passive": bool(PASSIVE.search(f"{f} {t}")),
                        "who": [(n, s or since.get((h, f.lower(), n), "")) for n, s in P], "aum": num("aum_cr"), "ex": {y: ex(y) for y in (1, 3, 5, 10)}, "bench": r["benchmark"] if r else "", "as_of": r["as_of"] if r else ""})
        return out
    return B.mem(("eb_funds", OWN, mark(), N.mark(Path(__file__))), build)


def _selftest(con=None):
    assert category("Large & Mid Cap Fund") == "Large and mid" and category("Flexi Cap Fund") == "Across sizes" and category("Sectoral/ Thematic") == "One theme" and plain("The Tata Power Company Ltd.") == "tatapower"
    assert PASSIVE.search("Nifty 50 ETF") and not PASSIVE.search("Flexicap Fund")
    if con is None or not files():
        return
    F, L = frame(con), funds(con)
    assert len(F["funds"]) == len(L) > 1000 and len(F["months"]) == 14 and {x["kind"] for x in L} == set(KINDS), (len(L), F["months"])


if __name__ == "__main__":
    con = sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True)
    _selftest(con)
    print("ok")
