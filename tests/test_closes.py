"""The latest closes behind both halves. Run from the top folder:  py -m unittest tests.test_closes -v"""
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE / "equities"), str(HERE / "sales")]
import closes  # noqa: E402
import fresh  # noqa: E402

at = lambda s: int(datetime.fromisoformat(s + "+05:30").timestamp())
BAR = {"symbol": "AAA.NS", "response": [{"timestamp": [at("2026-12-31T09:15"), at("2027-01-01T09:15")], "indicators": {"quote": [{"close": [46.53, None]}]}, "meta": {"regularMarketPrice": 47.08, "regularMarketTime": at("2027-01-01T15:29")}}]}
now = lambda s: datetime.fromisoformat(s + "+05:30")


class Reading(unittest.TestCase):
    def test_the_newest_session_comes_from_the_quote_while_its_bar_is_empty(self):
        self.assertEqual(closes.rows(BAR, now("2027-01-02T11:00")), [["2026-12-31", 46.53], ["2027-01-01", 47.08]])

    def test_a_price_during_the_session_is_not_a_close(self):
        self.assertEqual(closes.rows(BAR, now("2027-01-01T15:10"))[-1][0], "2026-12-31")
        self.assertEqual(closes.rows(BAR, now("2027-01-01T16:05"))[-1][0], "2027-01-01")

    def test_a_stock_without_an_answer_keeps_its_saved_close_and_says_so(self):
        import market as MK
        got = {"rows": {"I1": [["2026-12-24", 10.0], ["2027-01-01", 12.0]]}, "day": "2027-01-01", "read": "r"}
        with mock.patch.object(closes, "latest", return_value=got), mock.patch.object(closes, "saved", return_value={"close": {"I1": [10.0, "2026-12-24"], "I2": [20.0, "2026-12-24"]}, "day": "2026-12-24"}):
            MK._kept.pop("s", None)
            m = MK.read()
            self.assertEqual((m["close"]["I1"], m["close"]["I2"], m["day"]), ([12.0, "2027-01-01"], [20.0, "2026-12-24"], "2027-01-01"))
            self.assertEqual(m["late"], {"I2": "Price from 24 Dec 2026, live fetch failed"})
        MK._kept.pop("s", None)

    def test_a_split_since_the_saved_close_is_seen(self):
        got = {"rows": {"I1": [["2026-12-24", 20.0], ["2027-01-01", 21.0]]}, "day": "2027-01-01", "read": "r"}
        with mock.patch.object(closes, "latest", return_value=got), mock.patch.object(closes, "saved", return_value={"close": {"I1": [100.0, "2026-12-24"]}, "day": "2026-12-24"}):
            self.assertEqual(closes.prices()["I1"], (21.0, "2027-01-01", True, .2))

    def test_nothing_from_yahoo_leaves_the_saved_closes(self):
        with mock.patch.object(closes, "latest", return_value=None):
            self.assertEqual(closes.day(), closes.saved()["day"])
            self.assertGreater(len(closes.prices()), 800)


