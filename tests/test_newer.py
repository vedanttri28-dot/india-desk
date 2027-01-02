"""The daily top-up: what is read, and that a saved day is never replaced."""
import json
import sqlite3
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import newer


class Newer(unittest.TestCase):
    def test_reading(self):
        t = "Index Name,Index Date,Closing Index Value,P/E,P/B,Div Yield,Turnover (Rs. Cr.)\nNifty 50,01-01-2027,25275.5,20.63,3.11,1.35,13830.77\nIndia VIX,01-01-2027,13.4,-,-,-,-\n"
        self.assertEqual(newer.indices(t, date(2027, 1, 1)), {"Nifty 50": [25275.5, 20.63, 3.11, 1.35, 13830.77], "India VIX": [13.4, None, None, None, None]})
        self.assertEqual(newer.indices(t, date(2027, 1, 2)), {})                 # a file served again for another session
        t = "Scheme Code;Scheme Name;Net Asset Value;Date\n7;A;1,010.5;01-Jan-2027\n8;B;N.A.;01-Jan-2027\n9;C;5;01-Jan-2027"
        self.assertEqual(newer.navs(t, {"7", "8"}), {"7": {"2027-01-01": 1010.5}})

    def test_saved_days_stand(self):
        con, new = sqlite3.connect(":memory:"), sqlite3.connect(":memory:")
        for q in ("CREATE TABLE macro_series (id INTEGER PRIMARY KEY, series_id, period, value, unit, layer, source_type, source, source_url, as_of, announced_at, fetched_at, verification)", "CREATE TABLE fund_nav (code, nav_date, nav, announced_at, verification)",
                  "CREATE TABLE index_daily (date, index_name, close, pe, pb, div_yield, turnover_cr, source_file, fetched_at)", "CREATE TABLE price_daily (entity, ticker, kind, date, close, adj_close, source_type, source, source_url, announced_at, fetched_at, vendor_vintage, verification)"):
            con.execute(q)
        new.execute(con.execute("SELECT sql FROM sqlite_master WHERE name = 'price_daily'").fetchone()[0])
        con.execute("INSERT INTO macro_series (id, series_id, period, value) VALUES (5, 'INGS_10Y', '2026-12-23', 7.2)")
        con.execute("INSERT INTO fund_nav VALUES (7, '2026-11-30', 10, '', '')")
        con.execute("INSERT INTO index_daily (date, index_name, close) VALUES ('2026-12-24', 'Nifty 50', 1)")
        row = lambda v: [v, "%", "A", "regulator", "RBI", "u", "t"]
        d = {"macro": {"INGS_10Y": {"2026-12-23": row(9), "2027-01-01": row(7.27)}}, "nav": {"7": {"2026-12-30": 11, "2026-12-31": 12}}, "index": {"2026-12-24": {"Nifty 50": [9, None, None, None, None]}, "2026-12-28": {"Nifty 50": [2, None, None, None, None]}}, "read": "x"}
        with tempfile.TemporaryDirectory() as t:
            newer.KEPT, newer.MINE = Path(t) / "a.json", Path(t) / "b.json"
            newer.KEPT.write_text(json.dumps(d), encoding="utf-8")
            newer.lay(con, new)
        self.assertEqual(new.execute("SELECT period, value FROM macro_series").fetchall(), [("2027-01-01", 7.27)])
        self.assertEqual(new.execute("SELECT date, close FROM price_daily").fetchall(), [("2027-01-01", 7.27)])
        self.assertEqual(new.execute("SELECT date, close FROM index_daily").fetchall(), [("2026-12-28", 2)])
        self.assertEqual(new.execute("SELECT nav_date, nav FROM fund_nav").fetchall(), [("2026-12-31", 12)])      # only the last day of a month that is over
        self.assertEqual(new.execute("SELECT count(*) FROM nav").fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
