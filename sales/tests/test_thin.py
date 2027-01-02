"""A consensus of too few brokers: shown and labelled everywhere, never a call. Run from sales/:  py -m unittest tests.test_thin -v"""
import os
import sys
import unittest
from unittest import mock

import pandas as pd

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import ratings as RT  # noqa: E402
import signals as S  # noqa: E402
import who as H  # noqa: E402


class Thin(unittest.TestCase):
    def test_the_words(self):
        nan = float("nan")
        self.assertEqual([RT.backed(n) for n in (RT.MIN - 1, RT.MIN, 1, None, nan)], [f"Thin coverage, {RT.MIN - 1} brokers", f"{RT.MIN} brokers", "Thin coverage, 1 broker", "", ""])
        self.assertEqual([RT.thin(n) for n in (RT.MIN - 1, RT.MIN, None, nan)], [True, False, False, False])

    def test_no_call_is_built_on_it(self):
        d = pd.DataFrame([dict(house="h", House="H", Fund="F", FM="M", BB=b, Company=b, fits=1, kind="", aum=1000.0, w=0.0, b=2.0, cap=10.0, gap=-2.0, Mandate="Flexi") for b in ("A IN", "B IN")])
        c = pd.DataFrame({"rating": "BUY", "upside": [155.0, 20.0], "brokers": [3, 26], "price_note": ""}, index=["A IN", "B IN"])
        far = pd.DataFrame(index=pd.MultiIndex.from_tuples([], names=["house", "Fund"]))
        own = pd.DataFrame(columns=["lo", "lo_m", "hi", "hi_m"], index=pd.MultiIndex.from_tuples([], names=["house", "Fund", "Company"]))
        with mock.patch.object(H, "own_way", return_value=(far, own, pd.Series(dtype=float, index=pd.MultiIndex.from_tuples([], names=["Mandate", "Company"])))):
            x = H.best_calls(d, c)
        self.assertEqual(list(x["BB"]), ["B IN"])
        self.assertEqual(list(x["backed"]), ["26 brokers"])
        self.assertEqual(H.few(c), {"A IN"})
        self.assertEqual(H.few(c.drop(columns="brokers")), set())                # your own ratings carry no count

    def test_one_manager_is_not_asked_for_it(self):
        ask, words = S.the_ask("Asha", "X", {"rating": "BUY", "brokers": 3, "upside": 155.0, "tp": 1473.0}, 0.0, 1.0, "the Nifty 500")
        self.assertEqual(ask, "HOLD")
        self.assertIn("Thin coverage, 3 brokers", words)
        self.assertEqual(S.the_ask("Asha", "X", {"rating": "BUY", "upside": 20.0, "tp": 12.0}, 0.0, 1.0, "it")[0], "BUY")


if __name__ == "__main__":
    unittest.main()
