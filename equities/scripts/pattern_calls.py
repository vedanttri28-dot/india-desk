"""Builds config/pattern_calls.json for dashboard/patterns.py: theme counts for every call on file, the test on later calls, and the lines quoted from calls read side by side.
Every quote is checked word for word against the transcript before it is written. Needs data/calls (early_calls.py) and data/calls/themes.json.
"""
import collections, glob, json, re, sqlite3, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "dashboard"), str(ROOT / "scripts")]
import call_themes as CT

START = "2022-06"
# (isin, call, words quoted, what it shows). Chosen after reading the calls of eight companies that rose four times or more and eight that rose by half or less.
NOTES = [
    ("INE284S01014", "2022-05", "we would like to grow in the top-line at a CAGR of about 25% organically while maintaining margins", "A target with a number and an end date, and a list of how it gets there."),
    ("INE953O01021", "2022-05", "almost 25% of our revenue has come from the new businesses", "New products were already a quarter of sales, so growth did not wait for the industry."),
    ("INE399G01023", "2022-06", "during the entire year we bagged new businesses were 984 Crores from 18 contracts", "Orders counted in rupees and in contracts."),
    ("INE726V01018", "2022-05", "Pricol would continue to better the industry because of the strong order books", "It expected its industry to be flat, and itself to grow."),
    ("INE842C01021", "2022-05", "Total life time order book in the year was INR 59300 million", "Orders won in one year worth about two years of sales, to be delivered over the life of the models."),
    ("INE00LO01017", "2022-05", "That is the only guidance which we had given earlier we could not meet that", "Management named its own miss before anybody asked."),
    ("INE494B01023", "2022-05", "I am pretty confident that in the next 24 months, you will see EV also becoming really profitable", "A date put on the new business."),
    ("INE524A01029", "2022-05", "for two-wheeler it is about 65%", "Plants a third empty. More sales could come without much new plant."),
    ("INE342J01019", "2021-05", "the current plant at Mahindra world city is more or less working to full capacity", "Full already. Growth had to wait for a new plant."),
    ("INE787D01026", "2021-08", "the capacity that we are currently operating it looks difficult to get numbers significantly higher than what we have right now", "Full already, at margins near their best."),
    ("INE399C01030", "2022-06", "there was a huge amount of uncertainty in the European region", "Half the story was Europe and the price of materials."),
    ("INE0FS801015", "2022-06", "we do not give guidance for the short term neither on the EBITDA margin", "No number to hold it to."),
    ("INE449A01011", "2022-05", "we are number one axle as an independent manufacturer and number two in brakes", "Already the leader in a market that rises and falls with trucks."),
    ("INE974X01010", "2022-02", "obviously bets that we are making is electric vehicles", "The growth was to come from a business it did not have yet."),
    ("INE885A01032", "2021-06", "we're targeting a growth of 15% to 17% over the next five years", "A clear target too. The share still went nowhere, so a target alone is not enough."),
]


def rank(v):
    return np.argsort(np.argsort(v)) / (len(v) - 1)


def main():
    import boat, everybody as E
    con = sqlite3.connect(f"file:{ROOT / 'data/research.db'}?mode=ro", uri=True); boat.load(con)
    F, px = boat.facts(con), E.prices(con)
    early, later = json.loads((ROOT / "data/calls/themes.json").read_text())
    log = json.loads((ROOT / "data/calls/log.json").read_text())
    notes = []
    for i, m, q, why in NOTES:
        if not q:
            continue
        pages = json.loads((ROOT / f"data/calls/text/{i}_{m}.json").read_text(encoding="utf8"))
        flat = lambda s: re.sub(r"[\s\ufffe\xad]+", " ", s)
        at = [n for n, p in enumerate(pages, 1) if q in flat(p)]
        assert at, (i, m, q)
        notes.append({"isin": i, "call": m, "page": at[0], "quote": q, "why": why, "url": log[f"{i}_{m}"][1]})
    K = list(CT.THEMES)
    row = lambda i, m, x: [i, m] + [round(x[k], 2) for k in K]
    # the test: does a theme that was there before the rise in cars also come before a rise elsewhere? Twelve months, against the middle share
    by = collections.defaultdict(list)
    for i, m, x in later:
        if x and i in px and m in px.index and F.get(i, {}).get("sector") not in (None, "Automobiles"):
            a = px.index.get_loc(m)
            if a + 12 < len(px) and px[i].iloc[a] == px[i].iloc[a] and px[i].iloc[a + 12] == px[i].iloc[a + 12]:
                by[i].append((x, px[i].iloc[a + 12] / px[i].iloc[a] / np.nanmedian(px.iloc[a + 12] / px.iloc[a])))
    test = {}
    for k in K:
        sec = collections.defaultdict(list)
        for i, v in by.items():
            sec[F[i]["sector"]].append((np.median([x[k] for x, y in v]), np.median([y for x, y in v])))
        a, b = [], []
        for v in sec.values():
            if len(v) >= 6:
                a += list(rank([z[0] for z in v])); b += list(rank([z[1] for z in v]))
        test[k] = [round(float(np.corrcoef(a, b)[0, 1]), 2), len(a)]
    out = {"themes": {k: v[0] for k, v in CT.THEMES.items()}, "start": START, "notes": notes, "test": test, "calls": sum(map(len, by.values())), "companies": len(by),
           "early": [row(i, m, x) for i, m, x in early if x and m <= START], "late": []}
    last = collections.defaultdict(list)
    for i, m, x in later + early:
        if x:
            last[i].append((m, x))
    for i, v in last.items():
        v = sorted(v, key=lambda z: z[0])[-4:]
        if v[-1][0] >= "2026-06":
            out["late"].append([i, v[-1][0]] + [round(float(np.median([x[k] for m, x in v])), 2) for k in K])
    p = ROOT / "config/pattern_calls.json"
    p.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf8", newline="\n")
    print(p.stat().st_size, len(notes), len(out["early"]), len(out["late"]), test)


if __name__ == "__main__":
    main()
