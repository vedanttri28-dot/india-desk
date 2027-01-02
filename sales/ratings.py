"""Whose ratings Sales works from: the analysts' consensus, or the reader's own, from a file or typed in.

Every page asks engine.load_coverage(), which asks coverage() here. The reader's own ratings live in their browser session only: never on disk, never in a cache
another visitor shares (see cached)."""
from __future__ import annotations

import functools
import hashlib
import inspect
import io
import json
import os
import pickle
import re

import pandas as pd
import streamlit as st

import market as MK
import rupee
from rupee import IN

ss = st.session_state
STREET, MINE = "Consensus", "My ratings"
KEEP = ("rt_src", "rt_mine", "rt_no", "rt_bad")                       # editor.KEEP: a switch of fund house must not lose them
SCALE = ("Buy", "Accumulate", "Hold", "Reduce", "Sell")
SAYS = {"strong buy": "Buy", "add": "Accumulate", "outperform": "Buy", "overweight": "Buy", "neutral": "Hold", "equal weight": "Hold", "market perform": "Hold", "underperform": "Sell",
        "underweight": "Sell", "strong sell": "Sell", **{s.lower(): s for s in SCALE}}
FIELDS = {"stock": ("stock", "stock name", "company", "company name", "name", "symbol", "nse symbol", "ticker"), "rating": ("rating", "call", "recommendation"),
          "target": ("target", "target price", "tp", "price target"), "date": ("date", "rating date", "as of"), "analyst": ("analyst", "analyst name"),
          "link": ("link", "report link", "report", "url")}
SAMPLE = "Stock,Rating,Target,Date,Analyst,Report link\nRELIANCE,Buy,1450,2026-12-15,,\nInfosys,Hold,1150,2026-12-10,,\nTCS,Reduce,2300,2026-12-05,,\n"
MAX_BYTES, MAX_ROWS = 2_000_000, 5000


def source():
    try:
        s = ss.get("rt_src", STREET)
    except Exception:                                       # no session: a background thread or a script
        s = STREET
    return STREET if s == MINE and ss.get("rt_mine") is None or s not in (STREET, MINE) else s


def key():
    """Changes whenever the ratings in use change."""
    s = source()
    return (s, ss.get("rt_no", 0) if s == MINE else 0, MK.stamp())


def cached(**kw):
    """st.cache_data for a function that reads the ratings. With the reader's own file the result stays in their session."""
    def deco(fn):
        @functools.wraps(fn)
        def shared(_which, *a):
            return fn(*a)
        ps = list(inspect.signature(fn).parameters.values())
        shared.__signature__ = inspect.Signature([inspect.Parameter("which", inspect.Parameter.POSITIONAL_OR_KEYWORD), *(p.replace(default=inspect.Parameter.empty) for p in ps)])
        both = st.cache_data(**{"show_spinner": False, **kw})(shared)

        @functools.wraps(fn)
        def call(*a, **k):
            b = inspect.signature(fn).bind(*a, **k)
            b.apply_defaults()
            which = key()
            if which[0] != MINE:
                return both(which, *b.args)
            box, me = ss.setdefault("_rt_box", {}), (fn.__module__, fn.__qualname__, ss.get("provider"), which, hashlib.sha1(pickle.dumps(b.args)).hexdigest())
            if me not in box:
                while len(box) >= 24:                       # one reader's results, not a second copy of the server
                    box.pop(next(iter(box)))
                box[me] = fn(*b.args)
            v = box[me]
            return v.copy() if isinstance(v, (pd.DataFrame, pd.Series)) else v
        call.clear = both.clear
        return call
    return deco


# ── the frames ───────────────────────────────────────────────────────────────
def _names():
    import engine as E
    n = pd.read_csv(os.path.join(MK.HERE, "assets", "nse_symbols.csv")).drop_duplicates("BB code")
    n["symbol"] = n["symbol"].astype(str).str.removesuffix(".NS")
    return n


