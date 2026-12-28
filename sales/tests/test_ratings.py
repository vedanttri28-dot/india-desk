"""Whose ratings Sales uses: the reader's file is checked row by row and never reaches a shared cache. Run:
    py -m unittest tests.test_ratings -v
"""
import os
import sys
import unittest
from unittest import mock

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine as E  # noqa: E402
import ratings as R  # noqa: E402


class Session(unittest.TestCase):
    def setUp(self):
        self.ss = {}
        p = mock.patch.object(R, "ss", self.ss)
        p.start()
        self.addCleanup(p.stop)


class Upload(Session):
    def test_the_sample_file_works(self):
        got, bad = R.parse(R.SAMPLE.encode(), "sample.csv")
        self.assertEqual((list(got["ticker"]), bad), (["TCS IN", "INFO IN", "RELIANCE IN"], []))

    def test_each_bad_row_says_why(self):
        got, bad = R.parse(b"Stock,Rating,Target,Date\nTCS,Buy,3000,2026-12-01\nNo Such Co,Buy,10,2026-12-01\nINFY,Maybe,abc,someday\n", "x.csv")
        self.assertEqual(len(got), 1)
        self.assertIn("Row 3", bad[0])
        self.assertTrue(all(w in bad[1] for w in ("Row 4", "Maybe", "target", "date")))

    def test_missing_column_and_unreadable_file(self):
        self.assertIn("Target", R.parse(b"Stock,Rating,Date\nTCS,Buy,2026-12-01\n", "x.csv")[1][0])
        self.assertIsNone(R.parse(b"\x00\x01", "x.xlsx")[0])

    def test_a_link_that_is_not_a_web_address_is_dropped(self):
        got, _ = R.parse(b"Stock,Rating,Target,Date,Link\nTCS,Buy,3000,2026-12-01,javascript:alert(1)\n", "x.csv")
        self.assertEqual(got["link"][0], "")


class Source(Session):
    def test_consensus_without_any_file(self):
        c = E.load_coverage()
        self.assertGreater(len(c), 400)
        self.assertTrue(set(E.COVERAGE_COLS) <= set(c.columns))
        self.assertTrue((c["brokers"] == c["buys"] + c["holds"] + c["sells"]).all())

    def test_own_file_changes_the_pages_and_goes_away(self):
        self.assertTrue(R.use(R.SAMPLE.encode(), "s.csv")[0])
        self.assertEqual((R.source(), len(E.load_coverage())), (R.MINE, 3))
        R.forget()
        self.assertEqual(R.source(), R.STREET)

    def test_own_file_never_enters_the_shared_cache(self):
        seen = []

        @R.cached()
        def f(x):
            seen.append(R.source())
            return f"{R.source()} {x}"
        R.use(R.SAMPLE.encode(), "s.csv")
        self.assertEqual((f(1), f(1), len(seen)), ("My ratings 1", "My ratings 1", 1))
        with mock.patch.object(R, "ss", {}):                 # the next visitor
            self.assertEqual(f(1), "Consensus 1")
        self.assertEqual(f(1), "My ratings 1")

    def test_the_majority_decides(self):
        self.assertEqual([R.verdict(*v) for v in ((6, 3, 1), (5, 5, 0), (1, 2, 7), (0, 0, 0))], ["Buy", "Hold", "Sell", "Hold"])


if __name__ == "__main__":
    unittest.main()
