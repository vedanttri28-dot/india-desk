"""Upside comes from the last close, never from the price in the ratings sheet. Run:
    py -m unittest tests.test_market -v
"""
import os
import sys
import unittest
from unittest import mock

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import market as MK  # noqa: E402

COV = pd.DataFrame({"ticker": ["AAA IN", "BBB IN"], "rating": ["Buy", "Sell"], "cmp": [100.0, 50.0], "tp": [120.0, 40.0], "upside": [20.0, -20.0]})


class Price(unittest.TestCase):
    def test_close_replaces_the_sheet_price(self):
        with mock.patch.object(MK, "read", return_value={"close": {"I1": [150.0, "2026-12-24"]}, "day": "2026-12-24"}), mock.patch.object(MK, "codes", return_value={"AAA IN": "I1"}):
            c = MK.price(COV)
        self.assertEqual((c["cmp"][0], round(c["upside"][0], 1), c["cmp_date"][0], c["cmp_sheet"][0]), (150.0, -20.0, "24 Dec 2026", 100.0))
        self.assertEqual((c["cmp"][1], c["cmp_date"][1]), (50.0, "from the sheet"))
        self.assertTrue(pd.isna(c["upside"][1]))                    # no close, no upside: never the sheet's
        self.assertEqual(MK.notes(c), [MK.STALE, ""])

    def test_no_file_gives_no_upside(self):
        with mock.patch.object(MK, "read", return_value={"close": {}, "day": None}):
            self.assertTrue(MK.price(COV)["upside"].isna().all())

    def test_which_ratings_disagree(self):
        self.assertEqual([MK.odd(*x) for x in (("BUY", 0.0), ("Accumulate", 5), ("Reduce", 2), ("SELL", -3), ("HOLD", -15), ("HOLD", 4), ("BUY", float("nan")))],
                         [True, False, True, False, True, False, False])


if __name__ == "__main__":
    unittest.main()
