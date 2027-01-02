"""The username screen in front of Equities and Sales. It keeps the two halves apart; it is not a lock: there is no password, and a username is all it asks.
To let somebody in, add their username and the section it opens to USERS, in small letters. Nothing else needs to change."""
import html
import os
import re

import streamlit as st

USERS = {"equities": "equities", "sales": "sales"}
KEY = "signed_in"                                                  # section -> username, kept while the tab is open
NO = "That username doesn't open this section"
CSS = """<style>@font-face{font-family:Fraunces;src:url(app/static/fraunces-latin.woff2) format("woff2");font-weight:100 900;font-display:swap}
@font-face{font-family:"Plus Jakarta Sans";src:url(app/static/plus-jakarta-sans-latin.woff2) format("woff2");font-weight:200 800;font-display:swap}
@font-face{font-family:Archivo;src:url(app/static/archivo-latin.woff2) format("woff2");font-weight:100 900;font-stretch:62% 125%;font-display:swap}
html,body,.stApp{background:#f6f3ec!important;color-scheme:light}
header[data-testid="stHeader"],footer,[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"],[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="InputInstructions"]{display:none!important}
.stMainBlockContainer{max-width:none!important;padding:0!important}[data-stale],[data-stale] *{opacity:1!important}
.stApp :is(p,label,input,button){font-family:"Plus Jakarta Sans",system-ui,sans-serif!important}
.stMainBlockContainer>.stVerticalBlock{gap:0!important}
.st-key-gate_page{display:grid!important;grid-template-columns:minmax(400px,38%) minmax(0,1fr);gap:0!important;min-height:100svh}
.st-key-gate_page>*{width:auto!important;min-width:0!important}
.st-key-gate_side{justify-content:center;gap:14px!important;padding:48px clamp(28px,4.6vw,76px);min-height:100svh;box-sizing:border-box;background:linear-gradient(168deg,var(--tint) 0%,#f6f3ec 52%)}
.gt .br{margin:0 0 34px;color:#1f1b16;font-size:15px;font-weight:650}
.gt h1{margin:0;padding:0;color:#1f1b16;font:560 clamp(52px,5.6vw,84px)/.96 Fraunces,Georgia,serif;letter-spacing:-.03em}
.gt .ab{margin:20px 0 14px;max-width:36ch;color:#5a6270;font-size:17px;line-height:1.5}
[data-testid="stForm"]{border:0!important;padding:0!important}
[data-testid="stTextInput"] label p{color:#1f1b16!important;font-size:15px!important;font-weight:600}
[data-testid="stTextInput"] [data-baseweb]{background:transparent!important;border:0!important;box-shadow:none!important}
[data-testid="stTextInput"] [data-testid="stTextInputRootElement"]{height:56px!important;background:#fff!important;border:1px solid #cfc8ba!important;border-radius:12px!important;box-shadow:0 1px 2px rgb(31 27 22/.05)!important;transition:border-color .15s,box-shadow .15s}
[data-testid="stTextInput"] [data-testid="stTextInputRootElement"]:focus-within{border-color:var(--one)!important;box-shadow:0 0 0 4px color-mix(in srgb,var(--one) 16%,transparent)!important}
[data-testid="stTextInput"] input{height:54px;padding:0 18px!important;background:transparent!important;color:#1f1b16!important;caret-color:var(--one);font-size:18px!important;border:0!important}
[data-testid="stForm"] button{min-height:56px;border-radius:12px!important;border:0!important;background:linear-gradient(100deg,var(--one),var(--two))!important;box-shadow:0 12px 26px -14px var(--one)!important;margin-top:4px;transition:filter .15s,transform .15s}
[data-testid="stForm"] button p{color:#fff!important;font-size:17px!important;font-weight:650!important}
[data-testid="stForm"] button:hover{filter:brightness(1.1)}[data-testid="stForm"] button:active{transform:scale(.985)}[data-testid="stForm"] button:focus-visible{outline:2px solid var(--one)!important;outline-offset:3px}
.gt .no{margin:0;color:#a8322a;font-size:15.5px}
.st-key-gate_back button{background:none!important;border:0!important;padding:0!important;min-height:44px}.st-key-gate_back button p{color:#5a6270!important;font-size:15px!important;text-decoration:underline;text-underline-offset:5px}.st-key-gate_back button:hover p{color:#1f1b16!important}
@media(max-width:900px){.st-key-gate_page{display:block!important}.st-key-gate_art{display:none!important}.gt .br{margin-bottom:22px}}
@media(prefers-reduced-motion:reduce){[data-testid="stForm"] button{transition:none}}</style>"""
# section -> what it holds, its two colours and the tint of the page behind the form
LOOK = {"equities": ("Research and valuation for fund managers", "#35399b", "#7a2b63", "#e3e1f4"), "sales": ("Fund holdings and call lists for institutional desks", "#0b1f3a", "#2c63a8", "#fce3d2")}


def opens(name, section):
    """The username as we keep it, when it opens this section, or None."""
    name = re.sub(r"\s+", " ", name or "").strip().lower()
    return name if USERS.get(name) == section else None


def who(section):
    name = st.session_state.get(KEY, {}).get(section)
    return opens(name, section)                                    # a name taken off the list is out at its next click


def out():
    st.session_state.pop(KEY, None)
    st.session_state["left"] = True                                # a page that refreshes itself at this very moment would otherwise win, and show the username screen instead of the front page


def left():
    return st.session_state.get("left", False)


def enter():
    """A door was chosen on the front page."""
    st.session_state.pop("left", None)


def ask(section, home):
    """The screen. What the address asked for (a stock, a house) is left in it, so the page opens there afterwards."""
    title = section.capitalize()
    st.set_page_config(page_title=f"{title} · India Equity Desk", page_icon=os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "icon.png"), layout="wide", initial_sidebar_state="collapsed")
    about, one, two, tint = LOOK[section]
    st.html(CSS + f"<style>:root{{--one:{one};--two:{two};--tint:{tint}}}</style>")
    with st.container(key="gate_page"):
        with st.container(key="gate_side"):
            st.html(f'<div class="gt"><p class="br">India Equity Desk</p><h1>{html.escape(title)}</h1><p class="ab">{html.escape(about)}</p></div>')
            with st.form("gate", border=False):
                said = st.text_input("Username", key=f"gate_{section}", autocomplete="username", max_chars=60)
                go = st.form_submit_button("Continue", width="stretch")
            if go:
                name = opens(said, section)
                if name:
                    st.session_state[KEY] = {**st.session_state.get(KEY, {}), section: name}
                    st.rerun()
                st.html(f'<div class="gt"><p class="no" role="alert">{NO}</p></div>')
            if st.button("Back to the front page", key="gate_back"):
                st.switch_page(home, query_params={})
        with st.container(key="gate_art"):
            import doors                                           # late: the front page reads this file too
            doors.beside()
