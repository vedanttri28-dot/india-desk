"""Broker views: the page's sums, on calls made up here and on the file that came with the app."""
import unittest
from unittest import mock

import pandas as pd

import market as MK
import ratings as RT
import street as S


class Street(unittest.TestCase):
    def setUp(self):
        self.bb, self.i = next((b, i) for b, i in MK.codes().items() if b in set(RT.street()["ticker"]))
        rows = [[self.i, "Old House", "2026-12-20", "Sell", "Cut its rating", None, "h", "p", "u1"], [self.i, "Old House", "2026-11-01", "Buy", "Kept its view", 90.0, "h", "p", "u2"],
                [self.i, "New House", "2026-12-10", "Buy", None, 150.0, "h", "p", "u3"], [self.i, "Gone House", "2024-01-10", "Buy", None, 150.0, "h", "p", "u4"]]
        got = {**MK.read(), "told": rows, "close": {self.i: [50.0, "2026-12-24"]}, "cut": {self.i: .5}}              # the share was split in two, so the old price was 100
        p = mock.patch.object(MK, "read", lambda: got)
        p.start()
        self.addCleanup(p.stop)

    def test_the_newest_rating_and_the_newest_target_are_kept_and_a_year_old_call_is_not(self):
        g = S.last_word(S.told()).set_index("broker")
        self.assertEqual(set(g.index), {"Old House", "New House"})
        self.assertEqual((g.loc["Old House", "rating"], g.loc["Old House", "target"]), ("Sell", 90.0))

    def test_a_target_from_before_a_split_is_set_against_the_price_on_the_old_count(self):
        self.assertAlmostEqual(S.upside(self.i, 150.0), 50.0)

    def test_disagreement_needs_a_buy_and_something_else(self):
        x = S.split(S.last_word(S.told()))
        self.assertEqual((len(x), x.iloc[0]["buy"], x.iloc[0]["sell"]), (1, "New House", "Old House"))
        self.assertAlmostEqual(x.iloc[0]["gap"], (150 / 90 - 1) * 100)

    def test_a_headline_on_the_longer_name_is_not_a_call_on_the_shorter_one(self):
        longer = S.names_longer(["Vedanta", "Vedanta Aluminium Metal", "ITC"])
        self.assertTrue(S.other("Vedanta", "Vedanta Aluminium buyback: CLSA sets 525 target", longer))
        self.assertFalse(S.other("Vedanta", "Vedanta gets a Sell from Citi", longer))
        self.assertFalse(S.other("Vedanta Aluminium Metal", "Vedanta Aluminium buyback", longer))


class File(unittest.TestCase):
    def test_the_file_holds_dated_calls_and_a_score(self):
        m = MK.read()
        self.assertGreater(len(m["told"]), 500)
        for n, won, _ in (v for b in m["record"].values() for v in b.values()):
            self.assertLessEqual(won, n)
        self.assertFalse([x for x in m["told"] if "lilladher" in " ".join(map(str, x)).lower()])


if __name__ == "__main__":
    unittest.main()
