"""The model page: see model.test.js. Skipped where node or the accounts are not installed."""
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
EQ = HERE / "equities"
SOME = {"INE585B01010": "maker", "INE205A01025": "miner", "INE040A01034": "bank", "INE646L01027": "airline", "INE467B01029": "software", "INE296A01032": "finance", "INE021A01026": "paints"}


@unittest.skipUnless(shutil.which("node") and (EQ / "data/research.db").exists() and (EQ / "data/screener.db").exists(), "needs node and the accounts")
class Model(unittest.TestCase):
    def test_sums_sheets_and_formulas_agree(self):
        sys.path[:0] = [str(EQ / "dashboard"), str(EQ / "scripts"), str(EQ)]
        import workbook
        con = sqlite3.connect(f"file:{(EQ / 'data/research.db').as_posix()}?mode=ro", uri=True)
        L = [d for d in (workbook.one(con, i) for i in SOME) if not d.get("miss")]
        con.close()
        self.assertGreaterEqual(len(L), 5)
        self.assertEqual({d["kind"] for d in L}, {"goods", "lender"})
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "c.json"
            f.write_text(json.dumps(L), encoding="utf-8")
            r = subprocess.run(["node", str(HERE / "tests/model.test.js"), str(f)], capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        print(r.stdout.strip())


if __name__ == "__main__":
    unittest.main()
