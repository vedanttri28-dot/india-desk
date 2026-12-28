"""One app: a front page with two doors, and behind them the equity research site (/equities) and the broker dashboard (/sales).
equities/ and sales/ are copies of the two projects, refreshed by .github/workflows/refresh.yml. Change the projects, not the copies."""
import streamlit as st

import together

together.join()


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
page = st.navigation([st.Page(front, title="India Equity Desk", default=True), equities, sales], position="hidden")
if page == sales:
    together.saves(saves())
page.run()