@functools.lru_cache(maxsize=1)
def _book():
    """({BB code: name}, {any spelling or symbol: BB code})"""
    plain = lambda s: re.sub(r"\b(ltd|limited|the)\b|[^a-z0-9]", "", str(s).lower())
    n = _names()
    name, find = dict(zip(n["BB code"], n["company"])), {}
    for bb, *said in n[["BB code", "company", "symbol", "matched_name"]].itertuples(index=False):
        for s in (bb, str(bb).removesuffix(" IN"), *said):
            find.setdefault(plain(s), bb)
    c = pd.read_csv(os.path.join(MK.HERE, "assets", "company_names.csv"), dtype=str)
    of = dict(zip(n["symbol"], n["BB code"]))
    for s, co, bb, sym in c[["spelling", "Company", "BB code", "symbol"]].itertuples(index=False):
        bb = bb if isinstance(bb, str) else of.get(sym)
        for x in (s, co) if bb else ():
            find.setdefault(plain(x), bb)
    import aliases as A
    for kind, primary, al in A.rows():
        bb = next((find[plain(x)] for x in (primary, *al) if plain(x) in find), None) if kind == "stock" else None
        for x in (primary, *al) if bb else ():
            find.setdefault(plain(x), bb)
    find.pop("", None)
    return name, find, plain


with open(os.path.join(os.path.dirname(MK.HERE), "desk_config.json"), encoding="utf-8") as _f:
    MIN = json.load(_f)["min_brokers"]                      # a consensus of fewer brokers than this is shown and labelled, and makes no call


def thin(n):
    """True for a consensus too few brokers stand behind. A rating of your own has no count and is never thin."""
    return n is not None and n == n and n < MIN


def backed(n):
    """How many brokers stand behind a target, in words. Empty for a rating of your own."""
    return "" if n is None or n != n else ("Thin coverage, " if thin(n) else "") + f"{n:.0f} broker" + ("" if n == 1 else "s")


def beside(r):
    """The same after a target in a sentence: ", 26 brokers"."""
    w = backed(r.get("brokers"))
    return f", {w[0].lower() + w[1:]}" if w else ""


def count(d):
    """The same words for every row of a table."""
    return [backed(n) for n in d["brokers"]] if "brokers" in d else [""] * len(d)


def verdict(buy, hold, sell):
    """One word for the votes: more than half must say it, else Hold."""
    n = buy + hold + sell
    return "Buy" if n and buy * 2 > n else "Sell" if n and sell * 2 > n else "Hold"


def street():
    """One row per stock the analysts rate: how many, how they split, and the average, median, highest and lowest target."""
    import engine as E
    m, back, shared = MK.read(), {}, {bb for _, bb in E.company_names().values()}
    for bb, i in MK.codes().items():                        # two codes for one company (GETD, GVTD): the one the holdings carry
        if i not in back or bb in shared:
            back[i] = bb
    name = _book()[0]
    rows = []
    for i, s in m.get("consensus", {}).items():
        bb = back.get(i)
        if bb:
            v = m["views"].get(i, {})
            rows.append({"ticker": bb, "company": name.get(bb, bb), "rating": verdict(s["buy"], s["hold"], s["sell"]) if s["n"] else None, "tp": s["mean"], "brokers": s["n"], "buys": s["buy"], "holds": s["hold"],
                         "sells": s["sell"], "newest": max((x["on"] for x in v.values()), default=None), "tp_median": s["median"], "tp_high": s["high"], "tp_low": s["low"], "rated_on": s["on"], "named": len(v)})
    return pd.DataFrame(rows, columns=["ticker", "company", "rating", "tp", "brokers", "buys", "holds", "sells", "tp_median", "tp_high", "tp_low", "rated_on", "named", "newest"])


def named(bb):
    """What each named brokerage last said about one stock, from public headlines, newest first."""
    v = MK.read()["views"].get(MK.codes().get(bb), {})
    return sorted(({"broker": b, **x} for b, x in v.items()), key=lambda r: r["on"], reverse=True)


