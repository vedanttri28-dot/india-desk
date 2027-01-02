"""What the one app adds to each dashboard from outside: a way back to the front page, who is signed in with a way out, and opening on the stock picked there.
Nothing leads from one dashboard into the other: Sales stays with what a broker needs, Equities with research."""
import re

import streamlit as st

import doors
import signin

CSS = """div{position:fixed;right:132px;bottom:max(14px,env(safe-area-inset-bottom));z-index:50;display:flex;gap:8px}button{height:40px;padding:0 16px;border-radius:8px;border:1px solid #0b1f3a;background:#0b1f3a;color:#fff;
font:600 15px Archivo,system-ui,sans-serif;cursor:pointer;box-shadow:0 6px 22px rgb(0 0 0/.25)}button:hover{background:#1b3354}button:focus-visible{outline:2px solid #0b1f3a;outline-offset:3px}.out{background:#fdfbf7;color:#1f1b16;border-color:#cfc8ba}.out:hover{background:#efe9df}
.equities .out,.sales{display:none}@media(min-width:1100px){.equities.in{display:none}}@media(max-width:1099px){.equities .out{display:block}}
@media(max-width:760px){.sales:not(.tabs){display:flex}.sales:not(.tabs) .out{display:none}div{right:auto;left:12px}button{padding:0 14px;height:44px}.equities{bottom:calc(74px + env(safe-area-inset-bottom))}}"""
SIDE = """<style>.st-key-signed{padding-bottom:6px}.st-key-signed p{font-size:14px}.st-key-signed button{min-height:36px}.st-key-to_home{margin-bottom:10px}.st-key-to_home button{min-height:40px;justify-content:flex-start}</style>"""
JS = """export default function (c) {
  const out = c.parentElement.querySelector(".out"), b = out.parentElement, home = b.lastElementChild, want = c.data.stock; b.className = c.data.at; home.onclick = () => c.setTriggerValue("home", true); out.onclick = () => c.setTriggerValue("out", true); out.title = "Signed in as " + c.data.who;
  // the research site lives in a frame: it has its own menu, and reads its page from the frame's address
  const menu = c.data.at === "equities" && setInterval(() => { try {
    const d = document.querySelector('iframe[title*="fund_desk"]')?.contentDocument, nav = d?.querySelector("nav.tabs"), bar = d?.querySelector(".top .brand"); if (nav && d.getElementById("signed")) return b.classList.add("in");      // the top bar has Home screen and the menu has Log out: no floating buttons on a computer
    if (!nav || !bar) return;
    const up = d.createElement("button"); up.type = "button"; up.id = "tohome"; up.textContent = "Home screen"; up.title = "Back to the first page, to choose Equities or Sales"; up.onclick = () => home.click(); bar.before(up);
    const p = d.createElement("div"), o = d.createElement("button"); p.id = "signed"; const s = d.createElement("style"); s.textContent = "#tohome{display:none;align-items:center;gap:10px;flex:none;min-height:40px;padding:0 14px;white-space:nowrap;border:1px solid rgb(255 255 255/.45);border-radius:8px;background:none;font:600 14.5px var(--sans);color:#fff;cursor:pointer}#tohome::before{content:'';width:7px;height:7px;border:solid currentColor;border-width:0 0 1.6px 1.6px;transform:rotate(45deg)}#tohome:hover{background:rgb(255 255 255/.16)}#tohome:focus-visible{outline:2px solid currentColor;outline-offset:2px}@media(min-width:1100px){#tohome{display:flex}}#signed{display:none;padding:4px 24px 30px;font:400 14px/1.5 var(--sans);color:var(--soft)}#signed button{display:block;font:550 14px var(--sans);color:var(--ink);text-decoration:underline;text-underline-offset:4px;background:none;border:0;padding:6px 0;cursor:pointer}@media(min-width:1100px){#signed{display:block}}";
    p.append(s, "Signed in as " + c.data.who, o); o.type = "button"; o.textContent = "Log out"; o.onclick = () => out.click(); nav.append(p);
  } catch (e) { clearInterval(menu); } }, 500);
  const stop = () => clearInterval(menu);
  if (!want || b.done === want) return stop;
  const t = setInterval(() => { const f = document.querySelector('iframe[title*="fund_desk"]'); try { if (f?.contentDocument?.readyState !== "complete" || !f.contentWindow.CLIENT) return; f.contentWindow.location.hash = "#/file/" + want; b.done = want; clearInterval(t); } catch (e) { clearInterval(t); } }, 250);
  return () => { clearInterval(t); stop(); };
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
    st.html("<style>.st-key-way{position:absolute!important;width:0!important;height:0!important}.st-key-gate_back{display:none}</style>")
    way = st.components.v2.component("way_home", html='<div><button class="out">Log out</button><button>Home screen</button></div>', css=CSS, js=JS)
    with st.container(key="way"):
        did = way(key="way_home", data={"at": at + (" tabs" if at == "sales" and st.query_params.get("provider", "home") == "home" else ""), "stock": stock, "who": signin.who(at)}, on_home_change=lambda: None, on_out_change=lambda: None)
    left, back = False, st.session_state.get("go_home", False)
    out = st.session_state.get("go_out", False)
    st.session_state.update(go_home=False, go_out=False)
    if at == "sales":
        import editor
        editor.KEEP = tuple(dict.fromkeys((*editor.KEEP, signin.KEY, "left")))      # Sales forgets everything else when the fund house changes
        with st.sidebar, st.container(key="to_home"):
            back = back | st.button("Home screen", key="go_front", icon=":material/arrow_back:", help="Back to the first page, to choose Equities or Sales", width="stretch")
        with st.sidebar, st.container(key="signed"):
            st.html(SIDE)
            st.markdown(f"Signed in as {signin.who(at)}")
            left = st.button("Log out", key="log_out")
    left = left or out or did.out
    if left:
        signin.out()
    if left or back or did.home:
        st.switch_page(home, query_params={})
