"""The front page: a picture of the money moving between fund houses and stocks (front/map.js draws flows.json), with a door to each dashboard.
Picking a house leads to Sales. Picking a stock leads to either: who to call about it (Sales) or the research on it (Equities)."""
import json
import threading
import time
from pathlib import Path

import streamlit as st

import signin

HERE = Path(__file__).resolve().parent
HTML = """<main class="pg"><canvas aria-hidden="true"></canvas><div class="top"><div class="brand"><b>India Equity Desk</b><span>Where Indian fund houses are putting money, for fund managers and institutional desks</span></div>
<div class="find"><input type="text" role="combobox" aria-expanded="false" aria-controls="hits" aria-autocomplete="list" aria-label="Find a stock or fund house" placeholder="Find a stock or fund house" autocomplete="off" spellcheck="false"><ul class="hits" id="hits" role="listbox"></ul></div></div>
<div class="hero"><button class="door" data-to="equities"><b>Equities</b><em>Research and valuation for fund managers</em></button>
<button class="door" data-to="sales"><b>Sales</b><em>Fund holdings and call lists for institutional desks</em></button>
<div class="say" aria-live="polite"><button class="back" hidden></button><h1 class="hd"></h1><p class="sub"></p><div class="acts"></div></div></div>
<p class="key"><span><i></i>bought</span><span><i class="o"></i>sold</span><span class="when"></span></p>
<div class="stage"></div><div class="rest" hidden><p></p><span><i></i></span><button></button></div><section class="all" hidden></section><button class="more"></button></main>
<section class="book" aria-label="Every fund house and stock"><div class="bh"><div><h2 class="bt"></h2><p></p></div><div class="sort" role="group" aria-label="Order"></div></div><div class="cols"><div></div><div></div></div>
<footer>Research only, not investment advice. Source: monthly portfolio disclosures of the fund houses, and AMFI.</footer></section>"""
INSIDE = """<section class="pg in" aria-label="Money between fund houses and stocks"><canvas aria-hidden="true"></canvas>
<div class="bar"><p class="key"><span><i></i>bought</span><span><i class="o"></i>sold</span><span class="when"></span></p>
<div class="find"><input type="text" role="combobox" aria-expanded="false" aria-controls="hits" aria-autocomplete="list" aria-label="Find a stock or fund house in the picture" placeholder="Find a stock or fund house" autocomplete="off" spellcheck="false"><ul class="hits" id="hits" role="listbox"></ul></div></div>
<div class="say" aria-live="polite"><button class="back" hidden></button><h2 class="hd"></h2><p class="sub"></p><div class="acts"></div></div>
<div class="stage"></div><div class="rest" hidden><p></p><span><i></i></span><button></button></div><section class="all" hidden></section></section>"""
CSS = """<style>@font-face{font-family:Archivo;src:url(app/static/archivo-latin.woff2) format("woff2");font-weight:100 900;font-stretch:62% 125%;font-display:swap}
html,body,.stApp{background:#0c0c0c!important;color-scheme:dark}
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


@st.cache_resource(show_spinner=False)
def ready_sales(wait=15):
    """The first visitor to Sales waited half a minute while it read every house's books. Read them while people look at the front page: once per server, and shared by everyone."""
    def read():
        time.sleep(wait)                                           # the front page first: reading takes the whole processor for a while
        try:
            import search
            search.everything()
        except Exception as e:
            print("Sales not read ahead:", type(e).__name__, str(e)[:200], flush=True)
    threading.Thread(target=read, daemon=True, name="read-ahead").start()


def where(go):
    """(half, address) for a choice on the front page. The Sales card always opens Fund houses: without an address, Sales would reopen the house seen last in this visit."""
    to = "sales" if go.get("to") == "sales" else "equities"
    if to == "sales" and go.get("house") in {h[0] for h in data()["houses"]}:
        return to, {"provider": go["house"]}
    if company(go.get("stock")):
        return to, {"stock": go["stock"]}
    return to, {"provider": "home", "view": "houses"} if to == "sales" else {}


def inside():
    """The front page's picture within Sales, on What changed: the same trades, without the doors or the way to the research."""
    draw = st.components.v2.component("money_map_in", html=INSIDE, css=(HERE / "front/map.css").read_text(encoding="utf-8"), js=(HERE / "front/map.js").read_text(encoding="utf-8"))
    go = draw(key="map_in", data={**data(), "inside": True}, on_go_change=lambda: None).go
    if isinstance(go, dict):
        _, q = where({**go, "to": "sales"})
        if "provider" in q:
            st.session_state["provider"] = q["provider"]
        st.query_params.from_dict(q)
        st.rerun()


BESIDE = """.pg.in{min-height:100svh;box-sizing:border-box;padding:40px 30px 34px;border:0;border-radius:0;display:flex;flex-direction:column;justify-content:center}.in .find,.in .rest,.in .all,.in .acts{display:none!important}.in .bar{justify-content:center}
.in .say{min-height:0;margin:22px 0 6px}.in .hd{font-size:clamp(22px,2.2vw,34px)}.in .stage{height:min(62svh,620px)}"""


def beside():
    """The same picture next to the username: names can be followed, nothing opens from it."""
    draw = st.components.v2.component("money_map_by", html=INSIDE, css=(HERE / "front/map.css").read_text(encoding="utf-8") + BESIDE, js=(HERE / "front/map.js").read_text(encoding="utf-8"))
    draw(key="map_by", data={**data(), "inside": True}, on_go_change=lambda: None)


def page(equities, sales):
    st.set_page_config(page_title="India Equity Desk", page_icon=str(HERE / "static/icon.png"), layout="wide", initial_sidebar_state="collapsed")
    st.html(CSS)
    draw = st.components.v2.component("money_map", html=HTML, css=(HERE / "front/map.css").read_text(encoding="utf-8"), js=(HERE / "front/map.js").read_text(encoding="utf-8"))
    ready_sales()
    go = draw(key="map", data=data(), on_go_change=lambda: None).go
    if not isinstance(go, dict):
        return
    signin.enter()
    to, q = where(go)
    st.switch_page(sales if to == "sales" else equities, query_params=q)
