"""Whose ratings Sales works from: the analysts' consensus, the reader's own file, or the desk's sheet when this copy has one.

Every page asks engine.load_coverage(), which asks coverage() here. The reader's own file lives in their browser session only: never on disk, never in a cache
another visitor shares (see cached)."""
from __future__ import annotations

import functools
import hashlib
import inspect
import io
import os
import pickle
import re

import pandas as pd
import streamlit as st

import market as MK

ss = st.session_state
STREET, MINE, SHEET = "Consensus", "My ratings", "Desk sheet"
KEEP = ("rt_src", "rt_mine", "rt_no", "rt_bad")                       # editor.KEEP: a switch of fund house must not lose them
SCALE = ("Buy", "Accumulate", "Hold", "Reduce", "Sell")
SAYS = {"strong buy": "Buy", "add": "Accumulate", "outperform": "Buy", "overweight": "Buy", "neutral": "Hold", "equal weight": "Hold", "market perform": "Hold", "underperform": "Sell",
        "underweight": "Sell", "strong sell": "Sell", **{s.lower(): s for s in SCALE}}
FIELDS = {"stock": ("stock", "stock name", "company", "company name", "name", "symbol", "nse symbol", "ticker"), "rating": ("rating", "call", "recommendation"),
          "target": ("target", "target price", "tp", "price target"), "date": ("date", "rating date", "as of"), "analyst": ("analyst", "analyst name"),
          "link": ("link", "report link", "report", "url")}
SAMPLE = "Stock,Rating,Target,Date,Analyst,Report link\nRELIANCE,Buy,1450,2026-12-15,,\nInfosys,Hold,1150,2026-12-10,,\nTCS,Reduce,2300,2026-12-05,,\n"
MAX_BYTES, MAX_ROWS = 2_000_000, 5000


def sheet_there():
    import engine as E
    return os.path.exists(E.COVERAGE_PATH)


def options():
    return [STREET, MINE] + ([SHEET] if sheet_there() else [])


def source():
    try:
        s = ss.get("rt_src", STREET)
    except Exception:                                       # no session: a background thread or a script
        s = STREET
    return STREET if s == MINE and ss.get("rt_mine") is None or s not in options() else s


def key():
    """Changes whenever the ratings in use change."""
    import engine as E
    s = source()
    return (s, ss.get("rt_no", 0) if s == MINE else 0, os.path.getmtime(E.COVERAGE_PATH) if sheet_there() else 0, MK.stamp())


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
                         "sells": s["sell"], "tp_median": s["median"], "tp_high": s["high"], "tp_low": s["low"], "rated_on": s["on"], "named": len(v)})
    return pd.DataFrame(rows, columns=["ticker", "company", "rating", "tp", "brokers", "buys", "holds", "sells", "tp_median", "tp_high", "tp_low", "rated_on", "named"])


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
    low = {re.sub(r"[^a-z]+", " ", str(c).lower()).strip(): c for c in d.columns}
    col = {f: next((low[n] for n in names if n in low), None) for f, names in FIELDS.items()}
    missing = [n for f, n in (("stock", "Stock"), ("rating", "Rating"), ("target", "Target"), ("date", "Date")) if col[f] is None]
    if missing:
        return None, [f"Column not found: {', '.join(missing)}. The file has {', '.join(map(str, d.columns[:12]))}."]
    if len(d) > MAX_ROWS:
        return None, [f"The file has {len(d):,} rows. The most this page takes is {MAX_ROWS:,}."]
    name, find, plain = _book()
    rows, bad = [], []
    for n, r in enumerate(d.to_dict("records"), 2):         # row 1 is the header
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
        return None, bad or ["The file has no ratings in it."]
    out = pd.DataFrame(rows).sort_values("rated_on", kind="stable")
    twice = int(out["ticker"].duplicated(keep="last").sum())
    if twice:
        bad.append(f"{twice} stocks appear more than once: the newest row of each is used.")
    return out.drop_duplicates("ticker", keep="last").reset_index(drop=True), bad