def parse(data, filename):
    """(ratings, [what is wrong, by row]). Ratings is None when the file cannot be used at all."""
    if len(data) > MAX_BYTES:
        return None, ["The file is larger than 2 MB. Keep only the ratings columns."]
    try:
        d = pd.read_excel(io.BytesIO(data), dtype=object) if filename.lower().endswith((".xlsx", ".xls")) else pd.read_csv(io.BytesIO(data), dtype=object, encoding_errors="replace")
    except Exception:
        return None, ["This file could not be read. Save it as .xlsx or .csv and try again."]
    return check(d)


def check(d, first=2):
    """(ratings, [what is wrong, by row]) of a table from a file or typed in. first: the number of its first row, as the reader counts them."""
    low = {re.sub(r"[^a-z]+", " ", str(c).lower()).strip(): c for c in d.columns}
    col = {f: next((low[n] for n in names if n in low), None) for f, names in FIELDS.items()}
    missing = [n for f, n in (("stock", "Stock"), ("rating", "Rating"), ("target", "Target"), ("date", "Date")) if col[f] is None]
    if missing:
        return None, [f"Column not found: {', '.join(missing)}. The file has {', '.join(map(str, d.columns[:12]))}."]
    if len(d) > MAX_ROWS:
        return None, [f"The file has {IN(len(d)):,} rows. The most this page takes is {IN(MAX_ROWS):,}."]
    name, find, plain = _book()
    rows, bad = [], []
    for n, r in enumerate(d.to_dict("records"), first):
        get = lambda f: None if col[f] is None or pd.isna(r[col[f]]) else str(r[col[f]]).strip()
        if not any(get(f) for f in FIELDS):
            continue
        said, why = get("stock"), []
        bb = find.get(plain(said)) if said else None
        rating = SAYS.get(re.sub(r"[^a-z]+", " ", (get("rating") or "").lower()).strip())
        tp = pd.to_numeric(re.sub(r"[₹,\s]|^Rs\.?", "", get("target") or ""), errors="coerce")
        raw = get("date") or ""
        day = pd.to_datetime(raw, errors="coerce", dayfirst=not re.match(r"\d{4}-", raw))
        if not bb:
            why.append(f"stock “{said}” is not known" if said else "no stock")
        if not rating:
            why.append(f"rating “{get('rating') or ''}” is not Buy, Accumulate, Hold, Reduce or Sell")
        if not tp > 0:
            why.append("the target is not a price")
        if pd.isna(day):
            why.append("the date is not a date")
        elif day > pd.Timestamp.now() + pd.Timedelta(days=1):
            why.append("the date is in the future")
        if why:
            bad.append(f"Row {n}: {'; '.join(why)}.")
            continue
        link = get("link") or ""
        rows.append({"ticker": bb, "company": name.get(bb, said), "rating": rating, "tp": float(tp), "rated_on": f"{day:%Y-%m-%d}", "analyst": get("analyst") or "",
                     "link": link if re.match(r"https?://", link) else ""})
    if not rows:
        return None, bad or ["There are no ratings in it."]
    out = pd.DataFrame(rows).sort_values("rated_on", kind="stable")
    twice = int(out["ticker"].duplicated(keep="last").sum())
    if twice:
        bad.append(f"{twice} stocks appear more than once: the newest row of each is used.")
    return out.drop_duplicates("ticker", keep="last").reset_index(drop=True), bad


