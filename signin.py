"""The username screen in front of Equities and Sales. It keeps the two halves apart; it is not a lock: there is no password, and a username is all it asks.
To let somebody in, add their username and the section it opens to USERS, in small letters. Nothing else needs to change."""
import html
import os
import re

import streamlit as st

USERS = {"equities": "equities", "sales": "sales", "admin": "both"}   # admin opens both halves, and alone sees Fetch months, Upload files and Export Excel
KEY = "signed_in"                                                  # section -> username, kept while the tab is open
NO = "That username doesn't open this section"
CSS = """<style>@font-face{font-family:Archivo;src:url(app/static/archivo-latin.woff2) format("woff2");font-weight:100 900;font-stretch:62% 125%;font-display:swap}
html,body,.stApp{background:radial-gradient(90% 70% at 50% 46%,#1a2028,#10141a 62%,#0a0d11)!important;color-scheme:dark}
header[data-testid="stHeader"],footer,[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"],[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="InputInstructions"]{display:none!important}
.stMainBlockContainer{max-width:460px!important;padding:max(40px,20svh) 22px 60px!important;font-family:Archivo,system-ui,sans-serif}
.stApp :is(p,h1,label,input,button){font-family:Archivo,system-ui,sans-serif!important}
.gt h1{margin:0;padding:0;color:#eceef0;font-size:clamp(34px,8vw,46px);line-height:1.02;font-weight:700;font-stretch:112%;letter-spacing:-.03em}
.gt p{margin:16px 0 8px;color:#a3a9b0;font-size:17px;line-height:1.45}
[data-testid="stForm"]{border:0!important;padding:0!important}
[data-testid="stTextInput"] label p{color:#eceef0!important;font-size:15px!important}
[data-testid="stTextInput"] [data-baseweb],[data-testid="stTextInput"] [data-testid="stTextInputRootElement"]{background:transparent!important;border:0!important;border-radius:0!important;box-shadow:none!important}
[data-testid="stTextInput"] input{height:48px;padding:0 2px!important;background:transparent!important;color:#eceef0!important;caret-color:#74b896;font-size:19px!important;border:0!important}
[data-testid="stTextInput"] [data-testid="stTextInputRootElement"]{height:50px!important;border-bottom:1px solid #8b8985!important}
[data-testid="stTextInput"] [data-testid="stTextInputRootElement"]:focus-within{border-bottom:2px solid #74b896!important}
[data-testid="stForm"] button{min-height:48px;border-radius:24px!important;border:0!important;background:#dfe3e7!important;margin-top:8px}
[data-testid="stForm"] button p{color:#10141a!important;font-size:16px!important;font-weight:650!important}
[data-testid="stForm"] button:hover{background:#fff!important}[data-testid="stForm"] button:focus-visible{outline:2px solid #74b896!important;outline-offset:4px}
.gt .no{margin:2px 0 0;color:#eba49d;font-size:15.5px}
.st-key-gate_back button{background:none!important;border:0!important;padding:0!important;min-height:44px}.st-key-gate_back button p{color:#a3a9b0!important;font-size:15px!important;text-decoration:underline;text-underline-offset:5px}.st-key-gate_back button:hover p{color:#eceef0!important}</style>"""


def opens(name, section):
    """The username as we keep it, when it opens this section, or None."""
    name = re.sub(r"\s+", " ", name or "").strip().lower()
    return name if USERS.get(name) in (section, "both") else None


def who(section):
    name = st.session_state.get(KEY, {}).get(section)
    return opens(name, section)                                    # a name taken off the list is out at its next click


def admin():
    """Is the person on this page signed in as admin?"""
    return any(USERS.get(n) == "both" for n in st.session_state.get(KEY, {}).values())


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
    st.set_page_config(page_title=f"{title} · India Equity Desk", page_icon=os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "icon.png"), layout="centered", initial_sidebar_state="collapsed")
    st.html(CSS)
    st.html(f'<div class="gt"><h1>India Equity Desk</h1><p>Enter your username to open {html.escape(title)}</p></div>')
    with st.form("gate", border=False):
        said = st.text_input("Username", key=f"gate_{section}", autocomplete="username", max_chars=60)
        go = st.form_submit_button("Continue", width="stretch")
    if go:
        name = opens(said, section)
        if name:
            st.session_state[KEY] = {**st.session_state.get(KEY, {}), **{s: name for s in ("equities", "sales") if s == section or USERS[name] == "both"}}
            st.rerun()
        st.html(f'<div class="gt"><p class="no" role="alert">{NO}</p></div>')
    if st.button("Back to the front page", key="gate_back"):
        st.switch_page(home, query_params={})
