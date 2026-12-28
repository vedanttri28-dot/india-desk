"""Every house has one name, and every Indian institution in the saved deals is matched to its house. Run:
    py -m unittest tests.test_houses -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import deals  # noqa: E402
import houses  # noqa: E402
import provider_ctx as PC  # noqa: E402
from providers.amc_registry import AMCS  # noqa: E402

NO_FILE = {"TATA AIA LIFE INSURANCE COMPANY LIMITED"}                   # an insurer whose holdings we do not have


class Names(unittest.TestCase):
    def test_one_name_each_and_no_two_alike(self):
        n = [p["name"] for p in PC.PROVIDERS.values()]
        self.assertEqual(n, [p["short"] for p in PC.PROVIDERS.values()])
        self.assertEqual(len(n), len(set(n)))

    def test_every_spelling_leads_to_a_house_we_know(self):
        self.assertEqual({k for _, k in houses.BRANDS} - set(PC.PROVIDERS) - set(AMCS), set())

    def test_the_saved_deals(self):
        left = {r["client"] for r in deals.on_file() if houses.house_of(r["client"])[1] and not houses.house_of(r["client"])[0]}
        print("not matched to a house:", sorted(left) or "none")
        self.assertLessEqual(left, NO_FILE)

    def test_insurer_and_fund_house_of_one_group_stay_apart(self):
        self.assertEqual([houses.house_of(x)[0] for x in ("SBI LIFE INSURANCE COMPANY LIMITED", "SBI MUTUAL FUND", "MAX LIFE INSURANCE COMPANY LIMITED", "AXIS MUTUAL FUND")], ["sbi", "sbimf", "axismaxlife", "axis"])


if __name__ == "__main__":
    unittest.main()