def estimates(out):
    """Fills what the ratings lack from the research side: the stock's sector, and P/E from the analysts' average profit per share. What the ratings already carry stays."""
    import engine as E
    m, code = MK.read(), MK.codes()
    put = lambda c, v: out.__setitem__(c, pd.to_numeric(out[c], errors="coerce").fillna(v) if c in out else v)
    sector = out["ticker"].map(m.get("sectors", {}))
    out["rated_sector"] = out["rated_sector"].fillna(sector) if "rated_sector" in out else sector
    e = pd.DataFrame([(m.get("consensus", {}).get(code.get(t), {}).get("eps") or [None] * 3) for t in out["ticker"]], index=out.index, columns=[0, 1, 2], dtype=float)
    for n, y, pe in zip(e, (E.FY_TRAILING, E.FY_CURRENT, E.FY_FORWARD), ("pe_trailing", "pe_current", "pe_forward")):
        put(f"eps_{y}", e[n])
        put(f"pe_{y}", (out["cmp"].astype(float) / e[n]).where(e[n] > 0))                # a loss has no P/E
        put(pe, out[f"pe_{y}"])
    put("eps_cagr", (((e[2] / e[0]) ** .5 - 1) * 100).where((e[0] > 0) & (e[2] > 0)))
    return out


def coverage():
    """The ratings in use, with today's price, the upside, the sector and the P/E beside each."""
    import engine as E
    s = source()
    out = (ss["rt_mine"] if s == MINE else street()).copy()
    out["cmp"] = float("nan")
    word = out["rating"].astype(str).str.upper()
    out["is_positive"] = word.isin(E.POSITIVE_RATINGS)
    out["rating_rank"] = word.map({w.upper(): k for k, w in enumerate(SCALE)}).fillna(99).astype(int)
    out = estimates(MK.price(out))
    return out.reindex(columns=[*E.COVERAGE_COLS, *(c for c in out.columns if c not in E.COVERAGE_COLS)])


def about():
    """One plain line: whose ratings these are."""
    s = source()
    if s == MINE:
        m = ss["rt_mine"]
        bad = len(ss.get("rt_bad") or [])
        return f"Your own ratings, {len(m)} {'stock' if len(m) == 1 else 'stocks'}. Only you can see them, and they are gone when you close this tab." + (f" {bad} {'note' if bad == 1 else 'notes'} on your file under Change my ratings." if bad else "")
    m = MK.read()
    c = m.get("consensus", {})
    day = max((x["on"] for x in c.values()), default=None)
    if not day:
        return "No consensus is on file."
    old = sum(x["on"] < day for x in c.values())
    return (f"Broker views as of {pd.Timestamp(day).day} {pd.Timestamp(day):%b %Y}. Street consensus, the average of all brokers, for {len(c)} stocks, from Yahoo Finance. Not checked against the brokers' reports."
            + (f" For {old} of them Yahoo had nothing newer, and the last reading stands with its own date." if old else ""))


# ── on the page ──────────────────────────────────────────────────────────────
def _switch(k):
    if ss.get(k):
        ss["rt_src"] = ss[k]


def use(data, filename):
    """Take the reader's file into this session, in place of what they had. Returns what is wrong with it."""
    got, bad = parse(data, filename)
    if got is not None:
        keep(got)
    return got is not None, bad


def forget():
    for k in ("rt_mine", "_rt_box", "rt_bad"):
        ss.pop(k, None)
    ss["rt_src"] = STREET


def keep(new, add=False, newest=False):
    """Make these the reader's ratings. add: beside the ones they have; for a stock in both, the newer date wins, or with newest=True the one just given."""
    old = ss.get("rt_mine")
    if add and old is not None:
        new = pd.concat([old, new], ignore_index=True)
        new = (new if newest else new.sort_values("rated_on", kind="stable")).drop_duplicates("ticker", keep="last").reset_index(drop=True)
    ss.pop("_rt_box", None)
    ss.update(rt_mine=new, rt_no=ss.get("rt_no", 0) + 1, rt_src=MINE)


