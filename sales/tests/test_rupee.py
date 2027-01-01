"""Indian commas in sentences and tables."""
import os
import re
import sys
import unittest
from pathlib import Path

import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import rupee as R


class Rupee(unittest.TestCase):
    def test_groups(self):
        for v, spec, want in ((139482.4, ",.0f", "1,39,482"), (-12345678, "+,.0f", "-1,23,45,678"), (999, ",.0f", "999"), (1234.56, ",.1f", "1,234.6"), (100000, ",", "1,00,000"), (2.5, ".1f", "2.5"), (float("nan"), ",.0f", "nan")):
            self.assertEqual(format(R.IN(v), spec), want)

    def test_table_cells(self):
        self.assertEqual([R._cell("₹%,.0f cr")(v) for v in (139482, -139482, None)], ["₹1,39,482 cr", "−₹1,39,482 cr", ""])

    def test_no_page_goes_back_to_western_commas(self):
        left = []
        for f in os.listdir(HERE):
            if f.endswith(".py") and f not in ("app_legacy.py", "github_store.py", "pipeline.py", "rupee.py", "vault.py", "build_universe.py"):
                for n, line in enumerate(Path(HERE, f).read_text(encoding="utf-8").splitlines(), 1):
                    left += [f"{f}:{n}" for m in re.finditer(r"(?<![{$])\{(?!IN\()[^{}]+?:[+]?,(?:\.\d)?f\}", line)]
        self.assertEqual(left, [])


if __name__ == "__main__":
    unittest.main()