def estimates(out):
    """Fills what the ratings lack from the research side: the stock's sector, and P/E from the analysts' average profit per share. What the desk sheet has stays."""
    import engine as E
    m, code = MK.read(), MK.codes()
    put = lambda c, v: out.__setitem__(c, pd.to_numeric(out[c], errors="coerce").fillna(v) if c in out else v)
    sector = out["ticker"].map(m.get("sectors", {}))
    out["pl_sector"] = out["pl_sector"].fillna(sector) if "pl_sector" in out else sector
    e = pd.DataFrame([(m.get("consensus", {}).get(code.get(t), {}).get("eps") or [None] * 3) for t in out["ticker"]], index=out.index, columns=[0, 1, 2], dtype=float)
    for n, y, pe in zip(e, (E.FY_TRAILING, E.FY_CURRENT, E.FY_FORWARD), ("pe_trailing", "pe_current", "pe_forward")):
        put(f"eps_{y}", e[n])
        put(f"pe_{y}", (out["cmp"].astype(float) / e[n]).where(e[n] > 0))                # a loss has no P/E
        put(pe, out[f"pe_{y}"])
    put("eps_cagr", (((e[2] / e[0]) ** .5 - 1) * 100).where((e[0] > 0) & (e[2] > 0)))
    return out


def coverage():
    """The ratings in use, in the desk sheet's shape. Valuations still come from the sheet where this copy has one."""
    import engine as E
    s = source()
    base = E.read_sheet()
    if s == SHEET:
        return MK.price(base)
    mine = (ss["rt_mine"] if s == MINE else street()).copy()
    rest = base.drop(columns=["company", "rating", "tp", "cmp", "upside", "rating_rank", "is_positive"], errors="ignore").drop_duplicates("ticker")
    out = mine.merge(rest, on="ticker", how="left")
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
        return f"Your own file: {len(m)} stocks. Only you can see it, and it is gone when you close this tab." + (f" {bad} {'note' if bad == 1 else 'notes'} on the file under Change my file." if bad else "")
    if s == SHEET:
        return "The desk's own ratings sheet."
    m = MK.read()
    c = m.get("consensus", {})
    day = max((x["on"] for x in c.values()), default=None)
    return f"Analyst consensus for {len(c)} stocks, read {pd.Timestamp(day).day} {pd.Timestamp(day):%b %Y} from Yahoo Finance. Not checked against the brokers' reports." if day else "No consensus is on file."


# ── on the page ──────────────────────────────────────────────────────────────
def _switch(k):
    if ss.get(k):
        ss["rt_src"] = ss[k]


def use(data, filename):
    """Take the reader's file into this session. Returns what is wrong with it."""
    got, bad = parse(data, filename)
    if got is not None:
        ss["rt_mine"], ss["rt_no"], ss["rt_src"] = got, ss.get("rt_no", 0) + 1, MINE
        ss.pop("_rt_box", None)
    return got is not None, bad


def forget():
    for k in ("rt_mine", "_rt_box", "rt_bad"):
        ss.pop(k, None)
    ss["rt_src"] = STREET


def upload(k):
    st.markdown("Excel or CSV with the columns **Stock** (name or NSE symbol), **Rating** (Buy, Accumulate, Hold, Reduce or Sell), **Target** and **Date**. "
                "**Analyst** and **Report link** are optional. The file stays in your browser session. It is not saved, and nobody else sees it.")
    f = st.file_uploader("Your ratings", type=["xlsx", "csv"], key=f"rt_file_{k}", max_upload_size=2)
    left, right = st.columns(2)
    left.download_button("Download a sample file", SAMPLE, "sample_ratings.csv", "text/csv", key=f"rt_sample_{k}", width="stretch")
    if ss.get("rt_mine") is not None:
        right.button("Remove my ratings", on_click=forget, key=f"rt_drop_{k}", width="stretch")
    if f and ss.get(f"rt_seen_{k}") != f.file_id:
        ss[f"rt_seen_{k}"] = f.file_id
        ok, ss["rt_bad"] = use(f.getvalue(), f.name)
        if ok:
            st.rerun()
    for b in (ss.get("rt_bad") or [])[:20]:
        st.warning(b)
    if len(ss.get("rt_bad") or []) > 20:
        st.caption(f"And {len(ss['rt_bad']) - 20} more rows with a problem.")


def bar(k):
    """The switch in the header of every page, with the source in words beside it."""
    with st.container(key=f"rt_bar_{k}", horizontal=True, vertical_alignment="center", gap="small"):
        now, there = source(), [o for o in options() if o != MINE or ss.get("rt_mine") is not None]
        if len(there) > 1:
            ss[f"rt_pick_{k}"] = now
            st.segmented_control("Ratings from", there, key=f"rt_pick_{k}", on_change=_switch, args=(f"rt_pick_{k}",), label_visibility="collapsed")
        with st.popover("Use your own ratings" if ss.get("rt_mine") is None else "Change my file"):
            upload(k)
        st.markdown(f'<p class="mu rt-say">Ratings: {about()}</p>', unsafe_allow_html=True)


