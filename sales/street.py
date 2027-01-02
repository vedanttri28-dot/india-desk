"""Broker views: what the other brokerages say about a stock, who changed their mind, where they disagree, and how their calls turned out.
Read from public headlines by the research side (market.json, made by make_market.py); never checked against the reports, and the page says so."""
import html as _h

import pandas as pd
import streamlit as st

import market as MK
import ratings as RT
import rupee
import who as H
from rupee import IN
from signals import short

UP, DOWN, NEW = {"Raised its rating", "Raised its target", "Named it a pick"}, {"Cut its rating", "Cut its target"}, {"Started covering"}
KINDS = {"Every call": None, "Turned kinder": UP, "Turned harsher": DOWN, "Started covering": NEW}
LEAST = 10                                                       # a broker with fewer calls old enough to judge gets no score of its own
DAY = st.column_config.DateColumn(format="D MMM YYYY")
RS, PC_, LINK = st.column_config.NumberColumn(format="₹%,.0f"), st.column_config.NumberColumn(format="%+.0f%%"), st.column_config.LinkColumn(display_text="Read")
SAID = "Read from public headlines, not checked against the reports themselves."


def upside(i, target):
    """Against the latest close. A target set before a split is on the old share count, so the price is put back on it."""
    m = MK.read()
    now = (m["close"].get(i) or [None])[0]
    return (target / (now / m.get("cut", {}).get(i, 1)) - 1) * 100 if target and now else None


def names_longer(companies):
    """{company: the names on file that begin with its name and go on, as far as the first word more}: Vedanta and Vedanta Aluminium."""
    every = sorted(set(companies))
    return {a: {" ".join(b.split()[:len(a.split()) + 1]).lower() for b in every if b.startswith(a + " ")} for a in every}


def other(company, headline, longer):
    """The headline is about the company with the longer name, which was split out of this one or shares its first word."""
    return any(n in str(headline).lower() for n in longer.get(company, ()))


def told():
    """Every call on file, newest first: one row per stock, broker, day and message."""
    back, name = {}, RT._book()[0]
    held = set(RT.street()["ticker"])
    for bb, i in MK.codes().items():
        if i not in back or bb in held:
            back[i] = bb
    d = pd.DataFrame(MK.read().get("told", []), columns=["isin", "broker", "on", "rating", "action", "target", "headline", "publisher", "url"])
    d = d[d["isin"].isin(back)].assign(bb=lambda x: x["isin"].map(back), on=lambda x: pd.to_datetime(x["on"]))
    d["company"] = d["bb"].map(lambda b: short(name.get(b, b)))
    d = d[[not other(c, h, longer) for longer in [names_longer(d["company"])] for c, h in zip(d["company"], d["headline"])]]
    d["upside"] = [upside(i, t) if t == t else None for i, t in zip(d["isin"], d["target"])]
    d["what"] = d["action"].fillna("Gave its view")
    d["rating"] = d["rating"].fillna("")
    return d.drop_duplicates(["isin", "broker", "on", "what", "rating", "target"]).reset_index(drop=True)


def split(latest):
    """Stocks the named brokers do not agree on: one says Buy while another says Sell or Hold. The furthest apart come first."""
    out = []
    for bb, g in latest[latest["rating"] != ""].groupby("bb"):
        buy, hold, sell = (g[g["rating"] == k]["broker"].tolist() for k in ("Buy", "Hold", "Sell"))
        if buy and (hold or sell):
            t = g["target"].dropna()
            out.append({"bb": bb, "company": g["company"].iloc[0], "buy": ", ".join(buy), "hold": ", ".join(hold), "sell": ", ".join(sell), "gap": (t.max() / t.min() - 1) * 100 if len(t) > 1 else None, "newest": g["on"].max(), "n": len(g), "_": (bool(sell), min(len(buy), len(hold) + len(sell)))})
    d = pd.DataFrame(out, columns=["bb", "company", "buy", "hold", "sell", "gap", "newest", "n", "_"])
    return d.sort_values(["_", "newest"], ascending=False).reset_index(drop=True)