def upload():
    st.markdown("Excel or CSV with the columns **Stock** (name or NSE symbol), **Rating** (Buy, Accumulate, Hold, Reduce or Sell), **Target** and **Date**. "
                "**Analyst** and **Report link** are optional.")
    f = st.file_uploader("Your ratings", type=["xlsx", "csv"], key="rt_file", max_upload_size=2)
    st.download_button("Download a sample file", SAMPLE, "sample_ratings.csv", "text/csv", key="rt_sample")
    if f and ss.get("rt_seen") != f.file_id:
        ss["rt_seen"] = f.file_id
        got, ss["rt_bad"] = parse(f.getvalue(), f.name)
        if got is not None:
            keep(got, add=True)
            ss["rt_done"] = f"{len(got)} {'stock' if len(got) == 1 else 'stocks'} read from {f.name}."
    if f and ss.get("rt_done"):
        st.success(ss["rt_done"] + " Close this window to see your ratings on every page.")
    for b in (ss.get("rt_bad") or [])[:20]:
        st.warning(b)
    if len(ss.get("rt_bad") or []) > 20:
        st.caption(f"And {len(ss['rt_bad']) - 20} more rows with a problem.")


@functools.lru_cache(maxsize=1)
def _labels():
    """{what the search box shows: BB code}"""
    n = _names().sort_values("company", key=lambda s: s.str.lower())
    return {f"{c} ({s})": bb for c, s, bb in zip(n["company"], n["symbol"], n["BB code"]) if isinstance(c, str) and s not in ("nan", "")}


def _add_one():
    """Add what is in the form. What is not complete stays in the form."""
    day = ss.get("rt_f_day")
    new, bad = check(pd.DataFrame([{"Stock": _labels().get(ss.get("rt_f_stock")), "Rating": ss.get("rt_f_rating"), "Target": ss.get("rt_f_target"), "Date": f"{day:%Y-%m-%d}" if day else None,
                                    "Analyst": ss.get("rt_f_who"), "Link": ss.get("rt_f_link")}]), first=1)
    if new is None:
        ss["rt_said"] = False, "Not added: " + bad[0].split(": ", 1)[-1]
        return
    keep(new, add=True, newest=True)
    ss["rt_said"] = True, f"{new['company'][0]} is on your list."
    for k in ("rt_f_stock", "rt_f_rating", "rt_f_target"):
        ss[k] = None
    ss["rt_f_who"] = ss["rt_f_link"] = ""


def typed():
    """One rating at a time in a form, and the reader's ratings below it as a table they can change."""
    lab, mine = _labels(), ss.get("rt_mine")
    with st.form("rt_form"):
        a, b, c, d = st.columns([4, 2, 2, 2])
        a.selectbox("Stock", list(lab), index=None, placeholder="Type a name or symbol", key="rt_f_stock")
        b.selectbox("Rating", SCALE, index=None, placeholder="Choose", key="rt_f_rating")
        c.number_input("Target price ₹", min_value=0.0, value=None, step=1.0, format="%.2f", key="rt_f_target")
        d.date_input("Date", value="today", max_value="today", format="DD/MM/YYYY", key="rt_f_day")
        a, b = st.columns(2)
        a.text_input("Analyst (optional)", key="rt_f_who")
        b.text_input("Report link (optional)", key="rt_f_link")
        st.form_submit_button("Add this stock", type="primary", on_click=_add_one)
    ok, said = ss.get("rt_said") or (True, "")
    if said:
        (st.success if ok else st.warning)(said)
    if mine is None:
        return
    back = {bb: x for x, bb in lab.items()}
    t = pd.DataFrame({"Stock": [back.get(b, c) for b, c in zip(mine["ticker"], mine["company"])], "Rating": mine["rating"], "Target": mine["tp"].astype(float), "Date": pd.to_datetime(mine["rated_on"]),
                      "Analyst": mine["analyst"], "Report link": mine["link"]})
    lab = {**lab, **{x: b for x, b in zip(t["Stock"], mine["ticker"]) if x not in lab}}
    st.markdown("**On your list.** Double click a cell to change it. To remove a stock, tick its line and press the bin. Then save.")
    got = st.data_editor(t, num_rows="dynamic", hide_index=True, width="stretch", key=f"rt_type_{ss.get('rt_no', 0)}", height=min(380, 76 + 35 * len(t)),
                         column_config={"Stock": st.column_config.SelectboxColumn(options=list(lab), width="large"), "Rating": st.column_config.SelectboxColumn(options=list(SCALE)),
                                        "Target": st.column_config.NumberColumn("Target ₹", min_value=0.0, format="%,.2f"), "Date": st.column_config.DateColumn(format="D MMM YYYY"),
                                        "Report link": st.column_config.LinkColumn()})
    if st.button("Save changes", key="rt_save"):
        d = got.assign(Date=got["Date"].map(lambda x: f"{x:%Y-%m-%d}" if pd.notna(x) else None), Stock=got["Stock"].map(lambda x: lab.get(x, x)))
        d = d[d["Stock"].notna() | d["Rating"].notna() | d["Target"].notna()]                            # a line with only today's date in it is empty
        if d.empty:
            forget()
            st.rerun()
        new, bad = check(d, first=1)
        wrong = [b for b in bad if b.startswith("Row ")]
        if wrong or new is None:
            for b in wrong or bad:
                st.warning(b)
            st.caption("Nothing is saved until every line is complete.")
        else:
            keep(new)
            st.rerun()