def start():
    """The first thing on the front page of Sales: whose ratings to work from. One line once a choice is made."""
    if ss.get("rt_src"):
        return bar("home")
    with st.container(key="rt_start", border=True):
        st.markdown("**Whose ratings do you want to work from?** Who to call, Result season, Ask and the Ratings desk all follow this choice. You can switch at any time.")
        a, b = st.columns(2, gap="medium")
        with a:
            with st.expander("Use your own ratings", expanded=False):
                upload("start")
        with b:
            st.button("Use the analyst consensus", key="rt_go", type="primary", width="stretch", on_click=lambda: ss.__setitem__("rt_src", STREET))
            st.caption(about())


def table():
    """Every rating in use, in one table."""
    import engine as E
    s, t = source(), E.load_coverage()
    word = {STREET: "Analyst consensus", MINE: "Your ratings", SHEET: "Desk sheet"}[s]
    r = t["rating"].astype(str).str.title()
    st.markdown(f'<div class="lp-sec"><h3>{word}</h3><span class="m">{about()}</span></div>', unsafe_allow_html=True)
    if t.empty:
        return st.info("No ratings are loaded. Use the button above to add your own file.")
    pick = st.pills("Show", ["Buy", "Accumulate", "Hold", "Reduce", "Sell", MK.STALE], selection_mode="multi", key="rt_show", label_visibility="collapsed")
    t = t.assign(rated_on=pd.to_datetime(t["rated_on"], errors="coerce") if "rated_on" in t else pd.NaT, rating=r, note=MK.notes(t.assign(rating=r)))
    if pick:
        t = t[t["rating"].isin(pick) | (t["note"].isin(pick))]
    cols = {"company": "Company", "ticker": "BB code", "rating": "Rating", "brokers": "Brokers", "buys": "Buy", "holds": "Hold", "sells": "Sell", "cmp": "CMP", "cmp_date": "Price date", "tp": "Target",
            "tp_median": "Median target", "tp_high": "Highest", "tp_low": "Lowest", "upside": "Upside", "rated_on": "As of", "analyst": "Analyst", "link": "Report", "note": "Note"}
    cols = {k: v for k, v in cols.items() if k in t and (t[k].notna() & (t[k].astype(str) != "")).any()}
    rs = st.column_config.NumberColumn(format="₹%,.0f")
    st.dataframe(t.sort_values("upside", ascending=False)[list(cols)].rename(columns=cols), hide_index=True, width="stretch", height=min(520, 38 + 35 * max(len(t), 1)), key="rt_table",
                 column_config={"Company": st.column_config.Column(pinned=True), **{c: rs for c in ("CMP", "Target", "Median target", "Highest", "Lowest")},
                                "Upside": st.column_config.NumberColumn(format="%+.0f%%"), "As of": st.column_config.DateColumn(format="D MMM YYYY"), "Report": st.column_config.LinkColumn(display_text="Open")})
    st.markdown(f'<p class="mu wh-n">{MK.said()}' + ("The rating is Buy or Sell when more than half of the analysts say so, and Hold otherwise. The target is their average." if s == STREET else "") + "</p>", unsafe_allow_html=True)


def brokers(bb, name):
    """What each named brokerage last said about one stock: the research side reads it from public headlines."""
    v = named(bb) if source() == STREET else []
    if not v:
        return
    now = (MK.read()["close"].get(MK.codes().get(bb)) or [None])[0]
    st.markdown(f'<div class="lp-sec"><h3>What each broker last said on {name}</h3><span class="m">read from public headlines of the last year, not checked against the reports</span></div>', unsafe_allow_html=True)
    st.dataframe(pd.DataFrame([{"Broker": x["broker"], "Rating": x["rating"] or "", "Target": x["target"], "Upside": (x["target"] / now - 1) * 100 if x["target"] and now else None, "Date": pd.Timestamp(x["on"]),
                                "Headline": x["url"]} for x in v]), hide_index=True, width="stretch", key="rt_named",
                 column_config={"Target": st.column_config.NumberColumn(format="₹%,.0f"), "Upside": st.column_config.NumberColumn(format="%+.0f%%"), "Date": st.column_config.DateColumn(format="D MMM YYYY"),
                                "Headline": st.column_config.LinkColumn(display_text="Read")})


def footer():
    st.markdown('<p class="mu rt-foot">Research only, not investment advice.</p>', unsafe_allow_html=True)
