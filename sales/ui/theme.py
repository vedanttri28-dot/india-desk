"""The look of the Sales half: one CSS injection and one Plotly style.

The same ground, type and colours as the title page and the Equities half (equities/web/assets/one.css).
  Ground     near black, panels one step lighter, thin lines instead of boxes
  Selected   silver. There is no accent colour and no colour per fund house
  Meaning    calm green is bought or up, calm red is sold or down, and nothing else is green or red
  Type       Archivo only: wide for a page's headline, normal for reading, tabular figures
  Motion     only what answers a click. Nothing loops, glows or lifts

Streamlit 1.68 puts a `st-key-<key>` class on every keyed element, which is
how the nav, the clickable cards and the pills are styled.
"""
from __future__ import annotations

import functools
import os

import plotly.graph_objects as go

import streamlit as st

# ── ground and ink ─────────────────────────────────────────────────────────
BG = "#10141A"
CARD = "#171C23"
RAISED = "#212831"
INK = "#ECEEF0"
MUTED = "#BCC3CA"
DIM = "#98A1AA"
HAIR = "#2B333D"
HAIR_SOFT = "#222933"
# ── meaning ─────────────────────────────────────────────────────────────────
NAVY = "#7FAAD0"         # the first chart series, and links
GOLD = "#BCC3CA"         # the quiet label tone. The old names stay so no page has to change
GOLD_FILL = "#6DB7B3"
GOLD_SOFT = "rgba(188,195,202,.10)"
BLUE = NAVY
GREEN = "#74B896"
RED = "#DB8A82"
SIDEBAR_W = 272
TOPBAR_H = 56

# Chart series, all of one lightness so no line shouts
SERIES = [NAVY, "#C297BC", "#6DB7B3", "#A79DD9", "#C9A08A", "#8FB573", "#98A1AA", "#D3A7B4"]
CAP_COLORS = {"Large": NAVY, "Mid": GOLD_FILL, "Small": "#A79DD9", "Unlisted / Other": "#5C6772"}
CAP_BUCKETS = ("Large", "Mid", "Small", "Unlisted / Other")      # the only order the cap donut is ever drawn in


def cap_donut(mix):
    """The cap-mix donut for every house and page. Buckets always Large -> Mid -> Small -> Unlisted / Other with
    missing ones as 0 (a zero slice keeps its place, so the others never shift), colour by bucket name not
    position, Large starting at 12 o'clock going clockwise, and no transition between months or houses."""
    import pandas as pd
    import plotly.graph_objects as pgo
    m = pd.Series(mix, dtype=float).groupby(level=0).sum()
    extra = sorted(k for k in m.index if k not in CAP_BUCKETS)       # Cash, Debt... appended in a fixed order
    m = m.reindex(list(CAP_BUCKETS) + extra).fillna(0.0)
    fig = pgo.Figure(pgo.Pie(labels=list(m.index), values=list(m.values), hole=.72, sort=False, direction="clockwise",
                             rotation=0, textinfo="none", ids=list(m.index),
                             marker=dict(colors=[CAP_COLORS.get(c, "#98A1AA") for c in m.index],
                                         line=dict(color="#10141A", width=3)),
                             hovertemplate="%{label}: %{value:.1f}%<extra></extra>"))
    fig.update_layout(transition=dict(duration=0), uirevision="cap-donut",
                      legend=dict(traceorder="normal", orientation="h", y=-0.05, x=0.5, xanchor="center"))
    return fig

SANS = "Archivo, 'Segoe UI', system-ui, sans-serif"
SERIF = MONO = SANS                                       # one typeface; figures line up because they are tabular
PLOT_FONT = "Archivo, Segoe UI, sans-serif"
EASE = "cubic-bezier(0.22, 1, 0.36, 1)"

