# India Equity Desk: one app, two doors

* `streamlit_app.py` the front page (`doors.py`), `/equities` and `/sales`.
* `equities/` and `sales/` are copies of the two projects. `refresh.yml` brings in their newest version every three hours. Change the projects, never the copies.
* `together.py` lets the two share one program, and keeps the sales side from writing to GitHub until `SALES_SAVES = "on"` is in Secrets.
* `check.yml` (Actions, by hand) runs the tests and measures memory on Linux. A free Streamlit app is stopped at about 2.7 GB.

On Streamlit: main file `streamlit_app.py`, Python 3.14.
