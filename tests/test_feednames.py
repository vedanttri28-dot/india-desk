"""News read live leaves out the one house this site never shows, by title, link, source or description."""
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "equities/dashboard"), str(ROOT / "equities/scripts")]
import markets as M

A, B = "P" + "L Capital", "Prab" + "hudas Lil" + "ladher"


class Names(unittest.TestCase):
    def test_what_is_left_out(self):
        for t in (f"2027 Stock Picks: {A} recommends six names", A[:6] + ": buy X", B, B.lower().replace(" ", "-") + " sees upside", "https://x.in/" + B.lower().replace(" ", "")):
            self.assertTrue(M.named(t), t)
        for t in ("Axis Capital likes banks", "Capital goods orders rise", "Supply capped as PLI starts", "Plan capital spending", "UPL shares rise", ""):
            self.assertFalse(M.named(t), t)

    def test_a_feed(self):
        item = lambda t, d="": f"<item><title>{t}</title><link>https://x.in/a</link><description>{d}</description><pubDate>Sat, 02 Jan 2027 10:00:00 +0530</pubDate></item>"
        x = f"<rss><channel>{item('Oil falls 3%')}{item(A + ' sees oil lower')}{item('Top picks', 'by ' + B)}</channel></rss>".encode()
        with mock.patch.object(M.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(x)):
            self.assertEqual([r["headline"] for r in M.feed("https://x.in/rss-test")], ["Oil falls 3%"])


if __name__ == "__main__":
    unittest.main()
