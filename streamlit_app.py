"""One app: a front page with two doors, and behind them the equity research site (/equities) and the broker dashboard (/sales).
equities/ and sales/ are copies of the two projects, refreshed by .github/workflows/refresh.yml. Change the projects, not the copies."""
import ctypes
import sys
import threading
import time

import streamlit as st

import together

together.join()

import signin  # noqa: E402  after join, which sets the import paths
import ways  # noqa: E402


def slim():
    """Linux keeps what each thread has freed in a pool of its own, up to eight for every processor, and the app's many threads filled them: 2 GB held for 0.7 GB in use (2 Jan 2027). Two pools, and what is free goes back twice a minute."""
    try:
        c = ctypes.CDLL("libc.so.6")
        c.mallopt(-8, 2)                                                       # M_ARENA_MAX
        while True:
            time.sleep(30)
            c.malloc_trim(0)
    except (OSError, AttributeError):                                          # not Linux
        pass


@st.cache_resource(show_spinner=False)
def early():
    """Once per start: the day's closes are asked for while the first page is on screen, so nobody waits for them after signing in."""
    sys.path.append(str(together.HERE / "equities"))
    import fresh
    threading.Thread(target=fresh.gather, daemon=True).start()
    threading.Thread(target=slim, daemon=True).start()


early()


def saves():
    try:
        return str(st.secrets.get("SALES_SAVES", "")).lower() == "on"
    except FileNotFoundError:
        return False


def front():
    import doors as F
    F.page(equities, sales)


equities = st.Page("equities/streamlit_app.py", title="Equities", url_path="equities")
sales = st.Page("sales/app.py", title="Sales", url_path="sales")
home = st.Page(front, title="India Equity Desk", default=True)
page = st.navigation([home, equities, sales], position="hidden")
if page != home and signin.left():
    st.switch_page(home, query_params={})
elif page != home and not signin.who(page.url_path):
    signin.ask(page.url_path, home)
else:
    if page == sales:
        together.saves(saves())
    if page != home:
        ways.add(page.url_path, home)
    page.run()
