"""The calls for today: the best calls across every house, moved up when something happened that makes today the day to make them.

The call itself is who.best_calls (the rating, the gap to the benchmark in rupees, inside the mandate). This only orders them. Every reason is a
fact with a date: a broker changed its view, results are due, the price moved, a big deal was printed, or the fund itself just traded the other way."""
from __future__ import annotations

import os

import pandas as pd
import streamlit as st

import agree as AG
import editor as ED
import market as MK
import provider_ctx as PC
import ratings as RT
import webdata as W
import who as H
from signals import short
from rupee import IN

HERE = os.path.dirname(os.path.abspath(__file__))
N, LOOK = 10, 120              # calls shown; the best calls considered for them
MOVE, SOON, FRESH = 3.0, 7, 10       # % in a day; days to results; days a rating change stays news


def broker_news(today):
    """{BB code: (points, text)}: a named broker's rating or target from the last few days' headlines. Only beside the consensus: a reader's own ratings speak for themselves."""
    if RT.source() != RT.STREET:
        return {}
    back, out = {i: bb for bb, i in MK.codes().items()}, {}
    for i, said in MK.read()["views"].items():
        for b, v in said.items():
            for when, what in ((v.get("rating_on"), f"{b} says {str(v['rating']).title()}" if v["rating"] else ""), (v.get("target_on"), f"{b} set a target of ₹{IN(v['target']):,.0f}" if v["target"] else "")):
                d = pd.to_datetime(when, errors="coerce")
                if what and pd.notna(d) and today - pd.Timedelta(days=FRESH) <= d <= today and i in back:
                    best = out.get(back[i])
                    if best is None or d > best[2]:
                        out[back[i]] = (3 if "says" in what else 2, f"{what} on {d.day} {d:%b}", d)
    return {bb: v[:2] for bb, v in out.items()}


def reasons(r, news, due, quotes, big, today):
    """[(points, text)] for one call, strongest first."""
    out, buy = [], r.ask_cr > 0
    if r.BB in news:
        out.append(news[r.BB])
    if r.Company in due:
        n = (due[r.Company] - today).days
        out.append((2.5 if n <= 3 else 2, "reports today" if n == 0 else "reports tomorrow" if n == 1 else f"reports on {due[r.Company].day} {due[r.Company]:%b}"))
    q = quotes.get(r.Company)
    if q and abs(q["pct"]) >= MOVE:
        up = q["pct"] > 0
        out.append((2 if up != buy else 1.5, f"{'up' if up else 'down'} {abs(q['pct']):.1f}% " + ("today" if q["time"].date() == today.date() else f"on {q['time'].day} {q['time']:%b}")))
    others = [b for b in big.get(r.Company, []) if b["house"] != r.house and (b["cr"] > 0) == buy]
    if others:
        b = max(others, key=lambda b: abs(b["cr"]))
        out.append((2, f"{b['who']} {'bought' if b['cr'] > 0 else 'sold'} ₹{IN(abs(b['cr'])):,.0f} cr on {b['date'].day} {b['date']:%b}"))
    if r.trade == r.trade and abs(r.trade) >= .1 and (r.trade > 0) != buy:
        out.append((1, f"they {'sold' if r.trade < 0 else 'added'} {abs(r.trade) * 100:.0f} bps last month"))
    return sorted(out, reverse=True, key=lambda t: t[0])


def pick(x, why, done=frozenset(), n=N):
    """n calls: one per house, a stock at most twice. x is who.best_calls' order; why(row) gives the reasons."""
    x = x[x["ask_cr"].abs() >= H_MIN].head(LOOK * 5).drop_duplicates(["house", "Company"]).copy()
    x = x[[(h, c) not in done for h, c in zip(x["house"], x["Company"])]]
    if x.empty:
        return x.assign(why=[])
    x["base"] = x["score"].rank(pct=True) * 2
    rs = [why(r) for r in x.itertuples()]
    x["why"] = [" · ".join(t for _, t in r[:2]) for r in rs]
    x["rank"] = x["base"] + [sum(p for p, _ in r[:2]) for r in rs]
    out, houses, stocks = [], set(), {}
    x["late"] = x["tier"] == 2 if "tier" in x else False                       # Equities says the opposite: after every other call
    for i, r in x.sort_values(["late", "rank"], ascending=[True, False]).iterrows():
        if r["house"] in houses or stocks.get(r["Company"], 0) >= 2:
            continue
        houses.add(r["house"])
        stocks[r["Company"]] = stocks.get(r["Company"], 0) + 1
        out.append(i)
        if len(out) == n:
            break
    return x.loc[out]


H_MIN = 5                      # ₹ cr: a smaller order is not worth a morning call


def already_bought(big, x):
    """Calls the house has answered since its last portfolio: a block deal of at least half the ask, the same way."""
    out = set()
    for r in x.itertuples():
        got = sum(b["cr"] for b in big.get(r.Company, []) if b["house"] == r.house)
        if got * r.ask_cr > 0 and abs(got) >= .5 * abs(r.ask_cr):
            out.add((r.house, r.Company))
    return out


