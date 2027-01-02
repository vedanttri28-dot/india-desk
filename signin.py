"""The username screen in front of Equities and Sales. It keeps the two halves apart; it is not a lock: there is no password, and a username is all it asks.
To let somebody in, add their username and the section it opens to USERS, in small letters. Nothing else needs to change."""
import html
import json
import os
import re

import streamlit as st

USERS = {"equities": "equities", "sales": "sales", "admin": "both"}   # admin opens both halves, and alone sees Fetch months, Upload files and Export Excel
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
.st-key-gate_art{background:linear-gradient(150deg,var(--one),var(--two));min-height:100svh;justify-content:center}
.fr{max-width:720px;margin:0 auto;padding:36px clamp(24px,4vw,64px);color:#fff;font-family:"Plus Jakarta Sans",system-ui,sans-serif}
.fr h2{margin:0;padding:0;color:#fff;font:520 clamp(26px,2.3vw,36px)/1.16 Fraunces,Georgia,serif;letter-spacing:-.015em;text-wrap:balance}
.fr p{margin:14px 0 0;color:#ffffffd9;font-size:16px;line-height:1.5;font-family:inherit!important}
.fr h3{margin:20px 0 0;padding:0;color:#fff;font:650 16px/1.3 "Plus Jakarta Sans",system-ui,sans-serif}.fr dl{display:grid;grid-template-columns:1fr 1fr;gap:10px 28px;margin:8px 0 0!important;padding:0!important}.fr dt{font-weight:650;font-size:15.5px}.fr dl>div{margin:0;padding:0}.fr dt,.fr dd{margin-left:0!important;padding-left:0!important}.fr dd{margin:2px 0 0!important;color:#ffffffd9;font-size:14.5px;line-height:1.4}
.fr ul{list-style:none;margin:8px 0 0;padding:0}.fr li{margin-left:0!important;display:grid;grid-template-columns:minmax(96px,24%) 1fr minmax(92px,auto);gap:16px;align-items:center;min-height:32px;margin:0;font-size:16px}
.fr li u{height:14px;border-radius:0 4px 4px 0;background:#fff;text-decoration:none}.fr li.all u{background:#ffffff73}.fr li b{font-weight:650;text-align:right;font-variant-numeric:tabular-nums}.fr li small{display:block;font-size:13.5px;font-weight:450;color:#ffffffcc}
.fr .src{font-size:13.5px;color:#ffffffc7}
.fr .lk{margin-top:22px;padding-top:16px;border-top:1px solid #ffffff4d}.fr .lk h3{margin:0 0 6px;padding:0;color:#fff;font:650 17px/1.3 "Plus Jakarta Sans",system-ui,sans-serif}
.fr .lk div{display:flex;gap:12px;align-items:center;min-height:36px;color:#ffffffe6;font-size:15.5px}.fr .lk div::before{content:"";flex:none;width:16px;height:16px;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='white' stroke-width='1.6'%3E%3Crect x='2.5' y='7' width='11' height='7' rx='1.5'/%3E%3Cpath d='M5 7V5a3 3 0 0 1 6 0v2'/%3E%3C/svg%3E")}
@media(max-width:900px){.st-key-gate_page{display:block!important}.st-key-gate_side{min-height:0!important}.st-key-gate_art{min-height:0!important}.gt .br{margin-bottom:22px}.fr{padding:34px 20px 40px}.fr dl{grid-template-columns:1fr}}
@media(prefers-reduced-motion:reduce){[data-testid="stForm"] button{transition:none}}</style>"""
# section -> what it holds, its two colours and the tint of the page behind the form
LOOK = {"equities": ("Research and valuation for fund managers", "#35399b", "#7a2b63", "#e3e1f4"), "sales": ("Fund holdings and call lists for institutional desks", "#0b1f3a", "#2c63a8", "#fce3d2")}


HERE = os.path.dirname(os.path.abspath(__file__))
# what stays behind the username: named, never shown, so that no figure of it reaches the browser
REST = {"equities": ("Which shares pass these checks today", "Owners, results, earnings calls and value of every company", "Your fund against its benchmark and its rivals"),
        "sales": ("The other houses, fund by fund and month by month", "What every manager bought and sold last month", "Who to call today, and about which stock")}


# the four tests of equities/dashboard/breakouts.py SIGNS, in words a first visitor can follow
CHECKS = (("Near its high", "Price within 5% of its highest in a year"), ("Cheap for its sales", "Market value against yearly sales is lower than at half of all shares"),
          ("Few big owners", "Funds, insurers and foreign funds hold less of it than of half of all shares"), ("Returns rising", "Return on capital improved more in three years than at half of all shares"))


def finding(section):
    """One result of ours, free to read: (headline, a line under it, [(label, value, words, small words, is it the average)], source, what the bars count, [(check, what it means)])."""
    if section == "equities":
        with open(os.path.join(HERE, "equities/config/breakout_study.json"), encoding="utf-8") as f:
            d = json.load(f)["double"]
        by = {int(k): v[0] for k, v in d["by"].items()}
        name = lambda n: f"Passed {n or 'none'}"
        rows = [(name(n), by[n], f"{by[n]} in 100", "", False) for n in sorted(by)] + [("All shares", d["all"][0], f"{d['all'][0]} in 100", "", True)]
        return (f"Shares that passed {'three or four' if by[3] == by[4] else 'all four'} of our checks had doubled two years later {by[4]} times in 100. Those that passed none, {by[0]}.",
                "This was backtested. At every month end from January 2020 to November 2024 we ran four checks on each share, using only prices and accounts already out, then looked at its price two years later.", rows,
                f"Backtest of {d['n']:,} month end readings of {d['all'][2]} companies. The checks were chosen after studying some of the same years, and companies that failed and left the market are missing, so the counts lean high. The past, not a forecast.",
                "Shares that had doubled two years later, out of every 100", CHECKS)
    with open(os.path.join(HERE, "flows.json"), encoding="utf-8") as f:
        d = json.load(f)["outside"]
    lakh = lambda cr: f"₹{cr / 1e5:.2f} lakh crore"
    return (f"Equity funds keep {lakh(d['out'])} outside Indian shares. Five houses hold {100 * sum(t[1] for t in d['top']) / d['out']:.0f}% of it.",
            "Cash, bonds, foreign shares and futures margin. The cash in it is what a manager can put to work.", [(h, cr, f"₹{rupees(cr)} cr", f"{pc}% of its {lakh(size[0]) + ' in ' if size else ''}equity funds", False) for h, cr, pc, *size in d["top"]],
            f"{d['funds']} equity funds of {d['houses']} mutual fund houses, {lakh(d['cr'])} in all. Month end portfolios, {d['month']}.", "Money outside Indian shares", ())


def rupees(n):
    """1,23,456"""
    a, b = str(int(n))[:-3], str(int(n))[-3:]
    return (re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", a) + "," if a else "") + b


def free(section):
    """The panel beside the username: one finding, then what opens after signing in."""
    e = html.escape
    try:
        head, line, rows, src, counts, checks = finding(section)
    except (OSError, KeyError, ValueError):                         # the figures are being copied: the way in must still work
        head, line, rows, src, counts, checks = LOOK[section][0], "", [], "", "", ()
    top = max((r[1] for r in rows), default=1)
    bars = "".join(f'<li{" class=all" if avg else ""}><span>{e(n)}</span><u style="width:{100 * v / top:.1f}%"></u><b>{e(w)}{f"<small>{e(s)}</small>" if s else ""}</b></li>' for n, v, w, s, avg in rows)
    four = f'<h3>The four checks</h3><dl>{"".join(f"<div><dt>{e(n)}</dt><dd>{e(t)}</dd></div>" for n, t in checks)}</dl>' if checks else ""
    return f'<section class="fr"><h2>{e(head)}</h2><p>{e(line)}</p>{four}<h3>{e(counts)}</h3><ul>{bars}</ul><p class="src">{e(src)}</p><div class="lk"><h3>Log in to see the rest</h3>{"".join(f"<div>{e(x)}</div>" for x in REST[section])}</div></section>'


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
                    st.session_state[KEY] = {**st.session_state.get(KEY, {}), **{s: name for s in ("equities", "sales") if s == section or USERS[name] == "both"}}
                    st.rerun()
                st.html(f'<div class="gt"><p class="no" role="alert">{NO}</p></div>')
            if st.button("Back to the front page", key="gate_back"):
                st.switch_page(home, query_params={})
        with st.container(key="gate_art"):
            st.html(free(section))