CSS = f"""
<style>
@font-face {{ font-family: Archivo; src: url(app/static/archivo-latin.woff2) format('woff2'); font-weight: 100 900; font-stretch: 62% 125%; font-display: swap; }}

:root {{
  --bg:{BG}; --card:{CARD}; --raised:{RAISED}; --ink:{INK}; --muted:{MUTED}; --dim:{DIM};
  --hair:{HAIR}; --hair-soft:{HAIR_SOFT}; --navy:{NAVY}; --gold:{GOLD}; --gold-fill:{GOLD_FILL};
  --gold-soft:{GOLD_SOFT}; --green:{GREEN}; --red:{RED};
  --serif:{SERIF}; --sans:{SANS}; --mono:{MONO}; --ease:{EASE};
}}

/* ── 1. Reset ─────────────────────────────────────────────────────────── */
html, body, .stApp, [data-testid="stAppViewContainer"] {{
  background: var(--bg) !important; color: var(--ink); font-family: var(--sans); font-size: 15px;
  font-feature-settings: "tnum" 1, "lnum" 1;
}}
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], [data-testid="stHeaderActionElements"] {{ display:none !important; }}
/* Streamlit's own header strip swallowed clicks on the tabs: removed. */
header[data-testid="stHeader"], .stAppHeader {{ display: none !important; pointer-events: none !important; }}
[data-testid="stMainBlockContainer"], .block-container {{
  max-width: 1600px !important; padding: 0 32px 64px 32px !important;
}}
h1, h2, h3, h4 {{ font-family: var(--serif) !important; color: var(--ink) !important;
  font-weight: 400 !important; letter-spacing: 0; }}
p, li, label, span, div {{ font-family: var(--sans); }}
a {{ color: var(--navy) !important; text-decoration-color: rgba(127,170,208,.3); text-underline-offset: 3px; }}
a:hover {{ text-decoration-color: var(--navy); }}
::selection {{ background: rgba(127,170,208,.14); }}
.num, td.num, .mono {{ font-family: var(--mono); font-variant-numeric: tabular-nums; }}

/* ── 2. No Streamlit boxes ────────────────────────────────────────────── */
[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stVerticalBlock"],
[data-testid="stHorizontalBlock"], [data-testid="stColumn"], [data-testid="stElementContainer"],
[data-testid="stPlotlyChart"], [data-testid="stMarkdownContainer"], [data-testid="stForm"] {{
  border: none !important; background: transparent !important; box-shadow: none !important;
}}
[data-testid="stExpander"] details {{ border: none !important; background: transparent !important;
  border-bottom: 1px solid var(--hair) !important; border-radius: 0 !important; }}
[data-testid="stExpander"] summary {{ padding: 12px 0 !important; color: var(--muted) !important; }}
[data-testid="stExpander"] summary:hover {{ color: var(--ink) !important; }}
[data-testid="stExpander"] summary p {{ font-size: .87rem !important; }}
[data-testid="stExpanderDetails"] {{ padding: 4px 0 16px 0 !important; }}
hr {{ border-color: var(--hair) !important; }}

/* ── 3. Sidebar rail ──────────────────────────────────────────────────── */
section[data-testid="stSidebar"] {{
  width:{SIDEBAR_W}px !important; min-width:{SIDEBAR_W}px !important; max-width:{SIDEBAR_W}px !important;
  background: var(--card) !important; border-right: 1px solid var(--hair) !important;
}}
section[data-testid="stSidebar"] > div {{ background: transparent !important; }}
[data-testid="stSidebarCollapseButton"], [data-testid="stExpandSidebarButton"],
[data-testid="stSidebarResizeHandle"], div[data-testid="stSidebarHeader"] {{ display:none !important; }}
[data-testid="stSidebarUserContent"] {{ padding: 24px 20px 32px 20px !important; }}
.rail-h {{ font-family: var(--serif); color: var(--ink); font-size: 1.3rem; margin: 0; }}
.rail-sub {{ color: var(--dim); font-size: .8rem; margin: 4px 0 20px 0; }}
.rail-k {{ color: var(--muted); font-size: .8rem; margin: 24px 0 8px 0; }}
.rail-live {{ white-space: nowrap; display:flex; align-items:center; gap: 8px; font-family: var(--mono); font-size: .75rem;
  color: var(--green); margin: 0 0 8px 0; }}

/* ── 4. Header: tabs + brand (normal flow, sticky; never position:fixed) ── */
/* the wrapper sticks, not the bar inside it: a wrapper exactly as tall as its bar scrolls away and takes the bar along */
[data-testid="stLayoutWrapper"]:has(> .st-key-top_head) {{ position: sticky; top: 0; z-index: 50; }}
.dk-fold-all, .dk-side {{ cursor: pointer; white-space: nowrap; font-size: .8rem; opacity: .9; border: 1px solid currentColor;
  border-radius: 999px; padding: 5px 12px; }}
.dk-fold-all:hover {{ opacity: 1; }}
.st-key-top_head p:has(> .dk-fold-all) {{ white-space: nowrap; margin: 0; }}
.dk-side {{ display: none; margin-right: 6px; }}
.st-key-top_head .dk-fold-all, .st-key-top_head .dk-side {{ color: #fff !important; }}
[data-dk-hide] {{ display: none !important; }}
.sec, .lp-sec {{ cursor: pointer; }}
.lp-sec::after {{ margin-left: auto; }}
.sec::after, .lp-sec::after {{ content: "−"; font-family: var(--mono); font-size: 1.1rem; line-height: 1; color: var(--muted); align-self: center;
  width: 26px; height: 26px; display: inline-flex; align-items: center; justify-content: center; border: 1px solid var(--hair);
  border-radius: 50%; flex: none; }}
.sec.dk-shut::after, .lp-sec.dk-shut::after {{ content: "+"; }}
.sec:hover::after, .lp-sec:hover::after {{ color: var(--ink); border-color: var(--ink); }}
.sec.dk-shut {{ margin: 14px 0 0 0; }}
.sec:focus-visible, .lp-sec:focus-visible, .dk-fold-all:focus-visible, .dk-side:focus-visible {{ outline: 2px solid var(--navy); outline-offset: 3px; }}
@media (max-width: 768px) {{                      /* the width at which Streamlit tucks the sidebar away */
  [data-testid="stSidebarCollapseButton"], div[data-testid="stSidebarHeader"] {{ display: flex !important; visibility: visible !important; }}
  .dk-side {{ display: inline-block; }}
  [data-testid="stMainBlockContainer"], .block-container {{ padding: 0 16px 48px 16px !important; }}
  .stApp div.st-key-top_head {{ margin: 0 -16px !important; min-width: calc(100% + 32px) !important; width: calc(100% + 32px) !important;
    min-height: 50px !important; padding: 0 10px 0 0 !important; gap: 0 8px !important; }}
  .stApp div.st-key-top_head div.st-key-top_find {{ padding: 0 6px 8px 16px; box-sizing: border-box; }}
  .tape {{ margin: 0 -16px 16px -16px; padding: 8px 16px; }}
  /* one line of tabs that slides sideways, always in reach of the thumb */
  .st-key-top_head > div:not(:has(.dk-fold-all)) {{ min-width: 0 !important; flex: 1 1 0 !important; }}
  .st-key-top_nav {{ flex-wrap: nowrap !important; overflow-x: auto; scrollbar-width: none; padding-left: 16px; width: 100% !important; }}
  .st-key-top_nav::-webkit-scrollbar {{ display: none; }}
  .st-key-top_head > div:has(.dk-brand) {{ display: none !important; }}
  .dk-fold-all, .dk-side {{ font-size: .72rem; padding: 4px 9px; }}
  .st-key-top_head > div:has(.dk-fold-all) {{ flex: none !important; }}
  .st-key-top_head p .dk-fold-all {{ font-size: 0; padding: 0; width: 28px; height: 28px; display: inline-flex; align-items: center; justify-content: center; vertical-align: middle; }}
  .dk-fold-all::after {{ content: attr(data-sign); font-size: .9rem; font-weight: 700; }}
  .sec {{ flex-wrap: wrap; margin-top: 28px; }}
  .sec h2, .lp-sec h3 {{ font-size: 1.2rem !important; flex: 1; }}
  .lp-sec {{ flex-wrap: wrap; }}
  .sec .cap, .lp-sec .m {{ order: 3; flex-basis: 100%; max-width: 100%; margin-left: 0; text-align: left; }}
}}
.st-key-top_head {{
  margin: 0 -32px 0 -32px !important; padding: 0 32px !important;
  min-height: {TOPBAR_H}px; width: calc(100% + 64px) !important;
  background: rgba(16,20,26,.96) !important; border-bottom: 1px solid var(--hair) !important;
  display: flex !important; flex-direction: row !important; align-items: center !important;
  justify-content: space-between !important; flex-wrap: wrap; gap: 8px 24px !important;
}}
.st-key-top_head > div {{ width: auto !important; }}
/* the search box: its own line under the tabs, the same on every page, always on screen */
.stApp div.st-key-top_head > div:has(.st-key-top_find) {{ flex: 1 0 100% !important; width: 100% !important; order: 9; }}
.stApp div.st-key-top_find, .stApp div.st-key-top_find > div, .stApp div.st-key-top_find [data-testid="stSelectbox"] {{ width: 100% !important; }}
.stApp div.st-key-top_find {{ padding: 0 0 10px 0; }}
.stApp .st-key-top_find .react-aria-ComboBox > div {{ background: #171C23 url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='none' stroke='%2398A1AA' stroke-width='1.6' stroke-linecap='round'%3E%3Ccircle cx='7' cy='7' r='4.6'/%3E%3Cpath d='m10.6 10.6 3.4 3.4'/%3E%3C/svg%3E") no-repeat 12px center !important; padding-left: 28px !important; }}
/* Streamlit pins block width to 100%, which undid the -32px bleed on the right: min-width wins over width */
.st-key-top_head {{ min-width: calc(100% + 64px) !important; max-width: none !important; box-sizing: border-box !important; }}
/* the brand's wrapper was 9px tall, so the text hung below the tab labels' centre line */
.st-key-top_head [data-testid="stElementContainer"] {{ height: auto !important; display: flex; align-items: center; }}
.st-key-top_head [data-testid="stMarkdownContainer"] {{ margin-bottom: 0 !important; }}
.st-key-top_head [data-testid="stMarkdown"], .st-key-top_head [data-testid="stMarkdown"] > div {{ height: auto !important; min-height: 0 !important; }}
.st-key-top_head [data-testid="stMarkdownContainer"] p.dk-brand {{ margin: 0 !important; line-height: 1.2; }}
.dk-brand {{ font-family: var(--serif); color: var(--ink); font-size: 1.05rem; white-space: nowrap; margin: 0; }}
.dk-brand .sep {{ color: var(--dim); margin: 0 12px; }}
.dk-brand .sub {{ font-family: var(--sans); font-size: .8rem; color: var(--muted); }}
.st-key-top_nav {{ display:flex !important; flex-direction: row !important; flex-wrap: wrap;
  gap: 2px !important; width: auto !important; align-items: center; }}
.st-key-top_nav > div {{ width: auto !important; }}
.st-key-top_nav button {{
  background: transparent !important; border: none !important; border-radius: 0 !important;
  box-shadow: none !important; padding: 16px 8px 14px 8px !important; min-height: 0 !important;
  border-bottom: 2px solid transparent !important; cursor: pointer !important;
  transition: color .16s var(--ease), border-color .16s var(--ease);
}}
.st-key-top_nav button p {{ font-family: var(--sans) !important; font-size: .9rem !important;
  color: var(--muted); font-weight: 500; white-space: nowrap; letter-spacing: 0; }}
.st-key-top_nav button:hover {{ border-bottom-color: var(--hair) !important; }}
.st-key-top_nav button:hover p {{ color: var(--ink); }}
.st-key-top_nav button[data-testid="stBaseButton-primary"] {{ border-bottom-color: var(--ink) !important; }}
.st-key-top_nav button[data-testid="stBaseButton-primary"] p {{ color: var(--ink) !important; }}
@media (max-width: 1500px) {{ .dk-brand {{ display: none; }} }}

/* ── 5. Tape (every page) ─────────────────────────────────────────────── */
.tape {{ display:flex; align-items:center; gap: 16px; margin: 0 -32px 24px -32px; padding: 8px 32px;
  border-bottom: 1px solid var(--hair); background: var(--card); font-family: var(--mono); font-size: .78rem; }}
.tp-live {{ display:flex; align-items:center; gap: 8px; color: var(--green); white-space: nowrap; }}
.tp-live.off {{ color: var(--red); }}
.tp-i {{ display:inline-flex; gap: 8px; align-items: baseline; }}
.tp-i b {{ font-family: var(--sans); font-weight: 500; color: var(--muted); font-size: .76rem; }}
.tp-p {{ color: var(--ink); }}
.tp-t {{ color: var(--dim); white-space: nowrap; }}
.marquee {{ overflow-x: auto; scrollbar-width: none; flex: 1; mask-image: linear-gradient(90deg, transparent, #000 3%, #000 97%, transparent); }}
.marquee .track {{ display: inline-flex; gap: 32px; white-space: nowrap; }}
.note.measure {{ background: var(--card); border-left: 3px solid var(--gold, #BCC3CA); padding: 8px 12px;
  border-radius: 0 8px 8px 0; margin: 6px 0 18px; }}
.pf-h {{ font-size: 1.15rem; margin: 2px 0 10px; }}
.pf-h span {{ font-size: .8rem; color: var(--dim); font-weight: 400; margin-left: 8px; }}
.ot-key {{ display: flex; flex-wrap: wrap; gap: 6px 22px; padding: 10px 14px; margin: 6px 0 14px; background: var(--card);
  border: 1px solid var(--hair); border-radius: 10px; font-size: .8rem; color: var(--muted); }}
.ot-key b {{ color: var(--ink); font-weight: 600; margin-right: 4px; }}
.ot-key i {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin: 0 4px 0 6px; vertical-align: -1px; }}
.ot-key i.g {{ background: #74B896; }} .ot-key i.r {{ background: #DB8A82; }}
.about-box {{ background: var(--card); border-radius: 12px; padding: 14px 18px; margin: 4px 0 16px;
  box-shadow: 0 0 0 1px rgba(236,238,240,.07), 0 1px 2px rgba(236,238,240,.05); }}
.about-box p {{ margin: 0 0 6px; line-height: 1.55; color: var(--ink); text-wrap: pretty; }}
.about-box span {{ font-size: .72rem; color: var(--dim); }}
@media (prefers-reduced-motion: reduce) {{ .marquee .track {{ animation: none; }} }}
.live-dot {{ width: 6px; height: 6px; border-radius: 50%; background: var(--green); flex: 0 0 6px;
  display: inline-block; }}

/* ── 6. Page titles, sections (signature: mono numerals) ──────────────── */
.page-h {{ font-family: var(--serif); font-size: 2.4rem; color: var(--ink); margin: 8px 0 4px 0; line-height: 1.1;
  font-weight: 400; letter-spacing: 0; }}
.page-h em {{ color: var(--ink); font-style: italic; }}
.page-sub {{ color: var(--muted); font-size: .87rem; margin-bottom: 20px; }}
.sec {{ display:flex; align-items:baseline; gap: 12px; margin: 48px 0 16px 0; padding-top: 12px;
  border-top: 1px solid var(--ink); }}
.sec .no {{ font-family: var(--mono); font-size: .8rem; color: var(--gold); }}
.sec h2 {{ font-size: 1.45rem !important; margin: 0 !important; padding: 0 !important; line-height: 1.2 !important; }}
.sec .rule {{ display: none; }}
.sec .cap {{ color: var(--dim); font-size: .8rem; margin-left: auto; text-align: right; max-width: 60%; }}
.col-k {{ color: var(--muted); font-size: .8rem; font-weight: 500; margin: 0 0 8px 0; padding-bottom: 8px;
  border-bottom: 1px solid var(--hair); }}
.col-k .mu {{ font-family: var(--mono); margin-left: 4px; }}
.note {{ color: var(--dim); font-size: .8rem; line-height: 1.55; }}
.up {{ color: var(--green) !important; }} .dn {{ color: var(--red) !important; }}
.gd {{ color: var(--gold) !important; }} .mu {{ color: var(--dim) !important; }}

/* ── 7. Masthead (Command Centre) ─────────────────────────────────────── */
.mast {{ display:flex; justify-content: space-between; align-items: flex-end; gap: 32px;
  padding: 8px 0 20px 0; border-bottom: 1px solid var(--hair); }}
.kicker {{ font-size: .8rem; color: var(--muted); margin-bottom: 8px; }}
.mast-h {{ font-family: var(--serif) !important; font-size: 3.4rem !important; line-height: 1.04 !important;
  margin: 0 !important; padding: 0 !important; letter-spacing: 0; }}
.mast-h em {{ font-style: italic; padding-right: .14em; }}  /* the italic overhang ate the space before the year */
.mast-sub {{ color: var(--muted); font-size: .87rem; margin-top: 12px; }}
.mast-r {{ display:flex; flex-direction: column; align-items: flex-end; gap: 8px; font-size: .8rem; }}
.mh-st {{ display:flex; align-items:center; gap: 8px; color: var(--muted); }}
.mh-st.closed .live-dot, .mh-st.pre .live-dot {{ background: var(--dim); animation: none; }}
.mh-time {{ font-family: var(--mono); font-size: 1.6rem; color: var(--ink); }}
.mh-chk {{ font-size: .8rem; }} .mh-chk.ok {{ color: var(--green); }} .mh-chk.bad {{ color: var(--red); }}

/* Market pulse */
.lead {{ font-family: var(--serif); font-size: 1.25rem; line-height: 1.5; color: var(--ink); margin: 0 0 20px 0; }}
.lead b {{ font-family: var(--mono); font-weight: 400; font-size: 1.05rem; }}
.st-key-top_keep_place {{ position: absolute; width: 0; height: 0; overflow: hidden; }}  /* script-only frame */
.gapnote {{ margin: 6px 0 14px; padding: 8px 12px; border-left: 3px solid #BCC3CA; background: rgba(188,195,202,.07);
  border-radius: 4px; font-size: 13px; }}
.gapnote summary {{ cursor: pointer; color: var(--ink); }}
.gapnote ul {{ margin: 6px 0 0 18px; padding: 0; columns: 2; column-gap: 28px; }}
.gapnote li {{ margin: 2px 0; color: var(--muted); break-inside: avoid; }}
.board ul, .themes, .wire, .alerts, .also {{ list-style: none; margin: 0; padding: 0; }}
.board li {{ display:grid; grid-template-columns: minmax(0,1fr) auto 64px; gap: 8px; align-items: baseline;
  padding: 8px 0; border-bottom: 1px solid var(--hair-soft); font-size: .87rem; }}
.board li span {{ color: var(--muted); white-space: normal; overflow-wrap: anywhere; line-height: 1.25; }}  /* wrap, never cut a name */
.board li b {{ font-family: var(--mono); font-weight: 400; color: var(--ink); text-align: right; }}
.board li em {{ font-family: var(--mono); font-style: normal; text-align: right; }}

/* The wire */
.wire li {{ display:grid; grid-template-columns: 40px minmax(0,1fr); gap: 12px; padding: 12px 0;
  border-bottom: 1px solid var(--hair-soft); }}
.wire a {{ color: var(--ink) !important; text-decoration: none; font-size: .93rem; line-height: 1.45; }}
.wire a:hover {{ text-decoration: underline; text-decoration-color: var(--hair); }}
.nw-t {{ font-family: var(--mono); font-size: .75rem; color: var(--dim); padding-top: 2px; }}
.nw-m {{ display:flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 4px; }}
.nw-s {{ font-size: .75rem; color: var(--dim); }}
.tag {{ font-size: .72rem; padding: 2px 6px; border-radius: 4px; border: 1px solid var(--hair); color: var(--muted); }}
.tag.co {{ color: var(--navy); border-color: rgba(127,170,208,.25); }}
.themes li {{ display:flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid var(--hair-soft);
  font-size: .87rem; color: var(--muted); }}
.themes li b {{ font-family: var(--mono); font-weight: 400; color: var(--ink); }}
.innews {{ margin: 16px 0; padding: 16px 20px; background: var(--card); border: 1px solid var(--hair); border-radius: 12px; }}
.innews li.plr {{ grid-template-columns: 96px minmax(0,1fr) auto; }} .innews li.plr .nw-t {{ white-space: nowrap; }}
.innews ul {{ list-style: none; margin: 8px 0; padding: 0; }}
.innews li {{ display:grid; grid-template-columns: 40px minmax(0,1fr) auto; gap: 12px; padding: 8px 0;
  border-bottom: 1px solid var(--hair-soft); font-size: .9rem; }}
.innews li a {{ color: var(--ink) !important; text-decoration: none; }}
.in-k {{ display:flex; align-items:center; gap: 8px; font-size: .8rem; color: var(--green); font-weight: 500; }}

/* Call of the day (feature) + stacked modules */
.feature {{ background: var(--card); border: 1px solid var(--hair); border-radius: 16px; padding: 28px 32px; height: 100%; }}
.ft-top {{ display:flex; justify-content: space-between; align-items: baseline; }}
.ft-k {{ font-family: var(--mono); font-size: .78rem; color: var(--gold); }}
.ft-urg {{ font-size: .8rem; color: var(--muted); }} .ft-urg b {{ font-family: var(--mono); font-weight: 500;
  font-size: 1.3rem; color: var(--ink); margin-right: 4px; }}
.ft-nm {{ font-family: var(--serif); font-size: 3rem; line-height: 1.05; margin: 16px 0 8px 0; letter-spacing: 0; }}
.ft-meta {{ color: var(--muted); font-size: .87rem; }}
.ft-acts {{ display:flex; gap: 32px; margin: 20px 0; font-size: .95rem; }}
.ft-acts span {{ display:block; font-size: .78rem; color: var(--dim); margin-bottom: 4px; }}
.ft-why {{ font-family: var(--serif); font-size: 1.2rem; line-height: 1.5; color: var(--ink);
  border-left: 2px solid #4A5460; padding-left: 16px; }}
.stack {{ display:grid; grid-template-columns: 1fr 1fr; border-top: 1px solid var(--hair); border-left: 1px solid var(--hair);
  margin-bottom: 20px; }}
.mod {{ display:flex; flex-direction: column; gap: 4px; padding: 16px 20px; border-right: 1px solid var(--hair);
  border-bottom: 1px solid var(--hair); min-width: 0; }}
.mod-k {{ font-size: .78rem; color: var(--muted); }}
.mod-v {{ font-family: var(--serif); font-size: 1.6rem; line-height: 1.15; overflow-wrap: anywhere; }}
.mod-s {{ font-size: .78rem; color: var(--dim); }}
.also li {{ display:grid; grid-template-columns: 28px auto 40px; gap: 4px 12px; padding: 8px 0;
  border-bottom: 1px solid var(--hair-soft); align-items: baseline; }}
.also .no {{ font-family: var(--mono); font-size: .78rem; color: var(--gold); }}
.also b {{ font-weight: 500; }} .also em {{ font-family: var(--mono); font-style: normal; color: var(--muted); text-align: right; }}
.also .mu {{ grid-column: 2 / 4; font-size: .8rem; }}
.st-key-ft_go {{ gap: 8px !important; margin-top: 12px; }}

/* Alerts */
.alerts li {{ display:flex; flex-direction: column; gap: 2px; padding: 8px 0 8px 12px; border-left: 2px solid var(--dim);
  margin-bottom: 8px; font-size: .87rem; }}
.alerts li.hot {{ border-left-color: var(--red); }} .alerts li.warm {{ border-left-color: #4A5460; }}
.alerts li span {{ color: var(--dim); font-size: .8rem; }}

/* ── 8. Cards and stats ───────────────────────────────────────────────── */
.glass {{ background: var(--card); border: 1px solid var(--hair); border-radius: 12px; padding: 20px;
  display: flex; flex-direction: column; justify-content: space-between; height: 100%; box-sizing: border-box;
  transition: border-color .16s var(--ease); }}
.glass:hover {{ border-color: rgba(236,238,240,.2); }}
.kpi-row, .call-row, .quad-row {{ display: grid !important; gap: 12px; align-items: stretch; grid-auto-rows: 1fr;
  grid-template-columns: repeat(var(--n, 4), minmax(0, 1fr)); margin: 4px 0 12px 0; }}
.kpi-row.k3 {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}   /* half a page wide: six in a row would be unreadable */
.kpi-row > .glass, .call-row > .glass, .quad-row > .glass {{ min-width: 0; height: 100%; }}
@media (max-width: 1100px) {{ .kpi-row, .kpi-row.k3, .call-row, .quad-row {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
.kpi .l {{ font-size: .8rem; color: var(--muted); min-height: 1.1em; }}
.kpi .v {{ font-family: var(--mono); font-size: 1.75rem; line-height: 1.15; margin-top: 8px; color: var(--ink);
  font-weight: 400; white-space: normal; }}
.kpi .v.sm {{ font-size: 1.35rem; }}
.kpi .v.long {{ font-family: var(--serif); font-size: 1rem; line-height: 1.25; overflow-wrap: anywhere; }}
.kpi .s {{ font-size: .8rem; color: var(--dim); margin-top: 8px; line-height: 1.45; flex: 1 1 auto; }}
.kpi svg {{ display:block; margin-top: auto !important; padding-top: 8px; }}
.glass, .glass * {{ overflow-wrap: anywhere; word-break: normal; }}

/* Legacy call cards (Explorer, X-Ray) */
.call {{ min-height: 280px; }}
.call .top {{ display:flex; justify-content:space-between; align-items:baseline; }}
.call .rank {{ font-family: var(--mono); font-size: .78rem; color: var(--gold); }}
.call .urg {{ font-family: var(--mono); font-size: 1.3rem; color: var(--ink); }}
.call .urg small {{ font-family: var(--sans); font-size: .75rem; color: var(--dim); margin-left: 4px; }}
.call .nm {{ font-family: var(--serif); font-size: 1.6rem; margin: 8px 0 4px 0; color: var(--ink); }}
.call .meta {{ font-size: .8rem; color: var(--muted); }}
.call .meta.bm {{ color: var(--muted); margin-top: 2px; }}
.call .acts {{ display:flex; gap: 20px; margin: 16px 0 12px 0; }}
.call .act .k {{ font-size: .78rem; color: var(--dim); }}
.call .act .x {{ font-size: .9rem; margin-top: 4px; }}
.call .why {{ font-family: var(--serif); font-size: 1rem; line-height: 1.5; color: var(--ink);
  border-left: 2px solid #4A5460; padding-left: 12px; margin-top: auto;
  display: -webkit-box; -webkit-line-clamp: 4; -webkit-box-orient: vertical; overflow: hidden; }}
.call .go {{ display: none; }}
.st-key-callgo [data-testid="stHorizontalBlock"] {{ gap: 12px !important; }}

/* Quadrant cards under the skill matrix */
.quad .qn {{ font-family: var(--serif); font-size: 1.15rem; }}
.quad .qp {{ color: var(--muted); font-size: .8rem; margin: 8px 0 12px 0; line-height: 1.45; }}
.quad .qf {{ flex: 1 1 auto; font-size: .82rem; color: var(--ink); line-height: 1.6; }}
.quad-key {{ display:flex; flex-wrap: wrap; gap: 8px 20px; margin: 0 0 8px 0; font-size: .8rem; color: var(--muted); }}
.quad-key i {{ display:inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: 8px; }}
.quad-key em {{ color: var(--dim); font-style: normal; margin-left: 4px; }}

/* Pills / badges: small radius, quiet */
.pills {{ display:grid; grid-template-columns: repeat(3, minmax(0, 1fr)); grid-auto-rows: 1fr; gap: 12px; }}
.pill {{ display:inline-flex; align-items:center; gap: 8px; padding: 8px 12px; border-radius: 8px;
  background: var(--card); border: 1px solid var(--hair); font-size: .84rem; }}
.pill .tag {{ font-family: var(--mono); font-size: .72rem; padding: 2px 6px; border-radius: 4px; }}
.pill.pitch .tag {{ background: rgba(116,184,150,.1); color: var(--green); }}
.pill.warn .tag {{ background: rgba(219,138,130,.1); color: var(--red); }}
.pill .n {{ color: var(--ink); font-weight: 500; }} .pill .d {{ color: var(--muted); font-size: .8rem; }}
.pill .why {{ display:block; color: var(--dim); font-size: .76rem; margin-top: 2px; }}
.whyline {{ color: var(--muted); font-size: .84rem; margin: 8px 0 4px 0; }}
.whyline .wl {{ font-family: var(--mono); font-size: .72rem; color: var(--gold); border: 1px solid var(--gold-soft);
  border-radius: 4px; padding: 2px 6px; margin-right: 8px; }}
.badge {{ display:inline-block; font-family: var(--mono); font-size: .72rem; padding: 2px 8px; border-radius: 4px;
  vertical-align: middle; border: 1px solid transparent; }}
.b-buy {{ background: rgba(116,184,150,.08); color: var(--green); border-color: rgba(116,184,150,.25); }}
.b-sell {{ background: rgba(219,138,130,.08); color: var(--red); border-color: rgba(219,138,130,.25); }}
.b-hold {{ background: var(--gold-soft); color: var(--gold); border-color: rgba(188,195,202,.25); }}
.b-na {{ background: var(--raised); color: var(--muted); }}

/* Hit / miss rows */
.hm {{ display:flex; justify-content:space-between; align-items:center; padding: 12px 4px;
  border-bottom: 1px solid var(--hair-soft); }}
.hm .ic {{ font-size: .95rem; width: 24px; }}
.hm .n {{ font-weight: 500; }} .hm .d {{ color: var(--dim); font-size: .8rem; margin-top: 4px; }}
.hm .v {{ font-family: var(--mono); font-size: 1.05rem; text-align:right; }}
.hm .v small {{ display:block; font-family: var(--sans); font-size: .72rem; color: var(--dim); }}

/* ── 9. Ledger tables ─────────────────────────────────────────────────── */
.lux-wrap {{ max-height: 640px; overflow: auto; border-top: 1px solid var(--ink); margin-bottom: 14px; }}
table.lux {{ border-collapse: collapse; width: 100%; font-size: .87rem; }}
table.lux th {{ position: sticky; top: 0; z-index: 2; background: var(--bg); color: var(--muted);
  font-weight: 500; font-size: .78rem; text-align: right; padding: 12px 8px 8px 8px; vertical-align: bottom;
  border-bottom: 1px solid var(--hair); white-space: normal; min-width: 56px; letter-spacing: 0; text-transform: none; }}
table.lux th[title] {{ cursor: help; text-decoration: underline dotted var(--dim); text-underline-offset: 4px; }}
table.lux th:first-child, table.lux td:first-child {{ text-align: left; }}
table.lux td {{ padding: 11px 8px; border-bottom: 1px solid var(--hair-soft); text-align: right; white-space: nowrap;
  color: var(--ink); font-family: var(--mono); font-size: .84rem; }}
table.lux td:first-child {{ font-family: var(--sans); font-size: .87rem; }}
table.lux tbody tr:hover td {{ background: rgba(236,238,240,.03); }}
table.lux td.co {{ font-weight: 500; }}
table.lux td.co small {{ display:block; color: var(--dim); font-size: .76rem; font-weight: 400; margin-top: 2px;
  white-space: normal; }}
[data-testid="stDataFrame"], [data-testid="stDataEditor"] {{ border: none !important; border-top: 1px solid var(--ink) !important;
  border-radius: 0 !important; }}

/* Call sheet tables */
.cs-wrap {{ max-height: 760px; }}
table.cs td {{ vertical-align: top; }}
table.cs tr.cs-sec td {{ background: var(--raised) !important; font-family: var(--sans); font-size: .84rem;
  padding: 8px 12px; color: var(--muted); }}
table.cs tr.cs-sec td .gd {{ font-family: var(--serif); font-size: 1rem; }}
.cs-co {{ color: var(--ink); font-weight: 500; font-family: var(--sans); }}
.cs-why {{ color: var(--muted); font-size: .8rem; margin-top: 4px; line-height: 1.4; max-width: 520px;
  font-family: var(--sans); white-space: normal; }}
.cs-sub {{ color: var(--dim); font-size: .76rem; margin-top: 2px; font-family: var(--sans); }}
.gapbar {{ position: relative; width: 120px; height: 8px; background: var(--raised); border-radius: 2px;
  display: inline-block; vertical-align: middle; margin-right: 8px; }}
.gapbar .mid {{ position: absolute; left: 50%; top: -2px; bottom: -2px; width: 1px; background: var(--muted); }}
.gapbar b {{ position: absolute; top: 0; bottom: 0; border-radius: 2px; }}
.ask {{ display: inline-block; font-family: var(--mono); font-size: .72rem; padding: 2px 8px; border-radius: 4px;
  white-space: nowrap; border: 1px solid transparent; }}
.b-ask-buy {{ background: rgba(116,184,150,.1); color: var(--green); border-color: rgba(116,184,150,.3); }}
.b-ask-acc {{ background: rgba(116,184,150,.05); color: var(--green); border-color: rgba(116,184,150,.2); }}
.b-ask-hold {{ background: var(--gold-soft); color: var(--gold); border-color: rgba(188,195,202,.25); }}
.b-ask-red {{ background: rgba(219,138,130,.05); color: var(--red); border-color: rgba(219,138,130,.2); }}
.b-ask-sell {{ background: rgba(219,138,130,.1); color: var(--red); border-color: rgba(219,138,130,.3); }}
.b-ask-avoid {{ background: transparent; color: var(--muted); border-color: var(--hair); }}

/* ── 10. Live quote strip ─────────────────────────────────────────────── */
.quote {{ display:flex; flex-wrap: wrap; align-items:center; gap: 12px 24px; padding: 12px 0; margin: 0 0 16px 0;
  border-top: 1px solid var(--hair); border-bottom: 1px solid var(--hair); font-size: .87rem; }}
.q-k {{ font-family: var(--mono); font-size: .78rem; color: var(--muted); }}
.q-px {{ font-family: var(--mono); font-size: 1.5rem; color: var(--ink); }}
.q-ch {{ font-family: var(--mono); }}
.q-cell {{ display:flex; flex-direction: column; gap: 2px; }}
.q-l {{ font-size: .74rem; color: var(--dim); }}
.q-n {{ font-family: var(--mono); font-size: .9rem; color: var(--ink); }}
.q-meta {{ margin-left: auto; color: var(--dim); font-family: var(--mono); font-size: .74rem; }}
.rng {{ position: relative; display:block; width: 120px; height: 2px; background: var(--hair); margin: 6px 0; }}
.rng i {{ position: absolute; top: -4px; width: 2px; height: 10px; background: var(--ink); }}

/* ── 11. Five things / model / ask ────────────────────────────────────── */
.tp5 {{ padding: 20px 24px; margin: 4px 0 16px 0; }}
.tp5 .l {{ font-family: var(--serif); font-size: 1.3rem; color: var(--ink); }}
.tp5 ol {{ list-style: none; margin: 12px 0 0 0; padding: 0; display: grid; gap: 0; }}
.tp5 li {{ display: grid; grid-template-columns: 180px minmax(0,1fr); gap: 16px; align-items: baseline;
  padding: 12px 0; border-bottom: 1px solid var(--hair-soft); }}
.tp5 li:last-child {{ border-bottom: 0; }}
.tp5 .k {{ color: var(--gold); font-family: var(--mono); font-size: .78rem; }}
.tp5 .t {{ color: var(--ink); font-size: 1rem; line-height: 1.5; overflow-wrap: anywhere; }}
.tp5 li.na .t {{ color: var(--dim); }}
.tp5 .src {{ color: var(--dim); font-size: .76rem; margin-top: 12px; }}
.model-line {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 16px 0; }}
.model-line .m {{ padding: 4px 8px; border-radius: 4px; background: var(--raised); font-size: .82rem; color: var(--ink);
  font-family: var(--mono); }}
.model-line .m b {{ font-family: var(--sans); color: var(--muted); font-weight: 500; margin-right: 8px; }}
.mblock {{ margin: 0 0 16px 0; padding: 16px 0; border-top: 1px solid var(--hair); border-bottom: 1px solid var(--hair); }}
.mb-k {{ font-size: .8rem; color: var(--gold); margin-bottom: 8px; }}
.mb-out {{ color: var(--muted); font-size: .93rem; }}
.mb-grid {{ display:flex; flex-wrap: wrap; gap: 8px 32px; }}
.mb-grid div {{ display:flex; flex-direction: column; gap: 2px; }}
.mb-grid span {{ font-size: .76rem; color: var(--dim); }}
.mb-grid b {{ font-family: var(--mono); font-weight: 400; font-size: 1.05rem; }}
.mb-sec {{ font-size: .84rem; color: var(--muted); margin-top: 12px; }}
.mb-sec b {{ color: var(--ink); font-weight: 500; }}
.the-ask {{ margin: 24px 0 16px 0; padding: 24px 28px; border-radius: 16px; background: var(--card);
  border: 1px solid var(--hair); border-left: 4px solid var(--ask); }}
.the-ask .k {{ color: var(--ask); font-family: var(--mono); font-size: .82rem; }}
.the-ask .s {{ font-family: var(--serif); font-size: 1.9rem; line-height: 1.3; color: var(--ink);
  margin-top: 12px; overflow-wrap: anywhere; letter-spacing: 0; }}
.the-ask .src {{ color: var(--dim); font-size: .78rem; margin-top: 12px; }}
.recon {{ font-family: var(--mono); font-size: .8rem; color: var(--muted); margin-top: 8px; }}
.recon b {{ font-family: var(--sans); color: var(--ink); font-weight: 500; }}
.restrict {{ margin: 12px 0; padding: 12px 16px; border-left: 2px solid var(--navy); background: var(--card);
  font-size: .84rem; }}
.restrict span {{ color: var(--muted); }}

/* ── 12. Benchmarks, result season ────────────────────────────────────── */
.bm-row {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 20px 0; }}
.bm-tag {{ display: inline-flex; align-items: baseline; gap: 8px; padding: 4px 8px; border-radius: 4px;
  border: 1px solid var(--hair); background: var(--card); color: var(--ink); font-size: .87rem; max-width: 100%;
  overflow-wrap: anywhere; }}
.bm-tag .k {{ color: var(--muted); font-size: .76rem; }}
.bench-banner {{ margin: 0 0 16px 0; padding: 12px 16px; border-radius: 8px; font-size: .87rem;
  background: rgba(219,138,130,.06); border: 1px solid rgba(219,138,130,.3); color: var(--ink); }}
.rs-row {{ display: grid; grid-template-columns: 140px minmax(0,1fr); gap: 16px; align-items: center;
  padding: 12px 16px; border-radius: 8px; background: var(--card); border: 1px solid var(--hair);
  border-left: 2px solid var(--rs); }}
.rs-row.hot {{ --rs: {RED}; }} .rs-row.warm {{ --rs: {GOLD_FILL}; }} .rs-row.cool {{ --rs: {DIM}; }}
.rs-tag {{ color: var(--rs); font-family: var(--mono); font-size: .78rem; }}
.rs-h {{ font-family: var(--serif); font-size: 1.12rem; color: var(--ink); overflow-wrap: anywhere; }}
.rs-b {{ color: var(--muted); font-size: .87rem; margin-top: 2px; overflow-wrap: anywhere; }}

/* Company logo chip */
.co-head {{ display:flex; align-items:center; gap: 16px; }}
.logo {{ display:inline-flex; align-items:center; justify-content:center; flex: 0 0 auto; border-radius: 12px;
  background: #171C23; border: 1px solid var(--hair); overflow: hidden; }}
.logo img {{ width: 72%; height: 72%; object-fit: contain; }}
.logo.mono {{ background: var(--raised); color: var(--ink); font-family: var(--serif); }}

/* ── 13. Widgets ──────────────────────────────────────────────────────── */
[data-testid="stWidgetLabel"] p {{ color: var(--muted) !important; font-size: .8rem !important; }}
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"], textarea {{
  background: var(--card) !important; border: 1px solid var(--hair) !important; border-radius: 8px !important;
  color: var(--ink) !important; }}
[data-baseweb="select"] > div:hover, [data-baseweb="input"]:hover {{ border-color: rgba(236,238,240,.25) !important; }}
[data-baseweb="popover"] ul, [data-baseweb="menu"] {{ background: var(--card) !important; border: 1px solid var(--hair) !important; }}
[data-baseweb="popover"] li {{ color: var(--ink) !important; }}
[data-baseweb="popover"] li:hover {{ background: var(--raised) !important; }}
[data-baseweb="tag"] {{ background: var(--raised) !important; color: var(--ink) !important; }}
[data-testid="stSlider"] [role="slider"] {{ background: var(--navy) !important; box-shadow: none !important; border: none !important; }}
[data-testid="stSliderThumbValue"] {{ color: var(--ink) !important; font-family: var(--mono); font-size: .75rem; }}
[data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] {{ color: var(--dim) !important; font-size: .75rem;
  font-family: var(--mono); }}
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button {{
  background: var(--card) !important; color: var(--ink) !important; border: 1px solid var(--hair) !important;
  border-radius: 8px !important; padding: 8px 16px !important; min-height: 36px;
  transition: background-color .16s var(--ease), border-color .16s var(--ease); }}
.stButton button:hover, .stDownloadButton button:hover {{ background: var(--raised) !important;
  border-color: rgba(236,238,240,.25) !important; }}
.stButton button:active {{ transform: scale(.98); }}
.stButton button[data-testid="stBaseButton-primary"], [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] {{
  background: var(--navy) !important; border-color: var(--navy) !important; }}
.stButton button[data-testid="stBaseButton-primary"] p, [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] p {{ color: #FFFFFF !important; }}
.st-key-top_nav .stButton button[data-testid="stBaseButton-primary"] {{ background: transparent !important;
  border-color: transparent !important; border-bottom-color: var(--ink) !important; }}
.st-key-top_nav .stButton button[data-testid="stBaseButton-primary"] p {{ color: var(--ink) !important; }}
.stButton button p, .stDownloadButton button p {{ font-size: .87rem !important; }}
[data-testid="stFileUploaderDropzone"] {{ background: var(--card) !important; border: 1px dashed rgba(236,238,240,.25) !important;
  border-radius: 12px !important; padding: 24px !important; }}
[data-testid="stAlert"] {{ background: var(--card) !important; border: 1px solid var(--hair) !important; border-radius: 8px !important; }}
[data-testid="stButtonGroup"] {{ flex-wrap: wrap !important; row-gap: 8px; max-width: 100%; }}
[data-testid="stButtonGroup"] > div {{ flex-wrap: wrap !important; }}
[data-testid="stButtonGroup"] button {{ background: var(--card) !important; border: 1px solid var(--hair) !important;
  color: var(--muted) !important; border-radius: 8px !important; }}
[data-testid="stButtonGroup"] button[aria-checked="true"], [data-testid="stButtonGroup"] button[kind*="Active"] {{
  border-color: var(--ink) !important; color: var(--ink) !important; background: var(--raised) !important; }}
[class*="st-key-np_"] [data-testid="stButtonGroup"] {{ gap: 8px !important; }}
[class*="st-key-np_"] [data-testid="stButtonGroup"] button {{ color: var(--ink) !important; padding: 4px 12px !important;
  transition: border-color .16s var(--ease), background-color .16s var(--ease); }}
[class*="st-key-np_"] [data-testid="stButtonGroup"] button:hover {{ border-color: var(--navy) !important;
  background: var(--raised) !important; }}
[class*="st-key-np_"] [data-testid="stButtonGroup"] button p {{ font-size: .84rem !important; }}
.pill-k {{ color: var(--muted); font-size: .8rem; margin: 16px 0 8px 0; }}
.st-key-x_trail {{ gap: 8px !important; flex-wrap: wrap; margin-bottom: 12px; }}
.st-key-x_trail button {{ border-radius: 4px !important; padding: 4px 12px !important; min-height: 0 !important; }}
[data-testid="stToggle"] label p, .stRadio label p {{ color: var(--muted) !important; }}
:focus-visible {{ outline: 2px solid var(--navy) !important; outline-offset: 2px; }}
/* ── 12. New blocks: top moves, sources, urgency parts, symbols, corporate actions ── */
.sx {{ font-family: var(--sans); font-size: .68rem; font-weight: 500; padding: 1px 6px; border-radius: 4px;
  border: 1px solid; margin-left: 4px; white-space: nowrap; vertical-align: 1px; cursor: help; }}
.sx-rtg {{ color: var(--navy); border-color: rgba(127,170,208,.22); background: rgba(127,170,208,.05); }}
.sx-book {{ color: var(--gold); border-color: rgba(188,195,202,.4); background: var(--gold-soft); }}
.sx-calc {{ color: var(--green); border-color: rgba(116,184,150,.3); background: rgba(116,184,150,.06); }}
.mv-row {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin: 4px 0 8px 0; }}
@media (max-width: 1100px) {{ .mv-row {{ grid-template-columns: minmax(0, 1fr); }} }}
.mv {{ background: var(--card); border: 1px solid var(--hair); border-radius: 14px; padding: 20px 22px; min-width: 0; }}
.mv-h {{ font-family: var(--serif); font-size: 1.25rem; }}
.mv-s {{ color: var(--dim); font-size: .8rem; margin: 2px 0 8px 0; }}
.mv ol {{ list-style: none; margin: 0; padding: 0; }}
.mv li {{ display: grid; grid-template-columns: 28px minmax(0, 1fr); gap: 12px; padding: 12px 0;
  border-top: 1px solid var(--hair-soft); }}
.mv-n {{ font-family: var(--mono); color: var(--gold); font-size: .85rem; padding-top: 2px; }}
.mv-co {{ font-weight: 600; display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
.mv-why {{ margin-top: 6px; display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: .82rem; color: var(--muted); }}
.ft-score {{ margin-top: 20px; padding-top: 16px; border-top: 1px solid var(--hair); }}
.us-h {{ font-size: .78rem; color: var(--dim); margin-bottom: 8px; }}
.us {{ display: grid; grid-template-columns: 150px minmax(0, 1fr) 36px; gap: 12px; align-items: center; padding: 4px 0;
  font-size: .82rem; cursor: help; }}
.us em {{ font-style: normal; font-family: var(--mono); color: var(--dim); margin-left: 4px; }}
.us i {{ height: 6px; background: var(--raised); border-radius: 3px; overflow: hidden; display: block; }}
.us u {{ display: block; height: 100%; background: var(--navy); border-radius: 3px; text-decoration: none;
  transform-origin: left; animation: plGrow .7s var(--ease) both; }}
.us b {{ font-family: var(--mono); font-weight: 500; text-align: right; }}
@keyframes plGrow {{ from {{ transform: scaleX(0); }} }}
.keys {{ margin: 0; font-size: .8rem; }}
.keys dt {{ font-weight: 600; color: var(--ink); margin-top: 10px; }}
.keys dd {{ margin: 2px 0 0 0; color: var(--muted); line-height: 1.45; }}
.ca {{ margin: 20px 0; }}
.ca ul {{ list-style: none; margin: 0; padding: 0; }}
.ca li {{ display: grid; grid-template-columns: 128px 190px 150px minmax(0, 1fr) 150px; gap: 12px; padding: 8px 6px;
  border-bottom: 1px solid var(--hair-soft); font-size: .86rem; align-items: baseline; }}
.ca-d {{ font-family: var(--mono); color: var(--dim); font-size: .78rem; }}
.ca-k {{ color: var(--gold); font-size: .8rem; }}
.ca a {{ color: var(--ink) !important; text-decoration: none; }}

/* ── 13. Motion and depth (interruptible transitions; all off under reduced motion) ── */
.st-key-top_fx, [data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] [data-testid="stMarkdownContainer"] > style:only-child) {{
  display: none !important; }}
.st-key-top_head {{ background: rgba(16,20,26,.97) !important; backdrop-filter: blur(14px) saturate(1.4);
  -webkit-backdrop-filter: blur(14px) saturate(1.4); }}
.st-key-top_nav {{ position: relative; }}
.stApp div.st-key-top_head div.st-key-top_nav .stButton button {{ padding: 10px 11px !important; }}
.st-key-top_nav .stButton button {{ background: transparent !important; border: none !important;
  border-bottom: 2px solid transparent !important; border-radius: 6px 6px 0 0 !important;
  transition: background-color .18s var(--ease), color .18s var(--ease), transform .12s var(--ease) !important; }}
.st-key-top_nav .stButton button:hover {{ background: rgba(236,238,240,.04) !important; }}
.st-key-top_nav:has(.dk-ind) .stButton button[data-testid="stBaseButton-primary"] {{ border-bottom-color: transparent !important; }}
.dk-ind {{ position: absolute; left: 0; top: 0; width: 1px; height: 2px; background: var(--ink); transform-origin: 0 0;
  pointer-events: none; transition: transform .34s var(--ease); }}
.mod {{ position: relative; isolation: isolate; }}
.stButton button, .stDownloadButton button {{ transition: background-color .16s var(--ease), border-color .16s var(--ease),
  transform .14s var(--ease), box-shadow .16s var(--ease) !important; }}
.stButton button:active, .stDownloadButton button:active {{ transform: scale(.96) !important; transition-duration: .06s !important; }}
table.lux tbody tr td {{ transition: background-color .14s var(--ease); }}
.mv li, .also li, .wire li, .alerts li {{ transition: background-color .14s var(--ease); }}
.mv li:hover, .also li:hover {{ background: rgba(188,195,202,.06); }}
* {{ scrollbar-width: thin; scrollbar-color: rgba(236,238,240,.22) transparent; }}
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation: none !important; transition: none !important; }}
}}

/* ── 14. Macro alerts ─────────────────────────────────────────────────── */
.mt-banner {{ display: grid; grid-template-columns: auto repeat(2, minmax(0, 1fr)); gap: 12px; align-items: stretch;
  margin: -8px 0 20px 0; }}
.mt-k {{ display: flex; align-items: center; gap: 8px; font-size: .8rem; font-weight: 600; color: var(--red);
  padding-right: 8px; white-space: nowrap; }}
.mt-k .live-dot {{ background: var(--red); }}
.mt-grid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }}
@media (max-width: 1200px) {{ .mt-grid, .mt-banner {{ grid-template-columns: minmax(0, 1fr); }} }}
.mt-card {{ background: var(--card); border: 1px solid var(--hair); border-left: 2px solid #4A5460;
  border-radius: 10px; padding: 12px 16px; display: flex; flex-direction: column; gap: 6px; min-width: 0;
  transition: transform .2s var(--ease), box-shadow .2s var(--ease); }}
.mt-card.major {{ border-left-color: var(--red); background: var(--card); }}
.mt-top {{ display: flex; gap: 8px; align-items: baseline; font-size: .76rem; flex-wrap: wrap; }}
.mt-major {{ color: #FFFFFF; background: var(--red); border-radius: 4px; padding: 1px 6px; font-weight: 600; }}
.mt-th {{ color: var(--gold); font-weight: 600; }}
.mt-ago {{ color: var(--dim); margin-left: auto; font-family: var(--mono); font-size: .72rem; }}
.mt-h {{ color: var(--ink) !important; text-decoration: none; font-weight: 500; line-height: 1.4; }}
.mt-h:hover {{ text-decoration: underline; }}
.mt-touch {{ display: flex; flex-direction: column; gap: 2px; font-size: .78rem; color: var(--muted); }}
.mt-sec b {{ color: var(--ink); font-weight: 600; margin-right: 4px; }}

/* ── 15. NSE: IPOs, announced actions, result source ─────────────────── */
.ipo-row {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }}
@media (max-width: 1200px) {{ .ipo-row {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
.ipo {{ background: var(--card); border: 1px solid var(--hair); border-radius: 10px; padding: 12px 16px;
  display: flex; flex-direction: column; gap: 4px; min-width: 0; transition: transform .2s var(--ease), box-shadow .2s var(--ease); }}
.ipo.live {{ border-top: 3px solid var(--green); }}
.ipo-t {{ display: flex; justify-content: space-between; font-size: .74rem; }}
.ipo-s {{ color: var(--muted); font-weight: 600; }} .ipo.live .ipo-s {{ color: var(--green); }}
.ipo-b {{ color: var(--dim); }}
.ipo-n {{ font-weight: 600; line-height: 1.3; overflow-wrap: anywhere; }}
.ipo-m {{ font-family: var(--mono); font-size: .76rem; color: var(--ink); }}
.ipo-k {{ font-size: .74rem; color: var(--dim); }}
.ca li.ca-next {{ background: rgba(116,184,150,.05); }} .ca li.ca-next .ca-k {{ color: var(--green); font-weight: 600; }}
.rs-src {{ font-size: .7rem; color: var(--dim); border: 1px solid var(--hair); border-radius: 4px; padding: 0 5px;
  margin-left: 6px; font-weight: 400; }}
.ca li.ca-h {{ font-size: .7rem; text-transform: uppercase; letter-spacing: .06em; color: var(--dim); padding-top: 4px; }}
.ca-c {{ font-weight: 600; font-size: .84rem; overflow-wrap: anywhere; }}
.ca-tk {{ display: block; font-family: var(--mono); font-weight: 400; font-size: .72rem; color: var(--dim); }}
.ca-s {{ font-size: .74rem; color: var(--dim); }}
/* the table reflows by the width it is given (a column, a panel), not by the window */
.ca {{ container-type: inline-size; }}
@container (max-width: 900px) {{
  .ca li {{ grid-template-columns: 104px minmax(0, 1fr) !important; row-gap: 2px; }}
  .ca li.ca-h {{ display: none; }}
  .ca li > :nth-child(n+3) {{ grid-column: 2; }}
  .ca-s {{ font-size: .72rem; }}
}}
.mw {{ margin: 10px 0 4px; padding: 10px 14px; border-left: 3px solid var(--gold); background: rgba(188,195,202,.06);
  border-radius: 0 8px 8px 0; font-size: .84rem; }}
.pt {{ margin: 10px 0 4px; padding: 10px 14px; border-radius: 0 8px 8px 0; font-size: .84rem; border-left: 3px solid; }}
.pt ul {{ margin: 6px 0 2px; padding-left: 18px; }} .pt li {{ margin: 3px 0; }}
.pt-go {{ border-color: #74B896; background: rgba(116,184,150,.06); }} .pt-go b {{ color: #74B896; }}
.pt-caution {{ border-color: #BCC3CA; background: rgba(188,195,202,.08); }} .pt-caution b {{ color: #BCC3CA; }}
.pt-wait {{ border-color: #DB8A82; background: rgba(219,138,130,.07); }} .pt-wait b {{ color: #DB8A82; }}
.pt-none {{ border-color: var(--hair); color: var(--dim); }}
.pt-chip {{ display: inline-block; font-size: .68rem; font-weight: 700; letter-spacing: .04em; padding: 1px 7px;
  border-radius: 999px; margin-left: 6px; border: 1px solid; }}
.pt-chip.pt-caution {{ color: #BCC3CA; }} .pt-chip.pt-wait {{ color: #DB8A82; }}
.mw.mw-none {{ border-left-color: var(--hair); background: transparent; color: var(--dim); }}
.mw ul {{ margin: 6px 0 2px; padding-left: 18px; }} .mw li {{ margin: 3px 0; }}
.mw a {{ color: var(--ink) !important; }}
.mw-chip {{ margin-left: 6px; font-size: .7rem; padding: 1px 6px; border-radius: 4px; border: 1px solid var(--gold);
  color: var(--gold); white-space: nowrap; }}
.mw-chip.major {{ border-color: var(--red); color: var(--red); }}
table.method {{ width: 100%; border-collapse: collapse; font-size: .84rem; }}
table.method th {{ text-align: left; font-size: .7rem; text-transform: uppercase; letter-spacing: .06em; color: var(--dim);
  border-bottom: 1px solid var(--hair); padding: 6px 8px; }}
table.method td {{ vertical-align: top; padding: 8px; border-bottom: 1px solid var(--hair-soft); line-height: 1.45; }}
table.method td:first-child {{ font-weight: 600; width: 190px; }} table.method td:last-child {{ color: var(--dim); width: 230px; }}
/* ── 16. News by week, history ─────────────────────────────────────────── */
.wk-list {{ display: flex; flex-direction: column; gap: 8px; margin-top: 6px; }}
details.wk {{ background: var(--card); border-radius: 10px; padding: 2px 14px;
  box-shadow: 0 0 0 1px rgba(236,238,240,.07), 0 1px 2px rgba(236,238,240,.05); }}
details.wk summary {{ display: grid; grid-template-columns: 170px 1fr auto; gap: 12px; align-items: baseline;
  padding: 10px 0; cursor: pointer; list-style: none; font-variant-numeric: tabular-nums; }}
details.wk summary::-webkit-details-marker {{ display: none; }}
details.wk summary span {{ color: var(--dim); font-size: .8rem; }}
details.wk summary em {{ font-style: normal; font-size: .76rem; color: var(--gold); font-weight: 600; }}
details.wk[open] summary {{ border-bottom: 1px solid var(--hair-soft); }}
details.wk ul.wire {{ margin: 6px 0 10px; }}
.perf-row {{ display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; margin: 4px 0 18px; }}
.perf-row div {{ background: var(--card); border-radius: 10px; padding: 10px 14px; display: flex; flex-direction: column;
  box-shadow: 0 0 0 1px rgba(236,238,240,.07), 0 1px 2px rgba(236,238,240,.05); font-variant-numeric: tabular-nums; }}
.perf-row span {{ font-size: .7rem; letter-spacing: .06em; text-transform: uppercase; color: var(--dim); }}
.perf-row b {{ font-family: var(--mono); font-size: 1.05rem; }} .perf-row em {{ font-style: normal; font-size: .74rem; }}
/* ── 17. Finish: type rendering, wrapping, figures that do not jiggle ───── */
html, body, [class*="st-"] {{ -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; }}
.sec h2, .rs-h, .ph-t {{ text-wrap: balance; }}
.note, .rs-b, .why, .sec .cap {{ text-wrap: pretty; }}
[data-testid="stSlider"] *, [data-testid="stSliderThumbValue"], [data-testid="stSliderTickBarMin"],
[data-testid="stSliderTickBarMax"] {{ white-space: nowrap !important; text-wrap: nowrap !important; }}
.rail-range {{ font-family: var(--mono); font-size: .72rem; color: var(--ink); margin: 2px 0 0 0;
  font-variant-numeric: tabular-nums; }}
.rail-range span {{ display: block; color: var(--dim); font-family: var(--sans, inherit); font-size: .7rem; }}
.kpi, .kpi b, .kpi .v, .rs-row, .lux td, [data-testid="stMetricValue"], [data-testid="stDataFrame"] {{ font-variant-numeric: tabular-nums; }}
/* tabs: a quiet underline that slides, not a jump */
.stTabs [data-baseweb="tab-highlight"] {{ transition: transform .22s cubic-bezier(.2,.8,.2,1), width .22s cubic-bezier(.2,.8,.2,1); }}
.stTabs [data-baseweb="tab"] {{ min-height: 40px; }}
/* the rating-update action: findable at a glance */
.st-key-sb_add_rating button {{ box-shadow: 0 1px 0 rgba(255,255,255,.18) inset, 0 6px 16px -6px rgba(188,195,202,.55); letter-spacing: .01em; }}
[class*="st-key-add_rating_"] button {{ border: 1px dashed var(--gold) !important; color: var(--gold) !important; background: var(--gold-soft, rgba(188,195,202,.08)) !important; }}
[class*="st-key-add_rating_"] button:hover {{ background: rgba(188,195,202,.16) !important; }}
/* heatmap / chart cards breathe the same as the rest */
[data-testid="stPlotlyChart"] {{ border-radius: 12px; }}
@media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ transition-duration: .01ms !important; animation-duration: .01ms !important; }} }}

/* ── The look, last so it wins ────────────────────────────────────────── */
:root {{ color-scheme: dark; }}
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{ background: var(--bg) !important; }}
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {{ font-family: var(--sans) !important; font-weight: 620 !important; }}
.page-h, .mast-h, .lp-h {{ font-family: var(--sans) !important; font-size: clamp(26px, 2.5vw, 36px) !important; line-height: 1.12 !important;
  font-weight: 650 !important; font-stretch: 118%; color: var(--ink) !important; text-wrap: balance; }}
.page-h em, .mast-h em {{ font-style: normal !important; padding: 0; }}
.sec {{ border-top: 1px solid var(--hair); margin-top: 40px; }}
.sec h2, .lp-sec h3 {{ font-size: 1.12rem !important; font-weight: 620 !important; }}
.sec .no {{ display: none; }}
.sec .cap, .lp-sec .m {{ color: var(--dim) !important; font-size: .82rem; line-height: 1.45; text-wrap: pretty; }}
a {{ color: #A9C6E3 !important; text-decoration-color: rgba(169,198,227,.4); }}
::selection {{ background: rgba(127,170,208,.35); }}
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button, [data-testid="stPopover"] button {{
  border-radius: 8px !important; border: 1px solid var(--hair) !important; background: transparent !important; box-shadow: none !important; color: var(--ink) !important; }}
.stButton button:hover:not(:disabled), .stDownloadButton button:hover:not(:disabled), [data-testid="stPopover"] button:hover {{ background: var(--raised) !important; border-color: #3A4450 !important; }}
.stButton button[data-testid="stBaseButton-primary"], .stDownloadButton button[data-testid="stBaseButton-primary"], [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] {{
  background: #DFE3E7 !important; border-color: #DFE3E7 !important; }}
.stButton button[data-testid="stBaseButton-primary"] p, .stDownloadButton button[data-testid="stBaseButton-primary"] p, [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] p {{ color: #10141A !important; font-weight: 600; }}
.stButton button[data-testid="stBaseButton-primary"]:hover:not(:disabled), [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"]:hover {{ background: #FFFFFF !important; border-color: #FFFFFF !important; }}
.stButton button:disabled {{ opacity: .45; }}
.stApp button:focus-visible, .stApp a:focus-visible, .stApp input:focus-visible {{ outline: 2px solid #DFE3E7 !important; outline-offset: 2px; }}
[data-testid="stBaseButton-segmented_control"], [data-testid="stBaseButton-pills"] {{ background: transparent !important; border-color: var(--hair) !important; }}
[data-testid="stBaseButton-segmented_controlActive"], [data-testid="stBaseButton-pillsActive"] {{ background: #DFE3E7 !important; border-color: #DFE3E7 !important; }}
[data-testid="stBaseButton-segmented_controlActive"] *, [data-testid="stBaseButton-pillsActive"] * {{ color: #10141A !important; }}
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"], .stDateInput input {{ background: var(--card) !important; border-color: var(--hair) !important; border-radius: 8px !important; color: var(--ink) !important; }}
.st-key-top_find [data-baseweb="select"] > div {{ background: var(--card) !important; }}
[data-baseweb="tag"], .stApp [data-testid="stMultiSelect"] [data-tag] {{ background: var(--raised) !important; color: var(--ink) !important; border-radius: 6px !important; }} .stApp [data-testid="stMultiSelect"] [data-tag] * {{ color: var(--ink) !important; }}
[data-baseweb="popover"] ul, [data-baseweb="menu"], [data-baseweb="popover"] > div > div {{ background: var(--raised) !important; }}
[data-baseweb="tab-highlight"] {{ background-color: var(--ink) !important; }}
.stApp div.st-key-top_head {{ padding-top: 12px !important; }}
.st-key-top_head {{ background: var(--bg) !important; backdrop-filter: none; -webkit-backdrop-filter: none; }}
.st-key-top_head .dk-fold-all, .st-key-top_head .dk-side {{ color: var(--muted) !important; border-color: var(--hair); border-radius: 8px; }}
.dk-brand {{ font-weight: 650; font-stretch: 112%; }}
.glass, .feature, .mv, .tp5, .mblock, .kpi, .call, .innews, .about-box, .ot-key, .mt-card, .ipo {{ border-radius: 10px !important; box-shadow: none !important; }}
.feature {{ padding: 22px 24px; }} .ft-nm, .call .nm {{ font-weight: 640; font-stretch: 108%; }} .ft-nm {{ font-size: 2.1rem; }}
.kpi .v, .kpi .v.long {{ font-weight: 620; }} .kpi .v {{ font-size: 1.5rem; }}
.mt-major {{ color: #10141A; }}
/* blocks that hold only a script or a style take no room at the top of the page */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > :is(:has(> .st-key-way), :has(> .st-key-top_keep_place), :has(> .st-key-top_fx), :has(.lp-top)) {{ position: absolute !important; }}
/* what a section leaves out of its heading */
.how {{ margin: -4px 0 14px; color: var(--muted); font-size: .84rem; line-height: 1.5; max-width: 78ch; }}
.how summary {{ display: inline-flex; align-items: center; min-height: 24px; cursor: pointer; color: var(--dim); text-decoration: underline; text-decoration-color: var(--hair); text-underline-offset: 4px; list-style: none; }}
.how summary::-webkit-details-marker {{ display: none; }} .how summary:hover, .how[open] summary {{ color: var(--ink); }}
.how p {{ margin: 4px 0 0 !important; }} .dk-shut + .how {{ display: none; }}
/* the product name heads the menu; who is signed in goes to its foot */
[data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:has(> .st-key-signed), [data-testid="stSidebarUserContent"] .st-key-signed {{ order: 99; margin-top: 22px; }}
.st-key-side_nav p.dk-brand {{ display: block !important; font-size: 1.08rem; padding-left: 12px; }} .st-key-side_nav .dk-brand .sep {{ margin: 0 7px; }}
/* one house: the card and its two buttons are one block */
[class*="st-key-hc_"] {{ gap: 8px !important; margin-bottom: 14px; }} [class*="st-key-hc_"] [data-testid="stMarkdownContainer"] {{ margin-bottom: 0 !important; }}
/* whose ratings are in use: one quiet line */
[class*="st-key-rt_bar_"] {{ flex-wrap: nowrap !important; margin-bottom: 10px; }} [class*="st-key-rt_bar_"] .rt-say {{ font-size: .82rem; line-height: 1.45; margin: 0; }}
[class*="st-key-rt_bar_"] > div:has(.rt-say) {{ flex: 1 1 0 !important; min-width: 0 !important; }} [class*="st-key-rt_bar_"] button p {{ white-space: nowrap; }}
@media (max-width: 768px) {{ [class*="st-key-rt_bar_"] {{ flex-wrap: wrap !important; }} [class*="st-key-rt_bar_"] > div:has(.rt-say) {{ flex: 1 0 100% !important; }} }}
/* the grouped menu on the left, the same as in Equities */
.st-key-side_nav {{ gap: 2px !important; }}
.st-key-side_nav .ng {{ color: var(--dim); font-size: .8rem; margin: 18px 0 4px 12px; }}
.st-key-side_nav [data-testid="stMarkdownContainer"] {{ margin-bottom: 0 !important; }}
.st-key-side_nav .stButton button {{ justify-content: flex-start !important; border: 0 !important; border-radius: 8px !important; min-height: 34px !important; padding: 5px 12px !important; }}
.st-key-side_nav .stButton button > div {{ justify-content: flex-start !important; width: auto; }} .st-key-side_nav .stButton button p {{ color: var(--muted) !important; font-size: .92rem !important; font-weight: 500; text-align: left; }}
.st-key-side_nav .stButton button:hover p {{ color: var(--ink) !important; }}
.st-key-side_nav .stButton button[data-testid="stBaseButton-primary"] {{ background: var(--raised) !important; box-shadow: inset 2px 0 0 #DFE3E7 !important; }}
.st-key-side_nav .stButton button[data-testid="stBaseButton-primary"] p {{ color: var(--ink) !important; font-weight: 600; }}
@media (max-width: 768px) {{ .st-key-side_nav .stButton button {{ min-height: 44px !important; }} .sec h2 {{ font-size: 1.1rem !important; }} }}
</style>
"""