def last_word(d):
    """What each broker last said of each stock within a year: its newest rating and its newest target, which may come from two headlines."""
    d = d[d["on"] >= d["on"].max() - pd.Timedelta(days=370)]
    r = d[d["rating"] != ""].drop_duplicates(["bb", "broker"])[["bb", "broker", "rating"]]
    t = d[d["target"].notna()].drop_duplicates(["bb", "broker"])[["bb", "broker", "target", "upside"]]
    g = d.drop_duplicates(["bb", "broker"])[["bb", "company", "isin", "broker", "on", "url"]].merge(r, on=["bb", "broker"], how="left").merge(t, on=["bb", "broker"], how="left")
    return g[g["rating"].notna() | g["target"].notna()].assign(rating=lambda x: x["rating"].fillna(""))


def _pick(d, key, cols, fmt):
    """A table whose clicked row opens that stock at the top of the page."""
    n = st.session_state.setdefault("st_n", 0)                    # a new key after each click, or the old click would answer again
    ev = rupee.dataframe(d[list(cols)].rename(columns=cols), hide_index=True, width="stretch", key=f"{key}_{n}", on_select="rerun", selection_mode="single-cell", height=min(460, 38 + 35 * max(len(d), 1)), column_config=fmt)
    hit = ev["selection"]["cells"]
    if hit and hit[0][0] < len(d) and hit[0][1] != "Headline":
        st.session_state.update(st_want=d.iloc[hit[0][0]]["bb"], st_n=n + 1)
        st.rerun()


def ruler(bb, g):
    """Every target on one line from the lowest to the highest, with today's price as an upright line."""
    i = MK.codes().get(bb)
    m = MK.read()
    now, s = (m["close"].get(i) or [None])[0], m.get("consensus", {}).get(i, {})
    if not now:
        return ""
    now = now / m.get("cut", {}).get(i, 1)
    dots = [(r.target, r.broker) for r in g[g["target"].notna()].itertuples()]
    ends = [v for v in (s.get("low"), s.get("high")) if v]
    vals = [now, *ends, *[t for t, _ in dots]]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals) * .97, max(vals) * 1.03
    x = lambda v: f"{100 * (v - lo) / (hi - lo):.2f}%"
    e = lambda t: _h.escape(str(t))
    bar = f'<i class="r" style="left:{x(ends[0])};width:{100 * (ends[1] - ends[0]) / (hi - lo):.2f}%"></i>' if len(ends) == 2 else ""
    rows = "".join(f'<li><span>{e(b)}</span><span class="t"><i class="d {"up" if t >= now else "dn"}" style="left:{x(t)}"></i><u style="left:{x(now)}"></u></span><b>₹{IN(t):,.0f}</b><em class="{"up" if t >= now else "dn"}">{(t / now - 1) * 100:+.0f}%</em></li>' for t, b in sorted(dots, reverse=True))
    avg = f'<li class="a"><span>All {s["n"]} brokers, lowest to highest</span><span class="t">{bar}<i class="d m" style="left:{x(s["mean"])}"></i><u style="left:{x(now)}"></u></span><b>₹{IN(s["mean"]):,.0f}</b><em class="{"up" if s["mean"] >= now else "dn"}">{(s["mean"] / now - 1) * 100:+.0f}%</em></li>' if s.get("mean") else ""
    return f'<ol class="stv">{avg}{rows}</ol><p class="mu wh-n">The upright line is the last close, ₹{IN(now):,.0f}. The bar runs from the lowest to the highest target and its dot is the average.</p>'


CSS = """<style>.stv{list-style:none;margin:6px 0 4px;padding:0}.stv li{display:grid;grid-template-columns:minmax(130px,230px) minmax(0,1fr) 92px 58px;gap:14px;align-items:center;min-height:34px;border-bottom:1px solid rgba(31,27,22,.08);margin:0}
.stv .t{position:relative;height:16px}.stv .t::before{content:"";position:absolute;left:0;right:0;top:7px;height:2px;background:rgba(31,27,22,.10)}.stv .r{position:absolute;top:4px;height:8px;border-radius:4px;background:rgba(44,99,168,.28)}
.stv .d{position:absolute;top:2px;width:12px;height:12px;margin-left:-6px;border-radius:50%;background:#2c63a8}.stv .d.up{background:#1f7a55}.stv .d.dn{background:#b23a32}.stv u{position:absolute;top:-4px;bottom:-4px;width:2px;background:#1f1b16}
.stv b{text-align:right;font-weight:500;font-variant-numeric:tabular-nums}.stv em{text-align:right;font-style:normal;font-variant-numeric:tabular-nums}.stv em.up{color:#1f7a55}.stv em.dn{color:#b23a32}.stv .a span:first-child{font-weight:600}
@media (max-width:640px){.stv li{grid-template-columns:96px minmax(0,1fr) 66px 44px;gap:8px;font-size:13px}}</style>"""


