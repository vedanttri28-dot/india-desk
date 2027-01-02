"""The home page: every fund house, and what they are doing together.

Views, on a bar that stays on screen: the fund houses (with a stock or sector lookup across all of them), who to call, managers
and funds against their benchmarks, what changed last month, the live market board with macro news, and the ratings desk.
Every live call goes through webdata, which never raises; a failed feed shows a dash, never a crash.
"""
from __future__ import annotations

import functools
import io
import os
import re

import pandas as pd
import streamlit as st

import desk as DK
import editor as ED
import market as MK
import provider_ctx as PC
import ratings as RT
import webdata as W

ss = st.session_state
ACCENT = {"icici": ("#C297BC", "#7FAAD0", "#C297BC"), "sbi": ("#7FAAD0", "#C297BC", "#7FAAD0"),
          "invesco": ("#7FAAD0", "#A79DD9", "#A79DD9")}
TAG = {"icici": "ICICI Prudential Life · insurer", "sbi": "SBI Life Insurance · insurer",
       "invesco": "Invesco Mutual Fund · AMC"}
WHAT = {"icici": "Equity ULIP funds", "sbi": "Equity ULIP funds", "invesco": "Equity schemes"}
from providers.amc_registry import AMCS as _AMCS  # noqa: E402  AMCs onboarded through the standard adapter
import rupee
from rupee import IN
for _id, _c in _AMCS.items():
    ACCENT.setdefault(_id, (_c["accent"][0], _c["accent"][1], _c["accent"][1]))
    TAG.setdefault(_id, f"{_c['house']} · {_c.get('kind', 'AMC')}")
    WHAT.setdefault(_id, "Equity schemes")