@st.dialog("Your own ratings", width="large", on_dismiss="rerun")
def add():
    st.markdown("They stay in this browser tab. Nothing is saved, nobody else sees them, and they are gone when you close it.")
    a, b = st.tabs(["Type them in", "Upload a file"])
    with a:
        typed()
    with b:
        upload()
    if ss.get("rt_mine") is not None and st.button("Remove all my ratings", key="rt_drop", on_click=forget):
        st.rerun()


def bar(k):
    """The switch in the header of every page, with the source in words beside it."""
    with st.container(key=f"rt_bar_{k}", horizontal=True, vertical_alignment="center", gap="small"):
        now = source()
        if ss.get("rt_mine") is not None:
            ss[f"rt_pick_{k}"] = now
            st.segmented_control("Ratings from", [STREET, MINE], key=f"rt_pick_{k}", on_change=_switch, args=(f"rt_pick_{k}",), label_visibility="collapsed")
        opened = st.button("Add your own ratings" if ss.get("rt_mine") is None else "Change my ratings", key=f"rt_add_{k}")
        st.markdown(f'<p class="mu rt-say">{about()}</p>', unsafe_allow_html=True)
    if opened:
        ss["rt_bad"], ss["rt_done"], ss["rt_said"] = [], "", None
        add()
        st.stop()                                       # the page is drawn when the window closes: until a run ends, nothing done in the window is read


