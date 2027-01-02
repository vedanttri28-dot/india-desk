"""The daily reading of broker views. Made-up shares, no network. Run: python -m unittest tests.test_brokerday"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import brokerday as B  # noqa: E402

ROW = lambda s, mean: {"symbol": s, "analyst_price_targets": {"mean": mean}, "recommendations_summary": {"0": {"period": "0m", "strongBuy": 1, "buy": 2, "hold": 3, "sell": 0, "strongSell": 1}}, "earnings_estimate": {}}


class Day(unittest.TestCase):
    def test_a_share_without_a_new_answer_keeps_its_older_reading_with_its_day(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(B, "BOX", Path(t)):
            self.assertTrue(B.keep({"on": "2026-12-27", "rows": {"TITAN": ROW("TITAN", 5000.0), "TCS": ROW("TCS", 2400.0)}}))
            self.assertTrue(B.keep({"on": "2027-01-02", "rows": {"TITAN": ROW("TITAN", 5523.0)}}))
            self.assertFalse(B.keep({"on": "2027-01-02", "rows": {"TITAN": ROW("TITAN", 1.0)}}))      # a day's reading is never written over
            self.assertEqual(json.loads((Path(t) / "2026-12-27/TITAN.json").read_text())["analyst_price_targets"]["mean"], 5000.0)
            c = B.consensus()
            self.assertEqual({(x["mean"], x["on"], x["n"], x["buy"]) for x in c.values()}, {(5523.0, "2027-01-02", 7, 3), (2400.0, "2026-12-27", 7, 3)})
            self.assertEqual(B.stamp(), "2027-01-02")

    def test_a_refusal_is_not_taken_for_a_reading(self):
        self.assertFalse(B.whole({"asked": 500, "rows": dict.fromkeys(range(200))}))
        self.assertTrue(B.whole({"asked": 500, "rows": dict.fromkeys(range(463))}))


if __name__ == "__main__":
    unittest.main()
