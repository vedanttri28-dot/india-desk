"""Indian commas in sentences and tables."""
import os
import re
import sys
import unittest
from unittest import mock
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
        """Python text only: %{y:,.0f} is Plotly's own, for tooltips in basis points and share prices."""
        left = []
        for f in os.listdir(HERE):
            if f.endswith(".py") and f not in ("app_legacy.py", "github_store.py", "pipeline.py", "rupee.py", "vault.py", "build_universe.py"):
                for n, line in enumerate(Path(HERE, f).read_text(encoding="utf-8").splitlines(), 1):
                    left += [f"{f}:{n}" for m in re.finditer(r"(?<![{$%])\{(?!IN\()[^{}]+?:[+]?,(?:\.\d)?f\}", line)]
        self.assertEqual(left, [])


class Tooltips(unittest.TestCase):
    def test_no_python_inside_a_chart_template(self):
        """Plotly reads %{y:,.0f} itself: an IN( ) in there shows the raw text to the reader."""
        for p in [*Path(HERE).glob("*.py"), *Path(HERE, "ui").glob("*.py")]:
            self.assertNotIn("%{" + "IN(", p.read_text(encoding="utf-8"), p.name)


class Headings(unittest.TestCase):
    def test_a_long_note_keeps_every_part(self):
        from ui import components as C
        line, how = C.caption("their ten biggest positions · weight, number of shares and gap to the index · click to open")
        self.assertEqual(line, "their ten biggest positions · click to open")
        self.assertIn("<p>Weight, number of shares and gap to the index.</p>", how)
        self.assertEqual(C.caption("short · and clear"), ("short · and clear", ""))


class Teams(unittest.TestCase):
    def test_a_long_list_of_managers_is_counted(self):
        from rupee import team
        self.assertEqual(team("Ankit Pande & Sanjeev Sharma & Lokesh Garg"), "Ankit Pande +2")
        self.assertEqual(team("R Jain & S Shah"), "R Jain & S Shah")
        self.assertEqual(team("A Very Long Name Of One Single Manager"), "A Very Long Name Of One Single Manager")
        self.assertEqual([team(None), team(float("nan"))], ["", ""])


class WideTables(unittest.TestCase):
    def test_first_column_is_pinned_and_the_rest_is_one_press_away(self):
        import pandas as pd
        import streamlit as st
        import rupee
        d, k = pd.DataFrame([range(12)], columns=[f"c{i}" for i in range(12)]), {"hide_index": True, "key": "wide_t"}
        sw = rupee._lay(d, k)
        self.assertEqual(k["column_order"], [f"c{i}" for i in range(8)])
        self.assertNotIn("column_config", k)                                 # Streamlit greys a pinned column: only when the table slides sideways
        with mock.patch.object(rupee, "phone", return_value=True):
            k = {"hide_index": True, "key": "wide_t"}
            sw = rupee._lay(d, k)
            self.assertTrue(k["column_config"]["c0"]["pinned"])
        self.assertEqual(sw[2], "Also: c8, c9, c10, c11")                     # every hidden column is named on the switch
        for k in ({"hide_index": True}, {"hide_index": True, "key": "x", "column_order": ["c1"]}):    # no key, no switch: then nothing may be hidden
            self.assertIsNone(rupee._lay(d, k))
            self.assertNotEqual(k.get("column_order"), [f"c{i}" for i in range(8)])
        k = {"hide_index": True, "key": "own_t"}                              # a table may say which columns matter
        self.assertEqual(rupee._lay(d, k, ["c0", "c11"])[2], "Also: " + ", ".join(f"c{i}" for i in range(1, 11)))
        self.assertEqual(k["column_order"], ["c0", "c11"])
        self.assertIsNone(rupee._lay(d, {"hide_index": True, "key": "all_t"}, ()))
        self.assertIsNone(rupee._lay(d.iloc[:, :9], {"hide_index": True, "key": "nine"}))


if __name__ == "__main__":
    unittest.main()
