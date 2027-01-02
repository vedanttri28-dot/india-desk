"""The History tab: any share or any fund, every month on file (past.py)."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import past
import providers as PC
import who as H
from ui import theme as T
import rupee

num = st.column_config.NumberColumn
WEIGHT = num(format="%.2f%%")


def when(m):
    return f"{pd.Timestamp(m + '-01'):%b %Y}"


def house(h):
    p = PC.PROVIDERS.get(h, {})
    return p.get("short") or p.get("name") or h


def part(h):
    """True for a house that prints only its largest shares (most insurers): a share missing from a month may still be held."""
    from providers.amc_registry import AMCS
    return bool(AMCS.get(h, {}).get("partial"))


@st.cache_data(show_spinner="Reading every house's old months…", max_entries=20)
def _stock(stamp, company):
    return past.stock(company)


@st.cache_data(show_spinner=False, max_entries=20)
def _fund(stamp, h, name):
    return past.fund(h, name)


@st.cache_data(show_spinner=False, max_entries=1)
def _on_file(stamp):
    """Funds on file by month (rows) and house (columns): a count of holders means little without it."""
    return pd.DataFrame({h: pd.read_parquet(past.path(h), columns=["Month", "Fund"]).drop_duplicates()["Month"].value_counts() for h in past.houses()}).sort_index()


def days(ms):
    return pd.to_datetime([m + "-01" for m in ms]) + pd.offsets.MonthEnd(0)


def line(fig, x, y, name, color, **kw):
    fig.add_scatter(x=days(x), y=y, name=name, mode="lines+markers" if len(x) < 40 else "lines", line=dict(color=color, width=2), marker=dict(size=5), connectgaps=False, **kw)


def every_month(s):
    """A series by month with the missing months blank, so a gap on file is a gap on the chart."""
    return s.reindex([str(p) for p in pd.period_range(s.index.min(), s.index.max(), freq="M")])


def share_line(funds, of):
    """The share of the funds on file that held it, month by month."""
    fig, n = go.Figure(), every_month(funds)
    all_funds, hs_on = of.sum(axis=1).reindex(n.index), of.notna().sum(axis=1).reindex(n.index).fillna(0).astype(int)
    line(fig, n.index, 100 * n / all_funds, "Funds holding it", T.NAVY, customdata=list(zip(n.fillna(0).astype(int), all_funds.fillna(0).astype(int), hs_on)),
         hovertemplate="%{x|%b %Y}: %{y:.0f}% of funds<br>%{customdata[0]} of %{customdata[1]} funds, %{customdata[2]} houses on file<extra></extra>")
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    st.plotly_chart(T.polish(fig, height=300, legend=False, title="Share of the funds on file that held it"), width="stretch", key="ph_n", config=T.PLOT_CONFIG)
    H.html('<p class="mu wh-n">A share, not a count, because houses publish back to different years. The mix of houses still changes: pick one house above for a like-for-like line.</p>')


def a_stock(stamp):
    all_ = past.companies()
    co = st.selectbox("Stock", all_, index=None, key="ph_co", placeholder="Any stock a fund has held, delisted ones too…")
    if not co:
        return
    d = _stock(stamp, co)
    hs = sorted(d["house"].unique(), key=house)
    pick = st.multiselect("Fund houses", hs, key="ph_hs", format_func=house, placeholder="All houses")
    d = d[d["house"].isin(pick)] if pick else d
    some = [house(h) for h in sorted(d["house"].unique(), key=house) if part(h)]
    whole = d[~d["house"].map(part)]
    g = d.groupby("Month").agg(funds=("Fund", "size"), houses=("house", "nunique"), value=("Value_cr", lambda x: x.sum(min_count=1)))
    last = d["Month"].max()
    H.stat([("On file since", when(d["Month"].min()), f"{g.shape[0]} months", ""), ("Funds that ever held it", f"{d.groupby(['house', 'Fund']).ngroups}", f"{d['house'].nunique()} houses", ""),
            (f"Holding it in {when(last)}", f"{g['funds'][last]} funds", f"{g['houses'][last]} houses", ""), ("Most funds at once", f"{g['funds'].max()}", when(g["funds"].idxmax()), "")])
    of = _on_file(stamp)
    of = of[pick] if pick else of
    of = of[[h for h in of if not part(h)]]                                      # a top ten list cannot say who does not hold it
    if len(whole):
        share_line(whole.groupby("Month").size(), of)
    if some:
        H.html(f'<p class="mu wh-n">{", ".join(some)} print only their largest shares. They are in the counts and the table, not in this line, and a month without the share there may still be a holding.</p>')
    d = d.sort_values("Month")
    t = d.groupby(["house", "Fund"]).agg(first=("Month", "first"), last=("Month", "last"), months=("Month", "nunique"), peak=("Weight", "max"), now=("Weight", "last"), shares=("Shares", "last")).reset_index()
    ends = {(h, f): m for h in d["house"].unique() for f, m in past.spans(h)["last"].items()}
    still = [ends.get((h, f)) == m for h, f, m in zip(t["house"], t["Fund"], t["last"])]
    t = t.assign(House=t["house"].map(house), since=t["first"].map(when), to=["still held" if s else when(m) for s, m in zip(still, t["last"])], _s=still).sort_values(["_s", "now"], ascending=False).reset_index(drop=True)
    rupee.dataframe(t[["House", "Fund", "since", "to", "months", "peak", "now", "shares"]].rename(columns={
        "since": "First on file", "to": "Last held", "months": "Months held", "peak": "Highest weight", "now": "Latest weight", "shares": "Latest shares"}),
        hide_index=True, width="stretch", height=min(520, 38 + 35 * len(t)), column_config={"Highest weight": WEIGHT, "Latest weight": WEIGHT, "Latest shares": H.QTY})
    ks = list(zip(t["house"], t["Fund"]))
    show = st.multiselect("Draw these funds", ks, default=ks[:4], key=f"ph_draw_{co}", max_selections=8, format_func=lambda k: f"{house(k[0])} · {k[1]}")
    if show:
        fig = go.Figure()
        for i, (h, f) in enumerate(show):
            s = every_month(d[(d["house"] == h) & (d["Fund"] == f)].set_index("Month")["Weight"])
            line(fig, s.index, s, f"{house(h)} · {f}", T.SERIES[i % len(T.SERIES)], hovertemplate="%{x|%b %Y}: %{y:.2f}%<extra></extra>")
        fig.update_yaxes(ticksuffix="%")
        st.plotly_chart(T.polish(fig, height=380, title="Weight in the fund"), width="stretch", key="ph_w", config=T.PLOT_CONFIG)


@st.cache_data(show_spinner=False, max_entries=20)
def _mix(stamp, h, name):
    return past.mix(_fund(stamp, h, name))


def steady(t):
    """The months after the last hole of more than two months: a few stray early months are in the table, and only clutter the picture."""
    n = pd.PeriodIndex(t.index, freq="M").year * 12 + pd.PeriodIndex(t.index, freq="M").month
    cut = max((i for i in range(1, len(n)) if n[i] - n[i - 1] > 3), default=0)
    return t.iloc[cut:] if len(t) - cut >= 12 else t


def ribbons(t, near=1.0):
    """Sector by month by weight, a ribbon per sector: a smooth surface would draw weights between two sectors, and there are none."""
    t = t.reindex([str(p) for p in pd.period_range(t.index.min(), t.index.max(), freq="M")])
    x, fig, names = days(t.index), go.Figure(), list(t.columns)[::-1]                 # the biggest stands at the back, so it hides nothing
    for i, s in enumerate(names):
        z, c = t[s].to_numpy(), T.SERIES[(len(names) - 1 - i) % len(T.SERIES)]
        look = dict(showscale=False, colorscale=[[0, c], [1, c]], x=x, lighting=dict(ambient=.8, diffuse=.35, specular=.04, roughness=.9), contours=dict(x=dict(highlight=False), y=dict(highlight=False), z=dict(highlight=False)))
        said = [[f"{s}<br>{a:%b %Y}: {v:.1f}%" if v == v else "" for a, v in zip(x, z)]] * 2
        fig.add_surface(y=[i - .3, i + .3], z=[z, z], text=said, hoverinfo="text", **look)
        fig.add_surface(y=[i - .3, i - .3], z=[z * 0, z], text=said, hoverinfo="text", opacity=.82, **look)
    ax = dict(backgroundcolor="rgba(0,0,0,0)", gridcolor="rgba(31,27,22,.12)", zeroline=False, title="", tickfont=dict(size=11, color=T.MUTED), showspikes=False)
    fig.update_layout(scene=dict(xaxis=dict(**ax, nticks=7, tickformat="%Y" if len(t) > 30 else "%b %Y"), yaxis=dict(**ax, tickvals=list(range(len(names))), ticktext=["\u2003" * (3 + len(n.split(" & ")[0]) // 4) + n.split(" & ")[0] for n in names]), zaxis=dict(**ax, ticksuffix="%", rangemode="tozero", nticks=5),
                                 aspectmode="manual", aspectratio=dict(x=1.9, y=1.25, z=.62), dragmode="turntable", camera=dict(eye=dict(x=.58 * near, y=-1.55 * near, z=.85 * near), center=dict(x=.08, y=0, z=-.3))))
    return fig


def sectors(stamp, h, f):
    t = _mix(stamp, h, f)
    if len(t) < 12:
        return
    a, b = t.iloc[0], t.iloc[-1]
    g = (b - a).drop("Other sectors", errors="ignore")
    up, down = g.idxmax(), g.idxmin()
    say = [f"{s} {w} from {a[s]:.0f}% to {b[s]:.0f}%" for s, w, ok in ((up, "grew", g[up] >= 1), (down, "shrank", g[down] <= -1)) if ok]
    H.head("How its sectors changed", "share of the fund in each sector, every month on file")
    H.html("<p>" + (f"Since {when(t.index[0])}, {' and '.join(say)}." if say else f"No sector moved by a point between {when(t.index[0])} and {when(t.index[-1])}.") + "</p>")
    phone = "Mobi" in (st.context.headers.get("User-Agent") or "")
    s = steady(t)
    st.plotly_chart(T.polish(ribbons(s.drop(columns="Other sectors", errors="ignore"), 1.9 if phone else 1), height=340 if phone else 480, legend=False), width="stretch", key=f"ph_3d_{h}_{f}", config=T.PLOT_CONFIG)
    H.html('<p class="mu wh-n">Drag to turn it, and hold the pointer on a ribbon to read a month. A gap is a month that is not on file. A company keeps the sector it has today.' + (f" The picture starts in {when(s.index[0])}, when the months on file become regular; the table has the earlier ones." if len(s) < len(t) else "") + "</p>")
    last = t.groupby(t.index.str[:4]).tail(1)
    w = last.T.iloc[:, ::-1]
    w.columns = [when(m) for m in w.columns]
    rupee.dataframe(w.rename_axis("Sector").reset_index(), hide_index=True, width="stretch", column_config={c: num(format="%.1f%%") for c in w.columns})


def a_fund(stamp):
    a, b = st.columns(2)
    h = a.selectbox("Fund house", sorted(past.houses(), key=house), key="ph_house", format_func=house)
    sp = past.spans(h)
    f = b.selectbox("Fund", sorted(sp.index, key=lambda x: (sp["last"][x] != sp["last"].max(), x)), key=f"ph_fund_{h}",
                    format_func=lambda x: f"{x} · {when(sp['first'][x])} to {when(sp['last'][x])}")
    d = _fund(stamp, h, f)
    ms = sorted(d["Month"].unique(), reverse=True)
    a, b = st.columns(2)
    m = a.selectbox("Month", ms, key=f"ph_m_{h}_{f}", format_func=when)
    older = [x for x in ms if x < m]
    c = b.selectbox("Compared with", older, index=min(11, len(older) - 1) if older else None, key=f"ph_c_{h}_{f}_{m}", format_func=when, placeholder="No older month on file")
    now = d[d["Month"] == m]
    H.stat([("Months on file", f"{len(ms)}", f"{when(ms[-1])} to {when(ms[0])}", ""), (f"Stocks in {when(m)}", f"{len(now)}", f"{now['Weight'].sum():.1f}% of the fund in {'the shares it names' if part(h) else 'shares'}", ""),
            ("Ten biggest", f"{now['Weight'].nlargest(10).sum():.1f}%", "of the fund", "")])
    if part(h):
        H.html(f'<p class="mu wh-n">{house(h)} prints only the largest shares of each fund. New and Exited here mean a share came onto that list or left it, not that it was bought or sold out.</p>')
    if c:
        x = past.moves(d, m, c)
        new, out = x[x["What"] == "New"], x[x["What"] == "Exited"]
        H.html(f'<p class="mu wh-n">Between {when(c)} and {when(m)}: {len(new)} stocks came in, {len(out)} went out, {len(x) - len(new) - len(out)} were in both.</p>')
        x = x.assign(Change=(x["Weight_now"] - x["Weight_then"]) * 100).sort_values("Weight_now", ascending=False)
        rupee.dataframe(x[["Company", "What", "Weight_now", "Weight_then", "Change", "Shares_now", "Shares_then"]].rename(columns={
            "Weight_now": when(m), "Weight_then": when(c), "Change": "Change in weight", "Shares_now": f"Shares, {when(m)}", "Shares_then": f"Shares, {when(c)}"}),
            hide_index=True, width="stretch", height=460, column_config={when(m): WEIGHT, when(c): WEIGHT, "Change in weight": H.BPS, f"Shares, {when(m)}": H.QTY, f"Shares, {when(c)}": H.QTY})
        H.html('<p class="mu wh-n">Weights move with prices too, and share counts are as filed: a bonus issue or a split raises them without a purchase.</p>')
    else:
        rupee.dataframe(now.sort_values("Weight", ascending=False)[["Company", "Weight", "Shares"]], hide_index=True, width="stretch", height=460, column_config={"Weight": WEIGHT, "Shares": H.QTY})
    if not part(h):                                                            # ten names cannot show a whole fund's sectors
        sectors(stamp, h, f)
    top = list(now.sort_values("Weight", ascending=False)["Company"])
    names = top + sorted(set(d["Company"]) - set(top))
    show = st.multiselect("Draw these stocks", names, default=names[:5], key=f"ph_s_{h}_{f}", max_selections=8)
    if show:
        fig, span = go.Figure(), sorted(ms)
        for i, co in enumerate(show):
            s = d[d["Company"] == co].set_index("Month")["Weight"].reindex(span)
            s = s if part(h) else s.fillna(0)                                   # on file that month and not in it: 0%, unless only the largest are printed
            line(fig, *zip(*every_month(s).items()), co, T.SERIES[i % len(T.SERIES)], hovertemplate="%{x|%b %Y}: %{y:.2f}%<extra></extra>")
        fig.update_yaxes(ticksuffix="%")
        st.plotly_chart(T.polish(fig, height=380, title="Weight in the fund"), width="stretch", key="ph_fw", config=T.PLOT_CONFIG)


def page():
    H.head("Every month on file", "what each fund held, as far back as its house still publishes · weights and share counts as filed")
    stamp = tuple(past.houses().items())
    if not stamp:
        H.html('<p class="mu">No old months on file yet.</p>')
        return
    of = _on_file(stamp)
    H.lead(f"{len(stamp)} houses on file, month by month back to {when(of.index[0])}. Look up a stock to see who owned it when, or a fund to see what it held.")
    H.stat([("Oldest month", when(of.index[0]), H.many(int(of.iloc[0].notna().sum()), "house"), ""), ("Months", f"{len(of)}", f"to {when(of.index[-1])}", ""), ("Houses", f"{len(stamp)}", "life insurers and pension funds too", "")])
    st.write("")
    (a_fund if st.segmented_control("Look up", ["A stock", "A fund"], default="A stock", key="ph_kind", label_visibility="collapsed") == "A fund" else a_stock)(stamp)
