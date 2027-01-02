"""What Equities says, set beside a call of Sales. Run from sales/:  py -m unittest tests.test_agree -v"""
import os
import sys
import unittest
from unittest import mock

import pandas as pd

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import agree as AG  # noqa: E402
import market as MK  # noqa: E402

SAYS = {"I1": ("sell", 1, 3, ""), "I2": ("buy", 4, 0, ""), "I3": ("wait", 2, 2, ""), "I4": ("wait", 0, 3, "")}
CODES = {f"{k} IN": f"I{k}" for k in "1234"}


class Agree(unittest.TestCase):
    def setUp(self):
        for p in (mock.patch.object(AG, "readings", return_value=SAYS), mock.patch.object(MK, "codes", return_value=CODES)):
            p.start(), self.addCleanup(p.stop)

    def test_a_buy_against_bad_flags_goes_last_with_its_note_and_link(self):
        x = pd.DataFrame({"BB": ["1 IN", "2 IN", "3 IN", "4 IN", "9 IN"], "house": list("abcde"), "score": [99, 10, 50, 98, 5]})
        t = AG.shown(AG.beside(x, [True] * 5))
        self.assertEqual(list(t["BB"]), ["2 IN", "3 IN", "9 IN", "1 IN", "4 IN"])
        self.assertEqual((t["says"].iloc[-1], t["page"].iloc[-2], t["page"].iloc[2]), (AG.BAD, "/equities?stock=I1", None))

    def test_a_sell_is_read_the_other_way_round(self):
        x = pd.DataFrame({"BB": ["1 IN", "2 IN"], "score": [1, 2]})
        self.assertEqual(list(AG.beside(x, [False, False])["tier"]), [0, 2])

    def test_a_call_moved_down_stays_on_a_short_list(self):
        x = pd.DataFrame({"BB": ["1 IN", "2 IN", "3 IN"], "house": ["a", "a", "a"], "score": [99, 10, 5]})
        t = AG.shown(AG.beside(x, [True] * 3), by="house")
        self.assertEqual(list(t["BB"]), ["2 IN", "1 IN"])
        self.assertEqual(len(AG.shown(AG.beside(x, [True] * 3), n=1)), 2)

    def test_one_stock(self):
        self.assertEqual(AG.note("1 IN", "Buy"), (AG.BAD, "/equities?stock=I1"))
        self.assertEqual(AG.note("2 IN", "SELL")[0], AG.GOOD)
        self.assertIsNone(AG.note("2 IN", "BUY")), self.assertIsNone(AG.note("3 IN", "SELL"))


class Saved(unittest.TestCase):
    def test_market_json_carries_the_answers(self):
        self.assertGreater(len(AG.readings()), 400)


if __name__ == "__main__":
    unittest.main()