class Overlay(unittest.TestCase):
    def test_the_growth_rule_gives_back_what_it_was_made_from(self):
        r = {"price": 100.0, "mcap_cr": 1000.0, "pe": 20.0, "pb": 2.0, "fcf_yield": .05, "ev_ebitda": 12.0, "netdebt_ebitda": 2.0, "fcf_base": 50.0, "implied_g_11": None, "implied_g_12": .1, "implied_g_13": None}
        self.assertEqual((fresh.moved(r, 110.0, "d", 1.0)["pe"], round(fresh.moved(r, 110.0, "d", 1.0)["ev_ebitda"], 6)), (22.0, 13.0))
        g = fresh.needs(24.0, .12, None)
        q = (1 + g) / 1.12
        self.assertAlmostEqual(sum(q ** t for t in range(1, 11)) + q ** 10 * 1.05 / .07, 24.0, places=1)
        self.assertEqual(fresh.moved(r, 20.0, "d", .2)["pe"], 20.0)                # a split is not a fall

    def test_newer_sessions_sit_on_top_and_the_saved_file_is_untouched(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as box:
            box = Path(box)
            (box / "data").mkdir()
            main, live = box / "data/research.db", box / "live.db"
            for p, d, c in ((main, "2026-12-24", 52.83), (live, "2027-01-01", 47.08)):
                con = sqlite3.connect(p)
                con.execute("CREATE TABLE price_daily (entity, date, close)"), con.execute("CREATE TABLE valuation_snapshot (isin, price)")
                con.execute("INSERT INTO price_daily VALUES ('I1', ?, ?)", (d, c)), con.execute("INSERT INTO valuation_snapshot VALUES ('I1', ?)", (c,))
                con.commit(), con.close()
            before = main.read_bytes()
            with mock.patch.dict(fresh._at, file=live, cols="entity,date,close"):
                con = fresh.over(sqlite3.connect(f"file:{main.as_posix()}?mode=ro", uri=True), f"file:{main.as_posix()}?mode=ro")
            self.assertEqual(con.execute("SELECT date, close FROM price_daily ORDER BY date").fetchall(), [("2026-12-24", 52.83), ("2027-01-01", 47.08)])
            self.assertEqual(con.execute("SELECT price FROM valuation_snapshot").fetchall(), [(47.08,)])
            con.close()
            self.assertEqual(main.read_bytes(), before)

    def test_the_month_end_table_takes_the_newer_closes(self):
        sys.path.insert(0, str(HERE / "equities/dashboard"))
        import boat
        import everybody
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as box:
            box = Path(box)
            (box / "data").mkdir()
            for p, rows in ((box / "data/ohlc.db", [("I1", "2026-11-30", 50), ("I1", "2026-12-24", 40), ("I2", "2026-12-24", 7), ("I3", "2026-11-30", 9)]), (box / "live.db", [("I1", "2026-12-31", 20), ("I1", "2027-01-01", 21)])):
                con = sqlite3.connect(p)
                con.execute("CREATE TABLE ohlc (isin, date, o, h, l, c, v, val)"), con.execute("CREATE TABLE done (date)"), con.execute("CREATE TABLE action (isin, date, factor)")
                con.executemany("INSERT INTO ohlc (isin, date, c) VALUES (?,?,?)", rows), con.executemany("INSERT INTO done VALUES (?)", [("2026-11-30",), ("2026-12-24",)])
                con.commit(), con.close()
            plain = sqlite3.connect
            with mock.patch.object(everybody, "ROOT", box), mock.patch.dict(boat.STORE, now={}), mock.patch.dict(fresh._at, file=box / "live.db"), \
                    mock.patch.object(sqlite3, "connect", lambda db, *a, **k: fresh.over(plain(db, *a, **k), db)):
                t = everybody.prices(None)
        self.assertEqual(t["I1"].tolist(), [50, 20, 21])
        self.assertEqual(t["I2"].tolist()[1:], [7, 7])                            # no newer close: the last one stands
        self.assertNotEqual(t["I3"].iloc[-1], t["I3"].iloc[-1])                   # gone before the saved month ended: stays empty


class Renewal(unittest.TestCase):
    """New closes reach every page in one go, and a question asked meanwhile never mixes two days."""
    def server(self):
        import threading
        import types
        boat = types.SimpleNamespace(STORE={"now": {("pm_list", 1): "old", ("calls_list", 1): "kept"}, "lock": threading.RLock()}, BUILD=threading.local())
        return types.SimpleNamespace(boat=boat, HOT={"x": 1}, HOTL=threading.Lock(), plain=None)

    def setUp(self):
        for d in (fresh._at, fresh._bars):
            p = mock.patch.dict(d)
            p.start(), self.addCleanup(p.stop)
        fresh._at.update(day=None, file=None, more=None, turn=0)
        fresh._bars.update(read=None, whole=None, bars={}, file=True)

    def test_new_closes_drop_what_rested_on_the_old_ones_and_nothing_else(self):
        s = self.server()
        with mock.patch.object(fresh, "gather", return_value=({"day": "2027-01-01", "read": "r1", "rows": {}}, {})), mock.patch.object(fresh, "write", return_value=(Path("a.db"), ["entity"])) as w, \
                mock.patch.object(fresh, "sweep"), mock.patch.object(fresh.brokerday, "lay"), mock.patch("builtins.print"):
            self.assertEqual((fresh.renew(s), fresh.renew(s)), (True, False))             # the same closes are laid once
        self.assertEqual((w.call_count, s.boat.STORE["now"], s.HOT, fresh._at["day"]), (1, {("calls_list", 1): "kept"}, {}, "2027-01-01"))

    def test_a_start_opens_on_the_day_on_file_and_the_same_live_day_changes_nothing(self):
        got = {"day": "2027-01-01", "read": "r1", "missing": 0, "rows": {"I1": [["2026-12-20", 9.0], ["2026-12-24", 10.0], ["2027-01-01", 12.0]]}}
        fresh._bars.update(read="r1", whole="2027-01-01", bars={"I1": {d: (d, 1, 2, 1, 2, 9) for d in ("2026-12-24", "2027-01-01")}})
        with tempfile.TemporaryDirectory() as t, mock.patch.object(closes, "saved", return_value={"close": {}, "day": "2026-12-24"}), mock.patch.object(fresh, "BOX", Path(t)), mock.patch.object(fresh, "HERE", Path(t) / "x"):
            self.assertTrue(fresh.keep(t, got))
            d = fresh.kept()
            self.assertEqual((d["rows"]["I1"], [b[0] for b in d["bars"]["I1"]]), ([["2026-12-24", 10.0], ["2027-01-01", 12.0]], ["2027-01-01"]))
            fresh._bars.update(read=None, whole=None, bars={}, file=False)
            with mock.patch.object(fresh, "write", return_value=(Path("a.db"), ["entity"])) as w, mock.patch.object(fresh, "sweep"), mock.patch.object(fresh.brokerday, "lay"), mock.patch("builtins.print"), \
                    mock.patch.object(closes, "latest", return_value={**got, "read": "r2"}), mock.patch.object(closes, "known", return_value=(None, False)), mock.patch.object(fresh, "bar") as b:
                s = self.server()
                self.assertEqual((fresh.first(s), fresh.renew(s)), (True, False))
                self.assertEqual((w.call_count, b.call_count), (1, 0))

    def test_no_answer_changes_nothing_and_says_so(self):
        s = self.server()
        with mock.patch.object(fresh, "gather", return_value=(None, {})), mock.patch.object(fresh.brokerday, "lay"):
            self.assertFalse(fresh.renew(s))
        self.assertEqual(len(s.boat.STORE["now"]), 2)
        with mock.patch.object(closes, "known", return_value=(None, True)):
            self.assertEqual(fresh.state(), (None, True))

    def test_the_loading_note_goes_once_the_newer_day_is_laid(self):
        with mock.patch.object(closes, "known", return_value=("2027-01-01", False)):
            self.assertEqual(fresh.state(), ("2027-01-01", False))
            fresh._at["day"] = "2027-01-01"
            self.assertEqual(fresh.state(), (None, False))

    def test_an_answer_worked_out_across_a_change_is_worked_out_again(self):
        s, seen = self.server(), []

        def plain(name, qs):
            seen.append(fresh._at["turn"])
            if len(seen) == 1:
                fresh._at["turn"] += 1
            return fresh._at["turn"]
        s.plain = plain
        fresh.steady(s)
        self.assertEqual((s.plain("f_pm", {}), seen), (1, [0, 1]))

    def test_highs_and_lows_are_asked_again_only_while_the_newest_day_is_empty(self):
        T, full = {"I1": "A.NS", "I2": "B.NS"}, [("2027-01-01", 1, 2, 1, 2, 9)]
        for answer, asked in ((full, 2), ([("2027-01-01", 1, 2, 1, 2, None)], 4)):
            fresh._bars.update(read=None, whole=None, bars={})
            with mock.patch.object(closes, "tickers", return_value=T), mock.patch.object(fresh, "bar", return_value=answer) as b, mock.patch.object(fresh, "keep"):
                for read in ("r1", "r1", "r2"):
                    with mock.patch.object(closes, "latest", return_value={"day": "2027-01-01", "read": read, "rows": dict.fromkeys(T, [])}):
                        fresh.gather()
            self.assertEqual(b.call_count, asked)


if __name__ == "__main__":
    unittest.main()