_FX = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fx.js"), encoding="utf-8").read()


def inject():
    with st.container(key="top_fx"):
        st.markdown(CSS, unsafe_allow_html=True)
        st.html(f"<script>{_FX}</script>", unsafe_allow_javascript=True)


BRAND = ('<p class="dk-brand">India Equity Desk<span class="sep">/</span>'
         '<span class="sub">Sales</span></p>')


def one_blank():
    """An empty cell reads — in every table; Streamlit's own word for it is None."""
    from streamlit.delta_generator import DeltaGenerator
    real = DeltaGenerator.dataframe
    if getattr(real, "one_blank", False):
        return

    @functools.wraps(real)
    def dataframe(self, *a, **k):
        k.setdefault("placeholder", "—")
        return real(self, *a, **k)
    dataframe.one_blank = True
    DeltaGenerator.dataframe = dataframe
    st.dataframe = st._main.dataframe


one_blank()


# ─────────────────────────────────────────────────────────────────────────────
#  Plotly: paper, thin ink axes, faint grid, mono figures
# ─────────────────────────────────────────────────────────────────────────────
PLOT_CONFIG = {"displayModeBar": False, "scrollZoom": False}


def polish(fig: go.Figure, height=380, legend=True, title=None) -> go.Figure:
    fig.update_layout(
        height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=PLOT_FONT, size=12, color=MUTED),
        margin=dict(l=8, r=8, t=48 if title else 16, b=8), showlegend=legend,
        legend=dict(orientation="h", y=1.1, x=0, bgcolor="rgba(0,0,0,0)", font=dict(size=12, color=MUTED)),
        hoverlabel=dict(bgcolor=CARD, bordercolor="rgba(236,238,240,.2)",
                        font=dict(family=PLOT_FONT, color=INK, size=12)),
        title=dict(text=title, x=0, xanchor="left",
                   font=dict(family=PLOT_FONT, size=17, color=INK)) if title else None,
    )
    if title and legend:   # title on top, legend on its own row under it: they never overlap
        fig.update_layout(margin=dict(t=96), title=dict(y=1, yref="container", yanchor="top", pad=dict(t=10)),
                          legend=dict(y=1.02, yanchor="bottom"))
    axis = dict(showgrid=True, gridcolor="rgba(236,238,240,.06)", gridwidth=1, zeroline=False, showline=False,
                tickfont=dict(family=PLOT_FONT, color=DIM, size=11), title_font=dict(color=MUTED))
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    return fig


def zero_line(fig, axis="x"):
    """A single ink hairline at zero, the only line a diverging chart needs."""
    if axis == "x":
        fig.add_vline(x=0, line=dict(color="rgba(236,238,240,.35)", width=1))
    else:
        fig.add_hline(y=0, line=dict(color="rgba(236,238,240,.35)", width=1))
    return fig