def stand(bb, g):
    """One sentence a broker can say: how the named houses split, and where the reader's own rating sits among them."""
    n = {k: int((g["rating"] == k).sum()) for k in ("Buy", "Hold", "Sell")}
    said = [f"{v} say {k.lower()}" if v > 1 else f"{v} says {k.lower()}" for k, v in n.items() if v]
    out = (f"Of the {sum(n.values())} named brokers that gave a rating, {', '.join(said[:-1])}{' and ' if said[1:] else ''}{said[-1]}. " if sum(n.values()) > 1 else "")
    if RT.source() == RT.MINE:
        import engine as E
        c = E.load_coverage()
        c = c[c["ticker"] == bb]
        if len(c):
            mine = {"Accumulate": "Buy", "Reduce": "Sell"}.get(str(c.iloc[0]["rating"]).title(), str(c.iloc[0]["rating"]).title())
            same = g[g["rating"] == mine]["broker"].tolist()
            out += f"You say {mine.lower()}" + (f", with {', '.join(same[:4])}." if same else ", and none of them does. Be ready to say why." if sum(n.values()) else ".")
    return out


def one(bb, d, latest):
    g, mine = latest[latest["bb"] == bb], d[d["bb"] == bb]
    name = short(RT._book()[0].get(bb, bb))
    i = MK.codes().get(bb)
    s = MK.read().get("consensus", {}).get(i, {})
    H.head(f"What others say about {name}", "every target beside the last close · " + SAID)
    if s.get("n"):
        up = upside(i, s.get("mean"))
        H.stat([("All brokers", RT.verdict(s["buy"], s["hold"], s["sell"]), f"{s['buy']} buy, {s['hold']} hold, {s['sell']} sell", ""), ("Average target", f"₹{IN(s['mean']):,.0f}" if s.get("mean") else "–", f"{up:+.0f}% from the last close" if up is not None else "", "up" if (up or 0) > 0 else "dn"),
                ("Lowest to highest", f"₹{IN(s['low']):,.0f} to ₹{IN(s['high']):,.0f}" if s.get("low") and s.get("high") else "–", "how far apart they are", ""), ("Named on file", str(len(g)), "brokers whose call we could read", "")])
    line = stand(bb, g)
    H.html(CSS + (f'<p class="lp-lead">{_h.escape(line)}</p>' if line else "") + ruler(bb, g))
    if len(mine):
        H.head("Call by call", "newest first")
        rupee.dataframe(mine.rename(columns={"on": "Day", "broker": "Broker", "what": "What it did", "rating": "Rating", "target": "Target", "upside": "Upside now", "headline": "Headline", "url": "Read"})[["Day", "Broker", "What it did", "Rating", "Target", "Upside now", "Headline", "Read"]], hide_index=True, width="stretch",
                        height=min(360, 38 + 35 * len(mine)), key="st_hist", column_config={"Day": DAY, "Target": RS, "Upside now": PC_, "Headline": st.column_config.Column(width=420), "Read": LINK})
    else:
        H.html(f'<p class="mu wh-n">No headline naming a broker on {_h.escape(name)} is on file{", only the average above" if s.get("n") else ""}.</p>')
    b, c = H.books(), H.calls()
    co = b.loc[b["BB"] == bb, "Company"]
    if len(co):
        H.head("Who to take it to", "fund houses against their own benchmarks")
        H.one_stock(b, c, co.iloc[0], named=False)


