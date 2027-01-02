"""The insurers' old factsheets: what is on file is whole, and the History tab treats a list of the largest shares as just that."""
import os
import sys
import unittest

import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import past  # noqa: E402
from providers.amc_registry import AMCS  # noqa: E402

LEAST = {"axismaxlife": 35, "canarahsbc": 8, "generali": 9, "pnbmetlife": 153, "bhartiaxa": 180, "ageaslife": 50}


class OnFile(unittest.TestCase):
    def test_every_month_read_is_kept_and_adds_up(self):
        for h, n in LEAST.items():
            d = pd.read_parquet(past.path(h))
            self.assertGreaterEqual(d["Month"].nunique(), n, h)
            self.assertLessEqual(d.groupby(["Month", "Fund"])["Weight"].sum().max(), 100.5, h)
            self.assertFalse(d.duplicated(["Month", "Fund", "Company"]).any(), h)
            f = pd.Series(d["Fund"].unique()).str.lower()
            self.assertFalse(f.duplicated().any(), h)
            self.assertTrue(AMCS[h]["partial"], h)                 # largest shares only, so the pages must say so


if __name__ == "__main__":
    unittest.main()
