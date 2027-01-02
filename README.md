# India Equity Desk: one app, two doors

* `streamlit_app.py` the front page (`doors.py`), `/equities` and `/sales`.
* The front page draws `flows.json` (made by `make_flows.py` in `refresh.yml`): `front/map.js` is the page, `front/scene.src.js` the 3D ribbons, built into `static/scene.js` (the command is in its first lines).
* `ways.py` adds the "Front page" button to both dashboards and opens them on the stock picked there. Sales is for brokers, Equities for research: neither links into the other.
* `equities/` and `sales/` are copies of the two projects. `refresh.yml` brings in their newest figures every three hours. Code is changed here, not in the older projects.
* `equities/config/calls.json`: `calls_enabled` is false, so the research side shows flags to look at instead of buy and sell verdicts (`equities/wording.py`). Set it to true for the old words.
* `market.json` (made by `make_market.py`) is what Sales takes from the research side: last closes and broker views. Upside always uses those closes.
* `together.py` lets the two share one program, and keeps the sales side from writing to GitHub until `SALES_SAVES = "on"` is in Secrets.
* `check.yml` (Actions, by hand) runs the tests and measures memory on Linux. A free Streamlit app is stopped at about 2.7 GB.

On Streamlit: main file `streamlit_app.py`, Python 3.14.