def record():
    R = MK.read().get("record", {})
    if not R.get("all", {}).get("Buy"):
        return
    n, won, mid = R["all"]["Buy"]
    s = R["all"].get("Sell")
    H.head("Did their calls work?", "each rating against the Nifty 500 over the next three months, from the first close after the headline")
    H.html(f'<p class="lp-lead">{won} of {n} Buy calls beat the Nifty 500 three months later, {100 * won / n:.0f} in 100.' + (f' {s[0] - s[1]} of {s[0]} Sell calls fell behind it, so a Sell told more, on far fewer calls.' if s and s[0] >= LEAST and (s[0] - s[1]) / s[0] > won / n else "") + "</p>")
    rows = [{"Broker": b, "Buy calls": x["Buy"][0], "Beat the market": x["Buy"][1], "In 100": 100 * x["Buy"][1] / x["Buy"][0], "Typical gap": x["Buy"][2]} for b, x in R.items() if b != "all" and x.get("Buy", [0])[0] >= LEAST]
    if rows:
        t = pd.DataFrame(rows).sort_values("Buy calls", ascending=False)
        rupee.dataframe(t, hide_index=True, width="stretch", height=38 + 35 * len(t), key="st_rec", column_config={"In 100": st.column_config.ProgressColumn(format="%.0f", min_value=0, max_value=100), "Typical gap": st.column_config.NumberColumn(format="%+.1f points", help="The middle call: its return less the Nifty 500's")})
    H.html(f'<p class="mu wh-n">Only brokers with {LEAST} or more Buy calls old enough to judge are listed, and {LEAST} to 20 calls can look good or bad by luck. These are the calls that made headlines, not everything a broker wrote.</p>')


def page():
    d = told()
    if d.empty:
        return st.info("No broker calls are on file yet. They arrive with the next refresh.")
    latest, ss, name = last_word(d), st.session_state, RT._book()[0]
    today = pd.Timestamp(MK.read()["day"])
    m = d[d["on"] >= today - pd.Timedelta(days=30)]
    up, dn = m[m["what"].isin(UP - {"Named it a pick"})], m[m["what"].isin(DOWN)]
    H.lead(f"In the last 30 days {m['broker'].nunique()} brokers spoke about {m['bb'].nunique()} stocks: {len(up)} raised a rating or target and {len(dn)} cut one.")
    if "st_want" in ss:
        ss["st_pick"] = ss.pop("st_want")
    opts = sorted(set(latest["bb"]) | set(RT.street()["ticker"]), key=lambda b: short(name.get(b, b)).lower())
    if ss.get("st_pick") not in opts:
        ss["st_pick"] = None
    bb = st.selectbox("The stock you are pitching", opts, index=None, format_func=lambda b: short(name.get(b, b)), key="st_pick", placeholder="Pick a stock to see every broker's view of it")
    if bb:
        one(bb, d, latest)
    H.head("Who changed their mind", "newest first · click a row to open the stock above")
    a, b = st.columns([3, 2], vertical_alignment="bottom")
    kind = a.segmented_control("Kind of call", list(KINDS), default="Every call", key="st_kind", label_visibility="collapsed") or "Every call"
    only = b.multiselect("Brokers", d["broker"].value_counts().index.tolist(), key="st_brk", placeholder="Every broker", label_visibility="collapsed")
    f = d[(d["what"].isin(KINDS[kind]) if KINDS[kind] else True) & (d["broker"].isin(only) if only else True)] if KINDS[kind] or only else d
    _pick(f.head(300), "st_feed", {"on": "Day", "company": "Stock", "broker": "Broker", "what": "What it did", "rating": "Rating", "target": "Target", "upside": "Upside now", "url": "Headline"}, {"Day": DAY, "Target": RS, "Upside now": PC_, "Headline": LINK})
    x = split(latest)
    if len(x):
        H.head("Where they disagree", "one says buy while another does not · the arguments a fund manager will raise")
        _pick(x, "st_split", {"company": "Stock", "buy": "Say buy", "hold": "Say hold", "sell": "Say sell", "gap": "Highest target over lowest", "newest": "Newest call"}, {"Newest call": DAY, "Highest target over lowest": st.column_config.NumberColumn(format="%.0f%%")})
    record()
    H.html(f'<p class="mu wh-n">{SAID} {MK.said()}</p>')