def table():
    """Every rating in use, in one table."""
    import engine as E
    s, t = source(), E.load_coverage()
    word = {STREET: "Street consensus", MINE: "Your ratings"}[s]
    r = t["rating"].astype(str).str.title()
    st.markdown(f'<div class="lp-sec"><h3>{word}</h3><span class="m">one row per company · press a heading to sort</span></div>', unsafe_allow_html=True)
    if t.empty:
        return st.info("No ratings are loaded. Use the button above to add your own.")
    import who
    n, old = r.value_counts(), (pd.to_datetime(t["rated_on"], errors="coerce").max() if "rated_on" in t else pd.NaT)
    rated = int(r.isin(["Buy", "Accumulate", "Hold", "Reduce", "Sell"]).sum())
    who.lead(f"{rated} companies are rated: {n.get('Buy', 0) + n.get('Accumulate', 0)} to buy, {n.get('Hold', 0)} to hold and {n.get('Sell', 0) + n.get('Reduce', 0)} to sell." + (f" {len(t) - rated} more have a target and no rating." if len(t) > rated else "") + (f" Read {old.day} {old:%b %Y}." if pd.notna(old) else ""))
    pick = st.pills("Show", ["Buy", "Accumulate", "Hold", "Reduce", "Sell", MK.STALE], selection_mode="multi", key="rt_show", label_visibility="collapsed")
    t = t.assign(newest=pd.to_datetime(t["newest"], errors="coerce") if "newest" in t else pd.NaT, rated_on=pd.to_datetime(t["rated_on"], errors="coerce") if "rated_on" in t else pd.NaT, rating=r, note=[". ".join(x for x in (b if b.startswith("Thin") else "", n) if x) for b, n in zip(count(t), MK.notes(t.assign(rating=r)))],
                 few=[thin(n) for n in t["brokers"]] if "brokers" in t else False)
    if pick:
        t = t[t["rating"].isin(pick) | (t["note"].str.contains(MK.STALE, regex=False) & (MK.STALE in pick))]
    cols = {"company": "Company", "ticker": "BB code", "rated_sector": "Sector", "rating": "Rating", "brokers": "Brokers", "buys": "Buy", "holds": "Hold", "sells": "Sell", "cmp": "CMP", "cmp_date": "Price date", "tp": "Target",
            "tp_median": "Median target", "tp_high": "Highest", "tp_low": "Lowest", "upside": "Upside", "rated_on": "As of", "newest": "Newest broker call", "analyst": "Analyst", "link": "Report", "note": "Note"}
    cols = {k: v for k, v in cols.items() if k in t and (t[k].notna() & (t[k].astype(str) != "")).any()}
    rs = st.column_config.NumberColumn(format="₹%,.0f")
    rupee.dataframe(t.sort_values(["few", "upside"], ascending=[True, False])[list(cols)].rename(columns=cols), hide_index=True, width="stretch", height=min(520, 38 + 35 * max(len(t), 1)), key="rt_table",
                 first=["Company", "Sector", "Rating", "Upside", "CMP", "Target", "Brokers", "As of", "Note"],
                 column_config={**{c: rs for c in ("CMP", "Target", "Median target", "Highest", "Lowest")},
                                "Upside": st.column_config.NumberColumn(format="%+.0f%%"), "As of": st.column_config.DateColumn(format="D MMM YYYY"), "Newest broker call": st.column_config.DateColumn(format="D MMM YYYY"), "Report": st.column_config.LinkColumn(display_text="Open")})
    st.markdown(f'<p class="mu wh-n">{MK.said()}' + ("The rating is Buy or Sell when more than half of the analysts say so, and Hold otherwise. The target is their average. " + f"Stocks with fewer than {MIN} brokers come last, are marked Thin coverage and make no call." if s == STREET else "") + "</p>", unsafe_allow_html=True)


def brokers(bb, name):
    """What each named brokerage last said about one stock: the research side reads it from public headlines."""
    v = named(bb) if source() == STREET else []
    if not v:
        return
    i = MK.codes().get(bb)
    now = (MK.read()["close"].get(i) or [None])[0]
    now = now and now / MK.read().get("cut", {}).get(i, 1)                     # targets set before a split are on the old share count
    st.markdown(f'<div class="lp-sec"><h3>What each broker last said on {name}</h3><span class="m">read from public headlines of the last year, not checked against the reports</span></div>', unsafe_allow_html=True)
    rupee.dataframe(pd.DataFrame([{"Broker": x["broker"], "Rating": x["rating"] or "", "Target": x["target"], "Upside": (x["target"] / now - 1) * 100 if x["target"] and now else None, "Date": pd.Timestamp(x["on"]),
                                "Headline": x["url"]} for x in v]), hide_index=True, width="stretch", key="rt_named",
                 column_config={"Target": st.column_config.NumberColumn(format="₹%,.0f"), "Upside": st.column_config.NumberColumn(format="%+.0f%%"), "Date": st.column_config.DateColumn(format="D MMM YYYY"),
                                "Headline": st.column_config.LinkColumn(display_text="Read")})


def footer():
    st.markdown('<p class="mu rt-foot">Research only, not investment advice.</p>', unsafe_allow_html=True)
