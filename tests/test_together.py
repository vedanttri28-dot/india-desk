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
    def test_the_refresh_job_leaves_the_removed_files_out(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(list((root / "sales/assets").glob("pl_*")), [])
        line = next(x for x in (root / ".github/workflows/refresh.yml").read_text(encoding="utf-8").splitlines() if "/tmp/sales/assets" in x)
        self.assertLess(line.index("--exclude 'pl_*'"), line.index("--include"))          # rsync takes the first rule that fits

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
        self.assertEqual((set(d), {len(t) for t in d["trades"]}), ({"month", "houses", "stocks", "trades", "sums", "moved", "outside"}, {3}))          # and no rating
        self.assertIsNone(doors.company("INE000000000"))

    def test_front_page_totals_are_those_of_what_changed(self):
        import doors
        import who as W
        was = os.getcwd()
        os.chdir(together.SALES)
        try:
            b = W.books().dropna(subset=["trade_cr"])
        finally:
            os.chdir(was)
        d = doors.data()
        for k, side, at in (("house", 0, 0), ("Company", 1, 2)):
            full = b.groupby(k)["trade_cr"].sum()
            top = sorted(range(len(d["sums"][side])), key=lambda i: -d["sums"][side][i][0] - d["sums"][side][i][1])[:14]
            names = [d[("houses", "stocks")[side]][i][at] for i in top]
            self.assertEqual([d["sums"][side][i][4] for i in top], [round(full[n]) for n in names])

    def test_nothing_covers_the_top_bar(self):
        """The results pop up once opened by itself over the page, and the fund strip lay over the settings menu: both took the clicks meant for the buttons."""
        import re
        from pathlib import Path
        at = Path(__file__).resolve().parents[1] / "equities/web/assets"
        js = (at / "results.js").read_text(encoding="utf-8")
        auto = js[js.index("window.resPop"):js.index("/* ---------- the page")]
        self.assertIn("peek(D, f)", auto)
        self.assertNotRegex(auto, r"(?<!\[)\bopen\(|showModal")
        layer = lambda f, name: int(re.search(re.escape(name) + r"\{[^}]*z-index:(\d+)", (at / f).read_text(encoding="utf-8"))[1])
        top = layer("one.css", ":root .top")
        self.assertGreater(top, layer("pm.css", ".dkb"))
        self.assertGreater(top, layer("results.css", "#respeek"))

    def test_page_styles_do_not_share_a_name(self):
        """Every stylesheet of Equities is loaded on every page: a name laid out in two of them breaks one of the two pages."""
        import re
        from pathlib import Path
        seen = {}
        for f in ("assume", "breakouts", "buyers", "chain", "dcf", "deeds", "forward", "habits", "marks", "quant", "ranks", "results", "sides", "trades", "winners"):
            p = Path(__file__).resolve().parents[1] / f"equities/web/assets/{f}.css"
            css = re.sub(r"/\*.*?\*/", "", p.read_text(encoding="utf-8"), flags=re.S) if p.exists() else ""
            for names, rules in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
                if re.search(r"display:\s*(grid|flex)|grid-template|list-style", rules):
                    for n in names.split(","):
                        if re.fullmatch(r"\.[a-z][\w-]*", n.strip()):
                            seen.setdefault(n.strip(), set()).add(f)
        self.assertGreater(len(seen), 20)
        self.assertEqual({n: sorted(w) for n, w in seen.items() if len(w) > 1}, {})

    def test_every_house_and_stock_is_listed_under_the_picture(self):
        import doors
        d = doors.data()
        self.assertEqual([len(x) for x in d["sums"]], [len(d["houses"]), len(d["stocks"])])             # a name without its sums would stop the list
        self.assertIn('class="book"', doors.HTML)
        self.assertNotIn('class="book"', doors.INSIDE)                                                 # within Sales the picture stands alone

    def test_the_sales_card_opens_fund_houses(self):
        import doors
        home = {"provider": "home", "view": "houses"}
        self.assertEqual(doors.where({"to": "sales"}), ("sales", home))
        self.assertEqual(doors.where({"to": "sales", "house": "not a house"}), ("sales", home))
        self.assertEqual(doors.where({"to": "equities"}), ("equities", {}))
        d = doors.data()
        self.assertEqual(doors.where({"to": "sales", "house": d["houses"][0][0]}), ("sales", {"provider": d["houses"][0][0]}))
        self.assertEqual(doors.where({"to": "sales", "stock": d["stocks"][0][0]}), ("sales", {"stock": d["stocks"][0][0]}))

    def test_each_username_opens_its_own_section(self):
        import signin as S
        for said in ("Equities", "EQUITIES", " equities "):
            self.assertEqual((S.opens(said, "equities"), S.opens(said, "sales")), ("equities", None))
        self.assertEqual((S.opens(" sales ", "sales"), S.opens("SALES", "equities"), S.opens("", "sales"), S.opens(None, "sales"), S.opens("nobody", "sales")), ("sales", None, None, None, None))

    def test_admin_opens_both_and_alone_sees_the_month_buttons(self):
        import signin as S
        self.assertEqual((S.opens("Admin", "sales"), S.opens(" ADMIN ", "equities")), ("admin", "admin"))
        from streamlit.testing.v1 import AppTest
        seen = {}
        for who in ("sales", "admin"):
            t = AppTest.from_string(f"import sys\nsys.path[:0] = [r'{HERE}', r'{HERE}/sales']\nimport signin, landing\nlanding.month_buttons('hdfc')")
            t.session_state[S.KEY] = {"sales": who}
            t.run(timeout=60)
            self.assertEqual(len(t.exception), 0)
            seen[who] = [b.label for b in t.button]
        self.assertEqual(seen, {"sales": ["Log"], "admin": ["Fetch months", "Upload files", "Export Excel", "Log"]})

    def test_one_flow_for_a_stock_on_both_pages(self):
        import json
        sys.path[:0] = [os.path.join(HERE, "equities/dashboard")]
        try:
            import trades
        except ImportError:                                                    # the research side's code needs its figures
            self.skipTest("no figures here")
        d = json.load(open(os.path.join(HERE, "flows.json"), encoding="utf-8"))
        for i in ("INE513A01022", "INE040A01034", "INE205A01025", "INE009A01021", "INE585B01010"):
            k = [s[0] for s in d["stocks"]].index(i)
            self.assertEqual(trades.everyone()["rows"][i], [d["sums"][1][k][n] for n in (4, 2, 3)])
        self.assertEqual(trades.everyone()["houses"], len(d["houses"]))

    def test_one_fund_has_one_move(self):
        sys.path[:0] = [os.path.join(HERE, "equities/dashboard")]
        try:
            import markets
        except ImportError:
            self.skipTest("no figures here")
        rows = {"A": [1, 2.0], "B": [1, -1.0]}
        self.assertEqual(markets.one_day({"A": 50.0, "B": 40.0}, rows), [.6, 100.0])      # ten in cash did not move
        self.assertEqual(markets.one_day({"A": 50.0, "C": 50.0}, rows), [2.0, 50.0])      # a share without a price is taken to have done what the others did
        self.assertIsNone(markets.one_day({"C": 1.0}, rows))

    def test_packed_portfolios_give_back_the_same_rows(self):
        import pickle
        sys.path[:0] = [os.path.join(HERE, "equities/dashboard")]
        try:
            import boat
        except ImportError:
            self.skipTest("no figures here")
        d = {"2026-11": {"B": (1.25, 300.5, 7.0), "A": (0, 0, 0)}, "2026-10": {}}
        t = boat.Packed(d)
        self.assertEqual({k: dict(v) for k, v in t.items()}, d)
        self.assertEqual((list(t["2026-11"]), t.get("2026-09", {}), "2026-10" in t, len(t)), (["B", "A"], {}, True, 2))
        self.assertEqual(pickle.loads(pickle.dumps(t)), d)                        # on disk it stays a plain table

    def test_username_screen(self):
        from streamlit.testing.v1 import AppTest
        t = AppTest.from_string(f"import sys\nsys.path.insert(0, r'{HERE}')\nimport streamlit as st, signin as S\n(st.write if S.who('sales') else lambda _: S.ask('sales', None))('in as ' + str(S.who('sales')))").run()
        self.assertEqual([x.label for x in t.text_input], ["Username"])
        say = lambda name: (t.text_input[0].set_value(name), t.button[0].click().run())
        say("equities")
        self.assertIn(__import__("signin").NO, " ".join(str(x.proto.body) for x in t.get("html")))
        say(" SALES ")
        self.assertEqual(([x.value for x in t.markdown], len(t.text_input), len(t.exception)), (["in as sales"], 0, 0))

    def test_the_free_panel_gives_one_finding_and_names_the_rest(self):
        import json
        import signin as S
        d = json.load(open(os.path.join(HERE, "flows.json"), encoding="utf-8"))
        o = d["outside"]
        self.assertTrue(o["funds"] > 300 and 0 < o["out"] < o["cr"] * .2 and len(o["top"]) == 5 and sum(t[1] for t in o["top"]) < o["out"])
        self.assertEqual([S.rupees(n) for n in (5, 1234, 123456, 12345678)], ["5", "1,234", "1,23,456", "1,23,45,678"])
        for half in S.LOOK:
            page = S.free(half)
            self.assertIn("Log in to see the rest", page)
            self.assertEqual(page.count("<li"), len(S.finding(half)[2]))
            self.assertTrue(all(x in page for x in S.REST[half]))
        eq = S.free("equities")                                          # a first visitor must read what was tested, and that it was a backtest
        self.assertIn("This was backtested", eq)
        self.assertTrue(len(S.CHECKS) == 4 and all(x in eq for c in S.CHECKS for x in c))
        self.assertFalse([h[1] for h in d["houses"] if h[1] in S.free("sales") and h[1] not in {t[0] for t in o["top"]}])      # no other house is named for free
        self.assertFalse([s[1] for s in d["stocks"] if len(s[1]) > 5 and s[1] in S.free("equities")])


if __name__ == "__main__":
    unittest.main()
