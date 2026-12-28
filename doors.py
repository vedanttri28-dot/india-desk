"""The front page: a picture of the money moving between fund houses and stocks (front/map.js draws flows.json), with a door to each dashboard.
Picking a house leads to Sales. Picking a stock leads to either: who to call about it (Sales) or the research on it (Equities)."""
import json
from pathlib import Path

import streamlit as st

HERE = Path(__file__).resolve().parent
HTML = """<main class="pg"><div class="top"><div class="brand">India Equity Desk</div>
<div class="find"><input type="text" role="combobox" aria-expanded="false" aria-controls="hits" aria-autocomplete="list" aria-label="Find a stock or fund house" placeholder="Find a stock or fund house" autocomplete="off" spellcheck="false"><ul class="hits" id="hits" role="listbox"></ul></div></div>
<div aria-live="polite"><h1></h1><p class="sub"></p><div class="acts"></div></div>
<div class="stage"><canvas aria-hidden="true"></canvas></div>
<nav class="doors" aria-label="Dashboards"><button class="door" data-to="equities"><b>Equities</b><em>Research and valuation for fund managers</em></button>
<button class="door" data-to="sales"><b>Sales</b><em>Fund holdings and call lists for institutional desks</em></button></nav></main>"""
CSS = """<style>@font-face{font-family:Overpass;src:url(app/static/overpass-latin.woff2) format("woff2");font-weight:100 900;font-display:swap}
html,body,.stApp{background:#0d1324!important;color-scheme:dark}
header[data-testid="stHeader"],footer,[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"]{display:none!important}
.stMainBlockContainer{max-width:none!important;padding:0!important}.stMainBlockContainer .stVerticalBlock{gap:0!important}[data-stale],[data-stale] *{opacity:1!important}</style>"""


@st.cache_data(show_spinner=False)
def flows(stamp):
    return json.loads((HERE / "flows.json").read_text(encoding="utf-8"))


def data():
    return flows((HERE / "flows.json").stat().st_mtime)


def company(isin):
    """The name Sales knows a stock by, or None."""
    return next((s[2] for s in data()["stocks"] if s[0] == isin), None)


def page(equities, sales):
    st.set_page_config(page_title="India Equity Desk", page_icon=":material/show_chart:", layout="wide", initial_sidebar_state="collapsed")
    st.html(CSS)
    draw = st.components.v2.component("money_map", html=HTML, css=(HERE / "front/map.css").read_text(encoding="utf-8"), js=(HERE / "front/map.js").read_text(encoding="utf-8"))
    go = draw(key="map", data=data(), on_go_change=lambda: None).go
    if not isinstance(go, dict):
        return
    if go.get("to") == "sales" and go.get("house") in {h[0] for h in data()["houses"]}:
        st.switch_page(sales, query_params={"provider": go["house"]})
    q = {"stock": go["stock"]} if company(go.get("stock")) else None
    st.switch_page(sales if go.get("to") == "sales" else equities, query_params=q)
