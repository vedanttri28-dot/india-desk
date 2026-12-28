"""What the one app adds to each dashboard from outside: a way back to the front page, and opening on the stock picked there.
Nothing leads from one dashboard into the other: Sales stays with what a broker needs, Equities with research."""
import re

import streamlit as st

import doors

CSS = """button{position:fixed;right:132px;bottom:max(14px,env(safe-area-inset-bottom));z-index:50;height:44px;padding:3px 20px 0;border-radius:22px;border:1px solid #4a4845;background:#111112;color:#f1f3fa;
font:600 15px Archivo,system-ui,sans-serif;cursor:pointer;box-shadow:0 6px 22px rgb(0 0 0/.25)}button:hover{background:#33302c}button:focus-visible{outline:3px solid #f0b75c;outline-offset:3px}
@media(max-width:760px){button{right:auto;left:12px}.equities{bottom:calc(74px + env(safe-area-inset-bottom))}}"""
JS = """export default function (c) {
  const b = c.parentElement.querySelector("button"), want = c.data.stock; b.className = c.data.at; b.onclick = () => c.setTriggerValue("home", true);
  if (!want || b.done === want) return;
  // the research site lives in a frame and reads its page from the frame's address
  const t = setInterval(() => { const f = document.querySelector('iframe[title*="fund_desk"]'); try { if (f?.contentDocument?.readyState !== "complete" || !f.contentWindow.CLIENT) return; f.contentWindow.location.hash = "#/file/" + want; b.done = want; clearInterval(t); } catch (e) { clearInterval(t); } }, 250);
  return () => clearInterval(t);
}"""


def add(at, home):
    """Call before the dashboard runs."""
    stock = st.query_params.get("stock", "")
    stock = stock if re.fullmatch(r"IN[A-Z0-9]{10}", stock) else ""
    if at == "sales" and "stock" in st.query_params:
        name = doors.company(stock)
        st.query_params.from_dict({"provider": "home", "view": "call"})
        if name:
            st.session_state["wh_call"] = (0, name)                # the same look-up a broker would make on Who to call
    st.html("<style>.st-key-way{position:absolute!important;width:0!important;height:0!important}</style>")
    way = st.components.v2.component("way_home", html="<button>Front page</button>", css=CSS, js=JS)
    with st.container(key="way"):
        if way(key="way_home", data={"at": at, "stock": stock}, on_home_change=lambda: None).home:
            st.switch_page(home, query_params={})
