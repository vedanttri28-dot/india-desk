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


if __name__ == "__main__":
    unittest.main()
