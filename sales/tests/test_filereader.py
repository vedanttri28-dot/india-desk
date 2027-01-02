"""Read a file: what goes in comes out, and what cannot be read is said. Run:  py -m unittest tests.test_filereader -v"""
import io
import os
import sys
import unittest

import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import filereader as F  # noqa: E402


def pdf(*pages):
    """A small PDF: each page is [(x, y, words)], in Helvetica 10."""
    objs, kids = ["<< /Type /Catalog /Pages 2 0 R >>", "", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"], []
    for p in pages:
        s = "BT /F1 10 Tf " + " ".join(f"1 0 0 1 {x} {y} Tm ({t}) Tj" for x, y, t in p) + " ET"
        objs += [f"<< /Length {len(s)} >>\nstream\n{s}\nendstream", f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents {len(objs) + 1} 0 R /Resources << /Font << /F1 3 0 R >> >> >>"]
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, at = "%PDF-1.4\n", []
    for i, o in enumerate(objs):
        at.append(len(out))
        out += f"{i + 1} 0 obj\n{o}\nendobj\n"
    x = len(out)
    return (out + f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{a:010d} 00000 n \n" for a in at) + f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF").encode()


RESULT = [(50, 800, "Statement of results"), (300, 780, "Sep 2026"), (400, 780, "Jun 2026"), (500, 780, "Sep 2025"),
          (50, 760, "Revenue from operations"), (306, 760, "1,204.50"), (406, 760, "1,150.00"), (512, 760, "990.10"),
          (50, 745, "Total expenses"), (306, 745, "1,000.25"), (412, 745, "980.00"), (512, 745, "860.00"),
          (50, 730, "Net profit"), (315, 730, "150.25"), (512, 730, "\\(30.10\\)"), (50, 715, "EPS"), (325, 715, "4.10"), (424, 715, "3.90"), (522, 715, "2.80")]


class Pdf(unittest.TestCase):
    def test_a_table_without_lines_keeps_every_figure_in_its_own_column(self):
        r = F.read("r.pdf", pdf(RESULT, []))
        t = r["tables"][0]
        d = F.figures(t["d"])
        self.assertEqual(list(d.columns[1:]), ["Sep 2026", "Jun 2026", "Sep 2025"])
        self.assertEqual(d.iloc[0].tolist(), ["Revenue from operations", 1204.5, 1150.0, 990.1])
        self.assertTrue(pd.isna(d.iloc[2, 2]))                                # an empty cell stays empty and nothing slides into it
        self.assertEqual(d.iloc[2, 3], -30.1)
        self.assertEqual((t["kind"], t["title"]), ("accounts", "Statement of results"))

    def test_sentences_with_figures_are_sorted_by_subject(self):
        r = dict(text=[("Page 1", "Good evening to all of you and welcome.\nWe expect revenue to grow by 15% next\nyear. The EBITDA margin was 21.4% in this quarter.")])
        self.assertEqual([(k, s[:9]) for _, k, s in F.said(r)], [("What they expect", "We expect"), ("Margin", "The EBITD")])

    def test_a_page_without_text_is_named(self):
        r = F.read("r.pdf", pdf(RESULT, []))
        self.assertEqual(len(r["left"]), 1)
        self.assertIn("Page 2", r["left"][0])

    def test_a_file_that_is_not_what_it_says(self):
        for n, b in (("a.pdf", b"%PDF-1.4 nothing"), ("a.xlsx", b"PK nothing"), ("a.xlsx", b"hello")):
            with self.assertRaises(F.Refused, msg=n):
                F.read(n, b)


class Excel(unittest.TestCase):
    def book(self, **sheets):
        b = io.BytesIO()
        with pd.ExcelWriter(b) as x:
            for n, rows in sheets.items():
                pd.DataFrame(rows).to_excel(x, sheet_name=n, index=False, header=False)
        return b.getvalue()

    def test_two_tables_on_a_sheet_and_the_companies_in_them(self):
        r = F.read("b.xlsx", self.book(Book=[["My portfolio", None, None], [None] * 3, ["Company", "Weight %", "Units"], ["HDFC Bank Ltd.", .085, 10], ["Infosys Ltd.", .052, 20], [None] * 3,
                                            ["Year", "Sales", "Profit"], ["2025", 100, 10], ["2026", 120, 15]], Empty=[]))
        a, b = r["tables"]
        self.assertEqual((a["kind"], a["title"], len(a["d"]), a["weight"]), ("companies", "My portfolio", 2, "Weight %"))
        self.assertEqual(sorted(a["isin"].values()), ["INE009A01021", "INE040A01034"])
        self.assertEqual((list(b["d"].columns), len(b["d"])), (["Year", "Sales", "Profit"], 2))
        self.assertTrue(any("Empty" in x for x in r["left"]))
        self.assertEqual(r["pages"][0][1], r["pages"][0][2])                     # every figure is in a table

    def test_csv_search_and_a_safe_copy(self):
        r = F.read("c.csv", "Name;Value\n=1+1;1,234\nOrder book;(55)\nCash;3\n".encode())
        self.assertEqual(F.figures(r["tables"][0]["d"])["Value"].tolist(), [1234.0, -55.0, 3.0])
        self.assertEqual(len(F.find(r, "order BOOK")), 1)
        self.assertEqual(len(F.find(r, "1234")), 1)
        import openpyxl
        w = openpyxl.load_workbook(io.BytesIO(F.workbook(r)))
        self.assertEqual(w["T1"]["A2"].value, "'=1+1")

    def test_figures(self):
        for s, n in (("₹1,234.5", 1234.5), ("(12)", -12), ("12%", 12), ("-3.2%", -3.2), ("Sep 2026", None), ("", None), (True, None), (7, 7), ("1-2", None), ("3.1x", 3.1)):
            self.assertEqual(F.number(s), n, s)


if __name__ == "__main__":
    unittest.main()