def html(s):
    st.markdown(s, unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
@functools.lru_cache(maxsize=128)   # keyed on the file mtime: a rebuilt house is re-read, a rerun is not
def house_stats(key, mtime):
    """Equity funds, managers, months and AUM for one house, read from its own files. Nothing estimated."""
    info = PC.PROVIDERS[key]
    out = dict(funds=None, managers=None, months=None, first=None, last=None, aum_cr=None, aum_month=None)
    try:
        df = DK.fund_lines(info["data"])
        df = df[df["Date"] != "Date"]
        df["Fund"], df["FM"] = df["Fund"].str.strip(), df["FM"].str.strip()
        df = df[(df["Fund"] != df["FM"]) & df["Fund"].notna()]   # index rows carry FM == Fund
        import aliases
        df["FM"] = aliases.canon_fm(df["FM"])
        from engine import FUND_SPELLINGS
        df["Fund"] = df["Fund"].replace(FUND_SPELLINGS)
        d = pd.to_datetime(df["Date"], format="mixed", dayfirst=True, errors="coerce")
        # as the app counts them: each fund's latest manager line, a co-managed pair being one desk
        mgr = set(df.assign(d=d).sort_values("d").drop_duplicates("Fund", keep="last")["FM"].dropna())
        mgr = {m for m in mgr if not m.endswith(" · manager not parsed")}   # a fund whose managers are not read yet
        out.update(funds=df["Fund"].nunique(), managers=len(mgr) or None, months=d.dt.to_period("M").nunique(),
                   first=d.min(), last=d.max())
    except Exception:
        pass
    try:
        fs = pd.read_csv(info["factsheet"])
        held = set(df["Fund"].unique()) if out["funds"] else set(fs["Fund"])
        m = pd.to_datetime(fs["Month"], format="%b %Y", errors="coerce")
        last = fs[(m == m.max()) & fs["Fund"].isin(held)]
        size = pd.to_numeric(last["AUM_mn"], errors="coerce").sum(min_count=1)                  # a house that prints weights only has no size, not a size of 0
        out.update(aum_cr=float(size) / 10 if size == size and size > 0 else None, aum_month=m.max())
    except Exception:
        pass
    return out


def by_size():
    """Every house, biggest equity book first (the AUM on each card, latest month); those that publish no rupee values come last."""
    st_ = {k: house_stats(k, _mtime(k)) for k in PC.PROVIDERS}
    return sorted(PC.PROVIDERS, key=lambda k: (-(st_[k]["aum_cr"] or 0), -(st_[k]["funds"] or 0)))


def _mtime(key):
    try:
        return os.path.getmtime(PC.PROVIDERS[key]["data"])
    except OSError:
        return 0


def _open(key):
    ss["provider"] = key
    st.query_params.clear()
    st.query_params["provider"] = key


def _fmt(lab, q):
    p = q["price"]
    if lab == "US 10Y":
        return f"{p:.2f}%"
    if lab == "USD/INR":
        return f"₹{p:.2f}"
    if lab in ("BRENT", "GOLD", "SILVER"):
        return f"${IN(p):,.2f}"
    return f"{IN(p):,.0f}" if p >= 1000 else f"{IN(p):,.2f}"


CSS = """<style>
.stApp:has([data-stale="false"] .lp-top) div[data-testid="stMainBlockContainer"] { padding-top: 0; max-width: 1400px; }
.lp-top { display:none; }
.wh-n { font-size:13px; margin:6px 0 0; }
.wh { grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); margin-top:14px; }
.lp-h { margin:26px 0 6px; }
.lp-lead { color:var(--ink); font-size:1.18rem; font-weight:560; line-height:1.45; max-width:72ch; margin:0 0 4px; text-wrap:pretty; }
.lp-s { color:var(--dim); font-size:.92rem; line-height:1.5; max-width:78ch; margin:0 0 20px; }
.lp-clock { font-size:.82rem; color:var(--dim); font-variant-numeric:tabular-nums; white-space:nowrap; }
/* one house: a name, what kind it is, whether its newest month is in, and four figures */
.hc { border:1px solid var(--hair); border-radius:8px; background:var(--card); padding:16px 18px 14px; }
.hc .hd { display:flex; align-items:baseline; justify-content:space-between; gap:10px; }
.hc .hn { font-size:1.15rem; font-weight:640; font-stretch:106%; color:var(--ink); line-height:1.25; min-width:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.hc .k, .hc .st { flex:none; font-size:.76rem; color:var(--dim); }
.hc .st { color:var(--muted); } .hc .st.late { color:var(--ink); font-weight:600; }
.hc .t { font-size:.8rem; color:var(--dim); margin:2px 0 14px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.hc .g { display:grid; grid-template-columns:1fr 1fr; gap:10px 18px; }
.hc .g > div { border-top:1px solid var(--hair); padding-top:7px; min-width:0; }
.hc .g span { display:block; font-size:.76rem; color:var(--dim); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.hc .g b { display:block; font-size:1.18rem; font-weight:620; font-variant-numeric:tabular-nums; margin-top:1px; }
.lp-sec { display:flex; align-items:baseline; gap:10px; margin:36px 0 12px; }
.lp-sec h3 { margin:0; color:var(--ink); }
.dot { width:6px; height:6px; border-radius:50%; background:var(--green); }
.dot.off { background:var(--dim); }
.ix { display:grid; grid-template-columns:repeat(5,1fr); gap:0 22px; }
.ix > div, .mc > div, .gl > div { border-top:1px solid #4A5460; padding:10px 0 12px; min-width:0; }
.ix .n, .mc .n, .gl .n { font-size:.8rem; color:var(--dim); }
.ix .p { font-size:1.5rem; font-weight:620; color:var(--ink); font-variant-numeric:tabular-nums; margin:2px 0; }
.up { color:var(--green); } .dn { color:var(--red); } .mu { color:var(--dim); }
.ix .c { font-size:13px; font-weight:600; font-variant-numeric:tabular-nums; }
.hm { display:grid; grid-template-columns:repeat(11,1fr); gap:3px; align-items:stretch; padding:0; border:0; }
.hm > div { border-radius:3px; padding:10px 8px; text-align:center; font-size:.76rem; font-weight:500; color:var(--ink); }
.hm b { display:block; font-size:14px; font-variant-numeric:tabular-nums; margin-top:2px; }
.mc { display:grid; grid-template-columns:repeat(6,1fr); gap:0 20px; }
.mc .p, .gl .p { font-size:1.12rem; font-weight:620; color:var(--ink); font-variant-numeric:tabular-nums; }
.gl { display:grid; grid-template-columns:repeat(7,1fr); gap:0 18px; }
.nw a { display:block; text-decoration:none; color:var(--ink) !important; padding:11px 2px; border-bottom:1px solid var(--hair); font-size:14.5px; line-height:1.4; }
.nw a:hover { background:var(--card); }
.nw .tg { display:inline-block; font-size:.74rem; font-weight:500; padding:1px 7px; border-radius:4px; background:var(--raised); color:var(--muted); margin-right:8px; }
.nw .tg.mj { color:var(--red); }
.nw .w { font-size:12px; color:var(--dim); margin-left:6px; }
@media (max-width: 900px) { .ix { grid-template-columns:repeat(2,1fr); } .hm { grid-template-columns:repeat(4,1fr); }
  .mc, .gl { grid-template-columns:repeat(3,1fr); } .mc.wh { grid-template-columns:repeat(2,minmax(0,1fr)); } }
@media (max-width: 768px) { .hc { padding:13px 15px 11px; }
  .stApp:has(.lp-top) [class*="st-key-hc_"] [data-testid="stHorizontalBlock"] { flex-wrap:nowrap !important; } .stApp:has(.lp-top) [class*="st-key-hc_"] [data-testid="stColumn"] { min-width:0 !important; flex:1 1 0 !important; }
  .lp-clock { display:none; } }
</style>"""


def _pill(key, s):
    """(word, is it behind, the full sentence). The card shows the word; the sentence is its tooltip."""
    say = _due(s["last"])
    if _AMCS.get(key, {}).get("partial"):
        return "Top holdings only", False, say
    if not say.startswith("Up to date"):
        return "New month is out", True, say
    return ("1 month only" if s["months"] == 1 else "Up to date"), False, say


def _house_card(key):
    s = house_stats(key, _mtime(key))
    name, kind = PC.PROVIDERS[key]["name"], TAG[key].rsplit("·", 1)[-1].strip()
    v = lambda x, f="{:,}": "—" if x is None else f.format(x)
    span = (f"{s['first']:%b %Y} to {s['last']:%b %Y}" if s["first"] is not None and pd.notna(s["first"]) else "no data on file")
    aum = "—" if s["aum_cr"] is None else (f"₹{IN(s['aum_cr'] / 1e5):,.2f} L cr" if s["aum_cr"] >= 1e5 else f"₹{IN(s['aum_cr']):,.0f} cr")
    if s["aum_cr"] is None and s["funds"]:                  # some insurers print weights and no rupee values: there is nothing to add up
        aum = "Top holdings only" if _AMCS.get(key, {}).get("partial") else "Weights only"
    aum_note = "no rupee values published" if s["aum_cr"] is None and s["funds"] else "fund size not in its files" if s["aum_cr"] is None else f"equity AUM, {s['aum_month']:%b %Y}" if s["aum_month"] is not None and pd.notna(s["aum_month"]) else "equity AUM"
    word, late, say = _pill(key, s)
    cells = [(aum_note[0].upper() + aum_note[1:], aum), (f"Equity {PC.PROVIDERS[key]['unit']}s", v(s["funds"])),
             ("Fund managers" if s["managers"] else "Fund managers, not read yet", v(s["managers"])), ("Month on file" if s["months"] == 1 else "Months on file", v(s["months"]))]
    with st.container(key=f"hc_{key}", gap="small"):
        html(f'<div class="hc" title="{_esc(TAG[key])}. {_esc(say)}"><div class="hd"><div class="hn">{_esc(name)}</div><div class="k">{_esc(kind[:1].upper() + kind[1:])}</div></div>'
             f'<div class="hd"><div class="t">{_esc(WHAT[key])}{", largest holdings only" if _AMCS.get(key, {}).get("partial") else ""}, {_esc(span)}</div><div class="st{" late" if late else ""}">{word}</div></div>'
             '<div class="g">' + "".join(f"<div><span>{_esc(t)}</span><b>{b}</b></div>" for t, b in cells) + "</div></div>")
        a, b = st.columns([3, 2], gap="small")
        a.button(f"Open {name}", key=f"lp_go_{key}", width="stretch", on_click=_open, args=(key,))
        with b.popover("Months, files" if ED.admin() else "Months", width="stretch"):
            month_buttons(key)
        if DK.job(key)["running"] or DK.job(key)["done"]:
            job_status(key)


def _due(last):
    """Is the newest month in? A month's portfolios are out by about the 10th of the next one."""
    if last is None or pd.isna(last):
        return "No month on file yet"
    due = (DK.now_ist().tz_localize(None) - pd.Timedelta(days=12)).to_period("M") - 1
    have = pd.Timestamp(last).to_period("M")
    return f"Up to date: {have.strftime('%b %Y')} is the latest month" if have >= due else f"{(have + 1).strftime('%b %Y')} is out and not on file yet" + (": fetch it or add the Excel" if ED.admin() else "")


def month_buttons(key):
    """Fetch, add the files yourself, export, or open the month log: the same four under every house. Only admin sees the first three (signin.USERS); each window also asks
    a visitor to sign in before anything happens (editor.door)."""
    if not ED.admin():
        if st.button("Log", key=f"dk_{key}_log", width="stretch", help="Every month on file, and when it was added"):
            month_log(key)
        return
    a, b = st.columns(2, gap="small")
    c, d = st.columns(2, gap="small")
    if a.button("Fetch months", key=f"dk_{key}_fetch", width="stretch", disabled=DK.job(key)["running"],
                help="Downloads the newest months from the house's own site and rebuilds its pages"):
        if ED.name():
            ss.pop(f"up_seen_{key}", None)
            DK.fetch(key)
        else:
            fetch_window(key)
    if b.button("Upload files", key=f"dk_{key}_add", width="stretch", help="The monthly portfolio workbook as downloaded, or the sample table filled in"):
        add_sheet(key)
    if c.button("Export Excel", key=f"dk_{key}_export", width="stretch", disabled=key not in PC.PROVIDERS, help="Any month's holdings as an Excel file"):
        export_sheet(key)
    if d.button("Log", key=f"dk_{key}_log", width="stretch", help="Every month on file, and when it was added"):
        month_log(key)


@st.dialog("Fetch months")
def fetch_window(key):
    if ED.door("fetch new months"):
        ss.pop(f"up_seen_{key}", None)
        DK.fetch(key)
        st.rerun()


def month_book(key, month=None):
    """(months on file, newest first; the workbook of one of them). Equity and hybrid funds together, as filed."""
    base = PC.PROVIDERS[key]["data"]
    got = [pd.read_csv(p, encoding="utf-8-sig", dtype=str) for p in dict.fromkeys((base, os.path.join(DK.HERE, f"{key}_hybrid.csv"))) if os.path.exists(p)]
    d = pd.concat(got, ignore_index=True).drop_duplicates()
    m = pd.to_datetime(d["Date"], format="mixed", dayfirst=True, errors="coerce").dt.to_period("M")
    months = sorted(m.dropna().unique(), reverse=True)
    if not months:
        return [], b""
    d = d[m == (month or months[0])]
    d = d.assign(Weight=pd.to_numeric(d["Weight"].str.rstrip("%"), errors="coerce"))
    d = d[["Fund", "FM", "Company", "Sector", "BB code", "Date", "Weight"]].rename(columns={"FM": "Manager", "Weight": "Weight %"})
    out = io.BytesIO()
    d.sort_values(["Fund", "Weight %"], ascending=[True, False]).to_excel(out, index=False, sheet_name="Holdings")
    return months, out.getvalue()


@st.dialog("Export Excel")
def export_sheet(key):
    st.markdown(f"**{PC.PROVIDERS[key]['name']}**")
    if not ED.door("export"):
        return
    months, book = month_book(key, ss.get(f"ex_m_{key}"))
    if not months:
        st.info("No month on file yet.")
        return
    m = st.selectbox("Month", months, key=f"ex_m_{key}", format_func=lambda p: p.strftime("%b %Y"))
    ED.download("Download Excel", book, f"{key}_{m}.xlsx", key=f"ex_dl_{key}", type="primary", width="stretch")


def _heat(pct):
    if pct is None:
        return "#212831"
    a = min(abs(pct) / 2.5, 1) * .55 + .08
    return f"rgba(116,184,150,{a:.2f})" if pct >= 0 else f"rgba(219,138,130,{a:.2f})"


def _chg(q):
    if not q:
        return '<span class="mu">—</span>'
    cls = "up" if q["chg"] >= 0 else "dn"
    return f'<span class="{cls}">{"▲" if q["chg"] >= 0 else "▼"} {q["pct"]:+.2f}%</span>'


@st.fragment(run_every="60s", parallel=True)
def market_board():
    import time
    wait = st.empty()                                     # this part loads on its own, so it says so itself
    if not st.session_state.get("mk_seen"):
        wait.markdown(f'<p class="mu">{WAIT["markets"]}</p>', unsafe_allow_html=True)
    qs, t0 = {}, time.time()
    while True:   # cold start: the first fetch of ~30 symbols takes a few seconds; wait for it, at most 8s
        try:
            qs = W.quotes(W.TAPE_SYMS) or {}   # the same fetch the app's tape uses
        except Exception:
            qs = {}
        if any(qs.values()) or time.time() - t0 > 8:
            break
        time.sleep(1)
    wait.empty()
    st.session_state["mk_seen"] = True
    ok = sum(1 for v in qs.values() if v)
    now = pd.Timestamp.now(tz="Asia/Kolkata")
    html(f'<div class="lp-sec"><span class="dot{"" if ok else " off"}"></span><h3>Markets</h3>'
         f'<span class="m">{"live from Yahoo Finance · refreshes every minute" if ok else "no quotes yet (loading, or the feed is offline) · retries every minute"}'
         f' · prices as of {now:%H:%M} IST</span></div>')
    cells = []
    for lab, sym in W.TAPE["India"]:
        q = qs.get(sym)
        cells.append(f'<div><div class="n">{lab}</div><div class="p">{_fmt(lab, q) if q else "—"}</div>'
                     f'<div class="c">{_chg(q)}</div></div>')
    n50 = qs.get(dict(W.TAPE["India"]).get("NIFTY 50") or W.TAPE["India"][0][1])
    if n50 and n50.get("pct") is not None:
        sec = sorted((qs[y]["pct"], x) for x, y in W.TAPE["Sectors"] if qs.get(y) and qs[y].get("pct") is not None)
        nice = lambda x: x if x in ("IT", "FMCG") else x.title().replace("Psu", "PSU")
        say = f"The Nifty 50 is {'up' if n50['pct'] >= 0 else 'down'} {abs(n50['pct']):.2f}% at {IN(n50['price']):,.0f}." + (f" {nice(sec[-1][1])} is the strongest sector and {nice(sec[0][1])} the weakest." if len(sec) > 3 else "")
        html(f'<p class="lp-lead" style="margin-bottom:18px">{_esc(say)}</p>')       # here and not through who.lead: this part redraws itself every minute and may only write inside itself
    html('<div class="ix">' + "".join(cells) + "</div>")

    html('<div class="lp-sec"><h3 style="font-size:17px">NSE sectors today</h3><span class="m">colour = day change</span></div>')
    hm = []
    for lab, sym in W.TAPE["Sectors"]:
        q = qs.get(sym)
        pct = q["pct"] if q else None
        hm.append(f'<div style="background:{_heat(pct)}">{lab}<b>{"—" if pct is None else f"{pct:+.2f}%"}</b></div>')
    html('<div class="hm">' + "".join(hm) + "</div>")

    html('<div class="lp-sec"><h3 style="font-size:17px">Macro</h3><span class="m">rupee, rates, crude, metals</span></div>')
    html('<div class="mc">' + "".join(
        f'<div><div class="n">{lab}</div><div class="p">{_fmt(lab, qs[sym]) if qs.get(sym) else "—"}</div>'
        f'<div class="c" style="font-size:12.5px">{_chg(qs.get(sym))}</div></div>' for lab, sym in W.TAPE["Macro"]) + "</div>")

    html('<div class="lp-sec"><h3 style="font-size:17px">Overnight</h3><span class="m">the world markets India opens into</span></div>')
    html('<div class="gl">' + "".join(
        f'<div><div class="n">{lab}</div><div class="p">{_fmt(lab, qs[sym]) if qs.get(sym) else "—"}</div>'
        f'<div class="c" style="font-size:12.5px">{_chg(qs.get(sym))}</div></div>' for lab, sym in W.TAPE["Overnight"]) + "</div>")


@st.fragment(run_every="30s", parallel=True)   # the feeds themselves refresh every 4 min; this only picks up the first fetch fast
def macro_news():
    try:
        feeds = tuple(W.load_feeds())
        items, offline = W.all_headlines(feeds)
        # themes are not on the raw headline: tag each one with the same fixed keyword rules the app uses
        items = [{**it, **W.link_headline(it["title"], {})} for it in (items or [])]
        alerts = W.macro_alerts(items, hours=18)[:12]
    except Exception:
        feeds, items, offline, alerts = (), [], [], []
    html('<div class="lp-sec"><h3>Macro headlines</h3><span class="m">last 18 hours · rates, crude, rupee, tariffs, '
         'inflation, war · tagged by fixed keyword rules, nothing judged good or bad</span></div>')
    if not items:
        html('<p class="mu" style="font-size:14px">Fetching headlines from '
             f'{len(feeds)} news sources…</p>' if feeds else '<p class="mu">No news sources configured.</p>')
        return
    if not alerts:
        html(f'<p class="mu" style="font-size:14px">{len(items)} headlines read; none about macro in the last 18 hours.</p>')
        return
    rows = []
    for it in alerts:
        ts = it.get("ts")
        when = f"{pd.Timestamp(ts).tz_convert('Asia/Kolkata'):%d %b, %H:%M}" if ts is not None else ""
        tags = "".join(f'<span class="tg{" mj" if it.get("major") else ""}">{_esc(t)}</span>' for t in it["macro"][:2])
        title = W.clean_title(it)
        rows.append(f'<a href="{it.get("link", "#")}" target="_blank" rel="noopener">{tags}{_esc(title)}'
                    f'<span class="w">{_esc(W.publisher(it))} · {when}</span></a>')
    html('<div class="nw">' + "".join(rows) + "</div>")


def _esc(s):
    return (str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


# ─────────────────────────────────────────────────────────────────────────────
#  The desk: the ratings in use, equity reports, and what was updated when. Holdings months are listed per house and never mixed.
# ─────────────────────────────────────────────────────────────────────────────
POOLED = {"Bank": "Financials", "Finance": "Financials", "Insurance": "Financials"}
DESK_CSS = """<style>
.dk-card { background:#171C23; border:1px solid rgba(236,238,240,.09); border-radius:14px; padding:14px 16px; margin-bottom:10px; }
.dk-row { display:grid; grid-template-columns: 92px 1.4fr 110px 90px 1.6fr; gap:10px; align-items:start; padding:9px 2px;
          border-bottom:1px solid rgba(236,238,240,.07); font-size:13.5px; }
.dk-row.h { font-size:.8rem; color:#98A1AA; }
.dk-r { font-weight:700; } .dk-why { font-size:12.5px; color:#BCC3CA; }
.dk-pt { font-weight:700; font-size:12.5px; }
.dk-log { font-size:13px; padding:7px 0; border-bottom:1px solid rgba(236,238,240,.07); }
.dk-log b { font-weight:600; } .dk-log .w { color:#98A1AA; font-size:12px; margin-right:8px; font-variant-numeric:tabular-nums; }
.dk-tag { display:inline-block; font-size:10.5px; font-weight:700; padding:1px 7px; border-radius:999px; margin-right:6px; }
.dk-tag { background:#212831; color:#BCC3CA; }
.dk-st { min-height:42px; font-size:12.5px; line-height:1.35; padding:5px 9px; border-radius:8px; margin-bottom:8px;
         display:flex; align-items:center; box-sizing:border-box; }
@media (max-width: 768px) { .dk-row { grid-template-columns: 44px 1fr 92px; } .dk-row > :nth-child(n+4) { grid-column: 2 / -1; } .dk-row.h > :nth-child(n+4) { display:none; } .dk-st { display:block !important; } }
.dk-st.ok { background:#171C23; color:#74B896; }
.dk-st.warn { background:#171C23; color:#BCC3CA; }
.dk-tag.desk { background:#212831; color:#BCC3CA; }
.dk-warn { background:#171C23; border:1px solid #2B333D; color:#BCC3CA; border-radius:12px; padding:10px 14px; font-size:13.5px; margin:6px 0; }
</style>"""


@RT.cached()
def company_book(mt_i, mt_s):
    """{company: (bb, sector)} from both houses' holdings, plus ratings names no fund holds."""
    out = {}
    for key in PC.PROVIDERS:
        try:
            df = pd.read_csv(PC.PROVIDERS[key]["data"], encoding="utf-8-sig", usecols=["Company", "Sector", "BB code"],
                             dtype=str).dropna(subset=["Company"])
            for r in df.drop_duplicates("Company", keep="last").to_dict("records"):
                out.setdefault(r["Company"].strip(), (str(r["BB code"] if pd.notna(r["BB code"]) else "").strip(),
                                                      POOLED.get(r["Sector"], r["Sector"])))
        except Exception:
            pass
    try:
        import engine as E
        cov = E.load_coverage()
        have = {bb for bb, _ in out.values()}
        for r in cov.itertuples(index=False):
            if r.ticker not in have:
                out.setdefault(str(r.company).strip(), (r.ticker, None))
    except Exception:
        pass
    return out


def _book():
    m = lambda k: os.path.getmtime(PC.PROVIDERS[k]["data"]) if os.path.exists(PC.PROVIDERS[k]["data"]) else 0
    return company_book(tuple(m(k) for k in PC.PROVIDERS), 0)


def _headlines(names):
    try:
        items, _ = W.all_headlines(tuple(W.load_feeds()))
    except Exception:
        items = []
    al = {c: [c, c.replace(" Ltd.", "").replace(" Limited", "")] for c in names}
    return [{**it, **W.link_headline(it["title"], al)} for it in (items or [])]


def add_report_box(book):
    with st.expander("＋ Add an equity report", expanded=False):
        ups = st.file_uploader("Report PDFs", type=["pdf"], accept_multiple_files=True, key="dk_rep",
                               label_visibility="collapsed")
        co = st.selectbox("Company (optional: read from the report if left blank)", sorted(book, key=str.lower),
                          index=None, key="dk_rep_co", placeholder="Type to search")
        if ups and st.button("Read and pick 5 points", type="primary", key="dk_rep_go"):
            import research as RS
            names = {c: [c, c.replace(" Ltd.", "").replace(" Limited", ""), bb.replace(" IN", "")]
                     for c, (bb, _) in book.items()}
            for f in ups:
                data = f.getvalue()
                with st.spinner(f"Reading {f.name}…"):
                    try:
                        fields, _ = RS.extract(data, names)
                    except Exception:
                        fields = {}
                    rep, new = DK.add_report(data, f.name, co or fields.get("company") or "",
                                             {k: fields.get(k) for k in ("rating", "tp", "cmp", "date", "headline")})
                (st.toast if new else st.info)(f"{f.name}: " + ("5 points ready" if new else "already uploaded, kept once"))


def reports_panel():
    if not (ED.name() or DK.load_reports()):                         # nothing to read, and a visitor cannot add one
        return
    book = _book()
    html('<div class="lp-sec"><h3>Equity reports</h3><span class="m">upload a report: 5 points to pitch, each with '
         'reading links · the same file uploaded twice is kept once</span></div>')
    if ED.name():
        add_report_box(book)
    reps = DK.load_reports()
    if not reps:
        html('<p class="mu" style="font-size:14px">No reports yet.</p>')
        return
    for rep in reps[:12]:
        title = rep.get("headline") or rep["file"]
        meta = " · ".join(x for x in [rep.get("company"), rep.get("rating"), (f"TP ₹{IN(rep['tp']):,.0f}" if rep.get("tp") else ""),
                                      f"added {rep['added']}"] if x)
        with st.expander(f"{title}  ·  {meta}"):
            html(f'<p class="mu" style="font-size:12.5px">5 points · {_esc(rep.get("how", ""))} · {_esc(rep["file"])}</p>')
            for i, p in enumerate(rep["points"], 1):
                with st.expander(f"{i}. {p['point']}"):
                    st.markdown(p["detail"])
                    q = p.get("search") or f"{rep.get('company', '')} {p['point']}"
                    from urllib.parse import quote_plus
                    st.markdown(f"[Search the web](https://www.google.com/search?q={quote_plus(q)}) · "
                                f"[Google News](https://news.google.com/search?q={quote_plus(q)}&hl=en-IN&gl=IN&ceid=IN:en)")
                    hl = W.topic_news(q)
                    if hl:
                        html('<div class="nw">' + "".join(
                            f'<a href="{_esc(h["link"])}" target="_blank" rel="noopener">{_esc(W.clean_title(h))}'
                            f'<span class="w">{_esc(W.publisher(h))} · {h["ts"]:%d %b %Y}</span></a>' for h in hl) + "</div>")
                    else:
                        html('<p class="mu" style="font-size:13px">Related headlines are loading or none were found.</p>')
            txt = f"{title}\n{meta}\n\n" + "\n".join(f"{i}. {p['point']}\n   {p['detail']}" for i, p in enumerate(rep["points"], 1))
            c = st.columns(2)
            ED.download("Download the 5 points", txt, on=c[0], file_name=f"{rep['sha'][:8]}_points.txt", key=f"dl_{rep['sha'][:10]}")
            if ED.name() and c[1].button("Delete this report", key=f"del_{rep['sha'][:10]}"):
                DK.delete_report(rep["sha"])
                st.rerun()
    if len(reps) > 12:
        html(f'<p class="mu" style="font-size:13px">Showing the newest 12 of {len(reps)}. Older ones can be deleted below.</p>')
    if not ED.name():
        return
    with st.expander(f"Delete reports ({len(reps)} on file)"):
        opts = {f"{r['added']} · {r.get('company') or '—'} · {r['file']}": r["sha"] for r in reps}
        pick = st.multiselect("Reports to delete", list(opts), key="dk_rep_del", placeholder="Pick one or more")
        sure = st.checkbox("Yes, delete these and their PDFs for everyone", key="dk_rep_del_ok", disabled=not pick)
        if st.button("Delete", key="dk_rep_del_go", disabled=not (pick and sure)):
            n = DK.delete_reports([opts[p] for p in pick])
            for k in ("dk_rep_del", "dk_rep_del_ok"):
                st.session_state.pop(k, None)
            st.toast(f"Deleted {n} report" + ("s" if n != 1 else ""))
            st.rerun()


PER_ROW = 3


def _rows(items, n=PER_ROW):
    return [items[i:i + n] for i in range(0, len(items), n)]


def updates_panel():
    html('<div class="lp-sec"><h3>What was updated</h3><span class="m">every report and month added, newest first</span></div>')
    lg = DK.load_log()
    if lg.empty:
        html('<p class="mu" style="font-size:13px">Nothing logged yet. Every month and report added from now on shows here with its time.</p>')
    for r in lg.iloc[::-1].head(14).itertuples(index=False):
        html(f'<div class="dk-log"><span class="w">{_esc(r.when)}</span><span class="dk-tag {r.house}">'
             f'{"Desk" if r.house == "desk" else PC.PROVIDERS.get(r.house, {}).get("short", r.house)}</span>'
             f'<b>{_esc(r.kind)}</b> {_esc(r.what)} <span class="mu">{_esc(r.detail)}</span></div>')
    with st.expander("Months on file, every house"):
        t = [(PC.PROVIDERS[k]["name"], s["last"], s["months"], s["funds"], _due(s["last"])) for k in by_size() for s in [house_stats(k, _mtime(k))]]
        rupee.dataframe(pd.DataFrame(t, columns=["House", "Latest month", "Months", "Funds", "Status"]), hide_index=True, width="stretch",
                     column_config={"Latest month": st.column_config.DateColumn(format="MMM YYYY")})


def desk():
    html(DESK_CSS)
    RT.table()
    reports_panel()
    updates_panel()


KIND_GROUP = {"AMC": "Mutual funds", "Life insurer": "Insurers", "General insurer": "Insurers", "Pension fund (NPS)": "Pension funds",
              "PMS": "PMS and AIF", "AIF": "PMS and AIF"}


@functools.lru_cache(maxsize=128)
def _roster(key, _mtime):
    """(equity schemes, managers) AMFI lists for a house whose holdings are not in."""
    try:
        r = pd.read_csv(os.path.join(DK.HERE, "data", key, "amfi_roster.csv"), encoding="utf-8-sig", dtype=str).fillna("")
    except (OSError, ValueError):
        return None, None
    return len(r) or None, len({p.strip() for t in r["Managers"] for p in t.split("&") if p.strip()}) or None


@st.dialog("Month log", width="large")
def month_log(key):
    """Every month on file for one house. Drawn only when it is opened, so 45 closed logs cost the page nothing."""
    ms, s = DK.months_status(key, PC.PROVIDERS[key]["data"]), house_stats(key, _mtime(key))
    st.markdown(f"**{PC.PROVIDERS[key]['name']}** · {_due(s['last'])}")
    if ms.empty:
        return
    have = pd.PeriodIndex(pd.to_datetime("01 " + ms["Month"]), freq="M")
    gaps = [m.strftime("%b %Y") for m in pd.period_range(have.min(), have.max(), freq="M") if m not in have]
    if gaps:
        st.caption("Not on file in between: " + ", ".join(gaps))
    old = ms["Last updated"] == "before the log"
    t = ms.assign(Month=pd.to_datetime("01 " + ms["Month"]), **{"Last updated": ms["Last updated"].mask(old, "before 22 Dec 2026"), "How": ms["How"].mask(old, "loaded before the log began")})
    rupee.dataframe(t, hide_index=True, width="stretch", height=min(560, 38 + 35 * len(t)), key=f"ml_{key}",
                 column_config={"Month": st.column_config.DateColumn(format="MMM YYYY"), "Rows": st.column_config.NumberColumn(format="localized", help="holdings lines read that month"),
                                "How": st.column_config.Column("Where it came from", width=260)})
    ED.download("Download", ms.to_csv(index=False).encode("utf-8-sig"), f"{key}_months.csv", key=f"ml_dl_{key}")
    job = DK.job(key)
    if job["log"]:
        st.caption("Last fetch")
        st.code("\n".join(job["log"][-12:]), language=None)


@st.dialog("Upload files")
def add_sheet(key):
    """Pick files, import them, see why not. One dialog for every house; a new house opens as soon as one month is in."""
    from providers import upload as U
    from providers.amc import conf, page_url
    c, job = conf(key), DK.job(key)
    st.markdown(f"**{c['name']}**")
    if not ED.door("add a month"):
        return
    ups = st.file_uploader("Monthly holdings", type=["xlsx", "xls", "zip"], accept_multiple_files=True, key=f"up_f_{key}",
                           help="The monthly portfolio workbook as downloaded, or the sample table filled in.")
    if st.button("Import", key=f"up_go_{key}", type="primary", width="stretch", disabled=not ups or job["running"]):
        ss.pop(f"up_seen_{key}", None)
        DK.add_sheets(key, [(f.name, f.getvalue()) for f in ups])
        st.rerun()
    ED.download("Sample table", U.sample(), "holdings_sample.xlsx", key=f"up_s_{key}", width="stretch")
    page = page_url(key)
    st.caption("One row per holding: fund, month, company, weight. The file is checked first; if anything is unclear it is refused with the "
               "reason, and nothing changes." + (f" [Open its page]({page})" if page else ""))


@st.fragment(run_every="2s")
def job_status(key):
    job = DK.job(key)
    last = re.sub(r"^\d\d:\d\d:\d\d ", "", job["log"][-1]) if job["log"] else "starting"
    if job["running"]:
        html(f'<div class="dk-st warn">{_esc(last)}…</div>')
    elif job["done"] == "failed":
        html(f'<div class="dk-st warn">{_esc(re.sub(r"^FAILED [A-Za-z]*Error.|.$", "", last) if last.startswith("FAILED") else last)}</div>')
    elif job["done"]:
        html(f'<div class="dk-st ok">Done. {_esc(last)}</div>')
        if ss.get(f"up_seen_{key}") != last:                # draw the card again with the new month, once
            ss[f"up_seen_{key}"] = last
            PC.register_amcs()
            st.cache_data.clear()
            st.rerun()


PRIVATE = """**Portfolio managers (PMS).** Each files a report every month with SEBI, and the industry body APMI shows it too: assets, clients, money in and out, and the return of each approach beside its benchmark. It has no list of shares. A client sees the shares in their own account.

**Alternative funds (AIF).** They report to their own investors and to SEBI. SEBI's rules stop investors passing on what they are told when it is not public, unless the fund's papers allow it.

**What can still be seen.** A holder with 1% or more of a listed company is named in its shareholding every quarter, and a large deal is named by the exchange the same day. Large deals are on What changed.

**What we do with it.** No holdings are estimated here. If a manager sends you a sheet, add it above and the house opens like any other.

Sources: [SEBI master circular for portfolio managers, July 2025](https://www.sebi.gov.in/sebi_data/attachdocs/jul-2025/1752664428748.pdf), [what the monthly PMS report holds](https://pmsreportcard.com/learn/sebi-monthly-pms-data), [SEBI master circular for alternative funds, 2026](https://npstrust.org.in/sites/default/files/circular_regulation_fof/SEBI.pdf)."""


@st.fragment
def waiting_houses(every=False):
    """Houses with no holdings yet: the same card, and a way to add the sheet yourself."""
    from providers.amc_registry import AMCS
    wait = [k for k in AMCS if k not in PC.PROVIDERS]
    if not wait:
        return
    html('<div class="lp-sec"><h3>No data yet</h3><span class="m">houses whose holdings a script cannot read, and why'
         + (' · add an Excel sheet and the house opens with every page' if ED.admin() else '') + '</span></div>')
    rows = []
    for k in wait:
        c, p = AMCS[k], os.path.join(DK.HERE, "data", k, "amfi_roster.csv")
        funds, mgrs = _roster(k, os.path.getmtime(p) if os.path.exists(p) else 0)
        rows.append({"House": c["name"], "Kind": KIND_GROUP[c.get("kind", "AMC")], "Why there is no data": c.get("why", "its site blocks automatic download"), "Equity and hybrid schemes": funds, "Fund managers": mgrs})
    rank = list(dict.fromkeys(KIND_GROUP.values()))
    t = pd.DataFrame(rows).sort_values("Kind", key=lambda x: x.map(rank.index), kind="stable")
    rupee.dataframe(t, hide_index=True, width="stretch", height=min(620 if every else 420, 38 + 35 * len(t)), key=f"lp_wait_t{int(every)}",
                 column_config={"House": st.column_config.Column(width=210), "Kind": st.column_config.Column(width=110), "Why there is no data": st.column_config.Column(width=430)})
    if ED.admin():
        a, b = st.columns([1, 1], gap="medium", vertical_alignment="bottom")
        k = a.selectbox("Add a month of holdings for", wait, format_func=lambda k: AMCS[k]["name"], key="lp_wait_pick", help="The house opens with every page once one month is in")
        with b:
            month_buttons(k)
            if DK.job(k)["running"] or DK.job(k)["done"]:
                job_status(k)
    with st.expander("What PMS and AIF managers publish, and what they do not"):
        st.markdown(PRIVATE)


# the menu on the left: (group, its pages)
MENU = (("Today", ("call", "desk", "results", "log")), ("Funds", ("houses", "managers", "navs", "history")), ("Market", ("changes", "markets", "impact")), ("Look up", ("ask",)))
# under each page's name, one line on what it is for
LINE = {"houses": "Every house on file, largest equity book first. Open one for its funds, managers, trades and history.",
        "call": "The managers with the strongest reason to hear from you today, and what to say.",
        "desk": "The ratings in use on every page, your own reports, and what was added when.",
        "results": "Which companies report next, and which funds own them.",
        "log": "What you told a manager, and what they did after.",
        "managers": "Every manager against the benchmark each fund names.",
        "navs": "A fund's price against the funds it competes with.",
        "history": "How ownership of a share or a sector has changed, month by month.",
        "changes": "Large deals since the last portfolios, and what the houses bought and sold.",
        "markets": "Indices, sectors, currencies, commodities and the headlines that matter.",
        "impact": "Which shares and funds the latest headlines touch.",
        "ask": "Type a question. The answer comes from the figures on file, with the table behind it."}
VIEWS = {"houses": "Fund houses", "call": "Who to call", "ask": "Ask", "managers": "Managers & funds", "navs": "NAVs", "results": "Result season", "changes": "What changed", "history": "History", "markets": "Markets & news", "impact": "News impact", "desk": "Ratings desk", "log": "My calls"}


def _view(v):
    st.query_params.from_dict({"provider": "home", "view": v})


def render():
    _render()
    RT.footer()


def _render():
    import who
    from ui import theme as T
    v = st.query_params.get("view")
    v = v if v in VIEWS else "houses"
    html(CSS)
    now = pd.Timestamp.now(tz="Asia/Kolkata")
    html('<div class="lp-top"></div>')
    with st.sidebar, st.container(key="side_nav"):
        html(T.BRAND)
        for group, pages in MENU:
            html(f'<p class="ng">{group}</p>')
            for k in pages:
                if k == "log" and not (ED.person() or ED.people()):    # nobody can sign in here, so nobody could open it
                    continue
                st.button(VIEWS[k], key=f"lpv_{k}", type="primary" if k == v else "secondary", on_click=_view, args=(k,), width="stretch")
    with st.container(key="top_head", horizontal=True):              # the same bar as inside a house: it stays on screen while the page scrolls
        html('<span class="dk-side" role="button" tabindex="0">Menu</span>')
        html(f'<div class="lp-clock"><span class="dk-date">{now:%A, %d %B %Y}</span>, <span class="dk-clock">{now:%H:%M}</span> IST{MK.asof()}</div>')
        html('<span class="dk-fold-all">Minimise all</span>')
        with st.container(key="top_find"):
            import search as SR
            SR.bar()
    st.set_page_config(page_title=f"{VIEWS[v]} · India Equity Desk")          # the browser tab says which page it is
    html(f'<h1 class="lp-h">{VIEWS[v]}</h1>')
    ss["lead_slot"] = st.empty()                          # who.lead fills it once the page knows its figures
    html(f'<p class="lp-s">{LINE[v]}</p>')
    RT.bar("home")
    try:
        W.prewarm(W.load_feeds())     # quotes and headlines start downloading before they are asked for
    except Exception:
        pass
    wait = st.empty()
    if v not in ("houses", "ask", "log", "desk", "markets"):          # these work from what is on file at once; the rest say what they are doing
        wait.markdown(f'<p class="mu">{WAIT.get(v, "Working through every fund on file, usually a few seconds…")}</p>', unsafe_allow_html=True)
    _page(v, SR)
    wait.empty()


WAIT = {"markets": "Loading prices and headlines, usually 20 seconds…", "impact": "Reading the headlines, usually 15 seconds…", "changes": "Asking the exchange for its list of large deals…"}


def _page(v, SR):
    import who
    if v == "houses":
        got = [house_stats(k, _mtime(k)) for k in PC.PROVIDERS]
        who.lead(f"{len(got)} houses run {IN(sum(s['funds'] or 0 for s in got)):,.0f} equity funds worth ₹{IN(sum(s['aum_cr'] or 0 for s in got) / 1e5):,.1f} lakh crore, each at its newest month.")
        SR.box("lp_search")
        if who.lookup("home"):
            return
        wait = len([k for k in _AMCS if k not in PC.PROVIDERS])
        show = st.segmented_control("Houses", ["All", f"With data ({len(PC.PROVIDERS)})", f"No data yet ({wait})"], default="All", key="lp_which", label_visibility="collapsed") or "All"
        if show.startswith("No data"):
            waiting_houses(every=True)
        else:
            for row in _rows(by_size()):                    # three cards a row, never squeezed into one line
                for col, key in zip(st.columns(PER_ROW, gap="medium"), row):
                    with col:
                        _house_card(key)
            if show == "All":
                waiting_houses()
    elif v == "call":
        if not who.lookup("call"):
            import morning
            morning.panel()
            who.best_today()
    elif v == "ask":
        import ask
        ask.page()
    elif v == "managers":
        import brief
        brief.panel()
        who.managers()
    elif v == "navs":
        import navview
        navview.page()
    elif v == "results":
        import season
        season.season(by_size)
    elif v == "log":
        import calllog
        calllog.page()
    elif v == "changes":
        try:
            import doors                                  # the picture belongs to the joined app; Sales on its own goes without
        except ImportError:
            doors = None
        if doors:
            doors.inside()
        import deals
        deals.show()
        who.changes()
    elif v == "history":
        import pastview
        pastview.page()
    elif v == "markets":
        market_board()
        macro_news()
    elif v == "impact":
        import impact
        impact.page()
    else:
        desk()
