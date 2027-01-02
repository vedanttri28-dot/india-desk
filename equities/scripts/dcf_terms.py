"""The discount rate and long run growth a company prints in its own annual report, where it tests what its goodwill is worth.

  python scripts/dcf_terms.py [library.db]      writes config/dcf_company.json: for each share the sentence as printed, its page, and the figures read from it

A rate is kept as a number only when it is printed right after its name and is a sensible size. The sentence and the page link always go with it, so a reader can check.
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "config/dcf_company.json"
ASK = '"terminal growth" OR "terminal value growth" OR "perpetual growth" OR "long term growth rate" OR "weighted average cost of capital" OR wacc'
NUM = r"(\d{1,2}(?:\.\d+)?)\s*%(?:\s*(?:-|to|\u2013|and)\s*(\d{1,2}(?:\.\d+)?)\s*%)?"
GROW = re.compile(r"(?:terminal (?:value )?growth|perpetual growth|long[- ]term growth)(?: rates?)?[^%.;]{0,60}?" + NUM, re.I)
RATE = re.compile(r"(?:weighted average cost of capital|\bWACC\b|discount rates?)[^%;]{0,70}?" + NUM, re.I)


def span(m, lo, hi):
    """(low, high) of a printed rate, or None when it is not a sensible size."""
    if not m:
        return None
    v = sorted(float(x) for x in m.groups() if x)
    return [v[0], v[-1]] if lo <= v[0] and v[-1] <= hi else None


def read(t):
    """One page -> (words as printed, discount rate, growth after the last year, is the rate before tax)."""
    t = re.sub(r"\s+", " ", t)
    g, best = None, None
    for g in GROW.finditer(t):
        near = t[max(0, g.start() - 260):g.end() + 260]
        r = RATE.search(near)
        if span(g, .5, 7) and r and span(r, 7, 22):
            a = max(0, min(t.find(r.group(0)), g.start()) - 30)
            z = max(t.find(r.group(0)) + len(r.group(0)), g.end()) + 30
            if z - a < 560:
                best = (t[a:z].strip(), span(r, 7, 22), span(g, .5, 7), bool(re.search(r"pre[- ]?tax|before tax", near, re.I)))
                break
    return best


def build(db):
    o = sqlite3.connect(f"file:{Path(db).as_posix()}?mode=ro", uri=True)
    out = {}
    for s, i, y, n, u, t in o.execute("SELECT d.symbol, d.isin, d.period, page.page_no, d.url, page.text FROM page JOIN doc d ON d.doc_id = page.doc_id WHERE d.kind = 'annual_report' AND page MATCH ? ORDER BY d.symbol, page.page_no", (ASK,)):
        r = read(t)
        if r and i and i not in out:
            out[i] = {"symbol": s, "year": y, "page": n, "url": f"{u}#page={n}", "text": r[0], "rate": r[1], "grow": r[2], "pretax": r[3]}
    o.close()
    return out


def _selftest():
    r = read("Discount Rate 12.50% 12.00 % Long Term Growth Rate 5.00% 5.00% As at March 31, 2026")
    assert r and r[1] == [12.5, 12.5] and r[2] == [5, 5] and not r[3]
    assert read("terminal growth rate of 3% and WACC of 16%.")[1:3] == ([16, 16], [3, 3])
    assert read("Annual growth rate 42.7% a year") is None


if __name__ == "__main__":
    _selftest()
    d = build(sys.argv[1] if len(sys.argv) > 1 else ROOT / "data/library.db")
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(d), "companies")