def facts(d, x, today):
    """(result dates, prices, big deals): whatever has arrived. A source still loading only means one reason fewer."""
    import deals
    import season
    sym = season.symbols()
    due = {}
    rows = W.results_calendar() if W.ready(W.results_calendar) else (W.results_calendar() or [])
    ev = season.calendar(rows, sym, today)
    ev = ev[ev["Company"].notna() & (ev["Date"] <= today + pd.Timedelta(days=SOON))]
    due = dict(zip(ev["Company"], ev["Date"]))
    want = {n: sym[n] + ".NS" for n in x["Company"].drop_duplicates().head(LOOK // 2) if n in sym}
    qs = W.quotes(tuple(want.values())) or {}
    big = {}
    try:
        g, _ = deals.read(d)
        for r in g[g["inst"] & (g["cr"].abs() >= deals.SMALL) & g["Company"].notna()].itertuples():
            who = (PC.PROVIDERS[r.house].get("short") or PC.PROVIDERS[r.house]["name"]) if r.house in PC.PROVIDERS else deals.label(r.client)
            big.setdefault(r.Company, []).append(dict(house=r.house, cr=r.cr, date=r.date, who=who))
    except Exception:                                    # the list is an extra here; its own page says when NSE is down
        pass
    return due, {n: qs[s] for n, s in want.items() if qs.get(s)}, big


def logged(today):
    """Calls made in the last two weeks, when the log may be read here."""
    import calllog
    if not ED.owner():
        return set()
    g = calllog.load()
    return set(zip(g.loc[pd.to_datetime(g["date"], errors="coerce") >= today - pd.Timedelta(days=14), "house"], g.loc[pd.to_datetime(g["date"], errors="coerce") >= today - pd.Timedelta(days=14), "company"]))


def once(t):
    """(one row for each stock and house, the other schemes that stand behind the same calls). t is in the order of the list, so the first row of a pair is the one to open with."""
    again = t.duplicated(["house", "Company"])
    return t[~again], t[again]


def text(t, today):
    """The list as plain text, for a phone or an email."""
    return "\n".join([f"Calls for {today.day} {today:%B %Y}", MK.untested.label(), ""] + [
        f"{i}. {r.House}: {r.FM}\n   {r.Call} ({r.rating.title()}, {r.upside:+.0f}%). {r.why}." for i, r in enumerate(t.itertuples(), 1)])


def panel():
    d, c = H.books(), H.calls()
    x = H.best_calls(d, c) if len(d) else pd.DataFrame()
    if x.empty:
        return
    today = pd.Timestamp.now(tz="Asia/Kolkata").normalize().tz_localize(None)
    due, qs, big = facts(d, x, today)
    news = broker_news(today)
    why, done = lambda r: reasons(r, news, due, qs, big, today), logged(today) | already_bought(big, x.sort_values("score", ascending=False).head(LOOK * 5))
    t, was = pick(x, why, done), pick(x.sort_values("score", ascending=False).assign(tier=1), why, done)
    t = pd.concat([t, x.loc[was.index.difference(t.index)].join(was[["why", "rank"]])]).sort_values(["tier", "rank"], ascending=[True, False])      # what only Equities' view moved out of the ten stays below them
    if t.empty:
        return
    t, more = once(t)
    t["why"] = [" · ".join(w for w in (r.why, H.basis(r) if r.why else H.basis(r)[:1].upper() + H.basis(r)[1:]) if w) or "Biggest gap to its index at this house" for r in t.itertuples()]
    t = t.assign(Call=[AG.side(v, short(n)) for v, n in zip(t["ask_cr"], t["Company"])])
    f = t.iloc[0]
    n = H.many(len(t), "call") + " for today"                                     # one count, for the headline and the title alike
    H.lead(f"{n}. Start with {f['FM']} at {f['House']}: {f['Call'][0].lower() + f['Call'][1:]}.")
    H.head(n, "the best calls across the houses · a call moves up when something happened: a new broker rating, results due, a price move or a block deal · calls both halves agree on come first, calls Equities speaks against come last")
    H.html(MK.untested.html())
    H.table(t, "mo_ten",
            {"House": "House", "FM": "Who to call", "Call": "The call", "rating": "Rating", "upside": "Upside", "backed": "Brokers", "says": "Equities says", "page": "Why", "why": "Why today", "Fund": "Scheme", **H.price_note(t)},
            {"Who to call": st.column_config.Column(width=195), "The call": st.column_config.Column(width=285), "Why today": st.column_config.Column(width=330), "Upside": H.num(format="%+.0f%%"), **H.SAYS})
    if len(more):
        with st.expander(f"{H.many(len(more), 'more scheme')} behind the same calls"):
            H.table(more.assign(call=[AG.side(v, short(c)) for v, c in zip(more["ask_cr"], more["Company"])]), "mo_more", {"House": "House", "FM": "Who to call", "call": "The call", "rating": "Rating", "upside": "Upside", "Fund": "Scheme"}, {"The call": st.column_config.Column(width=285), "Upside": H.num(format="%+.0f%%")})
    ED.download("Download as text", text(t, today).encode("utf-8"), f"calls_{today:%Y%m%d}.txt", key="mo_dl")
