"""The Untested label and how far back the closes are asked for."""
import sys
import unittest
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "sales"), str(ROOT / "equities")]
import closes  # noqa: E402
import untested  # noqa: E402


class T(unittest.TestCase):
    def test_label_stays_until_three_months_of_results(self):
        self.assertEqual(untested.label(date(2027, 1, 2)), "Untested: track record starts 24 Dec 2026")
        self.assertTrue(untested.label(date(2027, 4, 24)))
        self.assertEqual(untested.label(date(2027, 4, 25)), "")

    def test_pages_of_equities_carry_these_very_words(self):
        for f in ("equities/web/index.html", "equities/web/assets/insight.js"):
            self.assertIn(untested.LABEL, (ROOT / f).read_text(encoding="utf-8"))

    def test_no_session_is_missed_however_old_the_saved_closes_are(self):
        d = datetime.fromisoformat(closes.saved()["day"])
        days = {"1mo": 28, "3mo": 89, "6mo": 180, "1y": 365, "2y": 730}
        for n in (0, 9, 25, 26, 80, 81, 170, 171, 350, 351, 700):
            self.assertGreaterEqual(days[closes.span(datetime.fromordinal(d.toordinal() + n))], n)


if __name__ == "__main__":
    unittest.main()
