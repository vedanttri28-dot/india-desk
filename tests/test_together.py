"""The two dashboards side by side: each gets its own desk, and the sales side writes nothing until it is told to."""
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import together

together.join()


def asks(path):
    m = types.ModuleType("someone")
    m.__file__ = os.path.join(HERE, path)
    exec("import desk", m.__dict__)
    return os.path.relpath(m.desk.__file__, HERE).replace(os.sep, "/")


class Together(unittest.TestCase):
    def test_each_side_gets_its_own_desk(self):
        sys.path.insert(0, os.path.join(HERE, "equities", "dashboard"))        # as the equity site does once it is open
        self.assertEqual(asks("sales/landing.py"), "sales/desk.py")
        self.assertEqual(asks("equities/dashboard/boat.py"), "equities/dashboard/desk.py")

    def test_no_other_file_name_is_shared(self):
        names = lambda *d: {f for x in d for f in os.listdir(os.path.join(HERE, x)) if f.endswith(".py") and f != "__init__.py"}
        ours = {f for f in os.listdir(HERE) if f.endswith(".py")} - {"streamlit_app.py"}
        a, b = names("sales", "sales/scripts"), names("equities/dashboard", "equities/scripts")
        self.assertEqual((a & b, ours & (a | b)), ({"desk.py"}, set()))

    def test_sales_only_reads_until_switched_on(self):
        import datastore as DS
        import vault as V
        was = V._put, V.start, DS.github_config, V.banner
        together.saves(False)
        together.saves(False)
        self.assertIsNone(DS.github_config())
        self.assertRaises(V.NotKept, V._put, {"state/x": b"1"}, "x")
        together.saves(True)
        self.assertEqual((V._put, V.start, DS.github_config, V.banner), was)

    def test_front_page_picture(self):
        import doors
        d = doors.data()
        self.assertTrue(all(0 <= h < len(d["houses"]) and 0 <= s < len(d["stocks"]) for h, s, _ in d["trades"]))
        self.assertEqual(len({s[0] for s in d["stocks"]}), len(d["stocks"]))
        import provider_ctx as PC
        self.assertFalse({PC.PROVIDERS[h[0]].get("kind") for h in d["houses"]} & {"PMS", "AIF"})        # private holdings stay out of a public file
        self.assertEqual((set(d), {len(t) for t in d["trades"]}), ({"month", "houses", "stocks", "trades"}, {3}))          # and no rating
        self.assertIsNone(doors.company("INE000000000"))


if __name__ == "__main__":
    unittest.main()
