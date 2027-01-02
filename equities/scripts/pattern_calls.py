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
# (isin, call, words quoted, what it shows). Chosen after reading the calls. The first fifteen are automobiles, from eight companies that rose four times or more and eight that rose by half or less.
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
    # capital goods
    ("INE200A01026", "2022-05", "we continue to stay selective in order booking", "Rivals were taking orders at thin margins. It let those go."),
    ("INE372A01015", "2022-06", "we have over 70% market share of the cables that go inside the windmill in the domestic market", "A hold on one product at home, which it was taking abroad."),
    ("INE419M01035", "2022-05", "We have a current order book for FY23, more than what we executed in FY22", "The year ahead was already sold."),
    ("INE615H01020", "2022-06", "the company has bagged the highest ever wagon order placed in the history of Indian railways", "One order changed the size of the company. Its past accounts could not have shown that."),
    ("INE0IX101010", "2022-05", "we will scale 25%, 30% year on year in the next few years definitely", "A number, said without conditions."),
    ("INE152A01029", "2022-05", "There is an impact on our margins, which is being seen in Q3, Q4, and there will be some impact this year", "Orders were coming in, but older ones had been priced before steel rose."),
    ("INE325A01013", "2022-06", "our capacities are fully loaded in both our plants", "Full already, and careful about building more."),
    ("INE212H01026", "2022-05", "that duties stuff came up and we had to lose volumes", "Import duties in other countries decided its sales."),
    ("INE120A01034", "2022-05", "we expect that breakeven will be 2024", "It had just bought a business that first had to be repaired."),
    # healthcare
    ("INE794A01010", "2022-05", "one molecule has moved from development into commercialization stage", "It refused to give a sales target on this call. The sign was a product moving from trial to sale."),
    ("INE00FF01025", "2022-05", "We will continue to grow at historical rate of around 25% in the coming year", "A number, with its new product left out of it."),
    ("INE947Q01028", "2022-05", "we have to grow more than 50% to achieve our target of $1 billion and we are fairly confident on achieving that", "It missed. Sales grew 22% that year. The share multiplied later all the same."),
    ("INE068V01023", "2022-05", "US market continues to surprise us with high price pressure", "Its largest worry was a price it did not set."),
    ("INE03QK01018", "2022-06", "we do not have exact visibility", "It could not say when its customers would order."),
    ("INE987B01026", "2022-06", "it has not grown", "Said plainly of the business without its one large drug."),
    ("INE376G01013", "2022-05", "to acquire its biosimilars business portfolio for US$3.335 billion", "Growth by a very large purchase. Borrowings more than tripled within a year."),
    # financials
    ("INE118H01025", "2022-05", "In the equity derivative segment, the average daily turnover increased by 89%", "One line among many on the call. Sales have since grown about seven times."),
    ("INE463V01026", "2022-04", "The target for the next three years is to try and get to 50% of income from mutual funds", "It was after income that repeats each year."),
    ("INE745G01043", "2022-06", "we just got approval from SEBI regarding the options on one monthly options", "A new kind of contract had just been allowed."),
    ("INE562A01011", "2022-05", "we should grow 8 to 10% in the next financial year", "A modest number. The share stood at under five times its yearly profit."),
    ("INE216P01012", "2022-05", "we will continue to sustain our growth level which is 20-25% growth", "A better number than most winners gave. The share already stood at about 45 times profit."),
    ("INE545U01014", "2022-05", "NPA from 13.7% to 7.8% in the EEB vertical", "Bad loans were falling, from a very high level."),
    ("INE018E01016", "2022-05", "The market share in terms of cards in force stood at 18.9% in FY22", "Already large, and an analyst on the call asked about rivals gaining. The share stood at about 45 times profit."),
    # the other six, read side by side only: too few companies on each side to count words
    ("INE509F01029", "2022-06", "strong order book, which stands at Rs.209 crores as of April 2022", "Orders on hand counted in rupees, and customers coming back for more."),
    ("INE818H01020", "2022-06", "overall debt of the Company was down by INR 229 crore to INR 1,061 crore", "Sales grew 14% while borrowings fell."),
    ("INE944F01028", "2022-06", "We expect to maintain the volume expansion trajectory of 13% to 15% in FY23", "A number for volume, so a price rise alone could not meet it."),
    ("INE619A01035", "2022-05", "20% or 25% growth is not a question mark for Patanjali", "The boldest words in the sector. The share fell, so confidence alone is no sign."),
    ("INE102D01028", "2022-05", "the growth within the quarter was driven entirely by pricing", "Sales rose because prices did. It sold fewer goods."),
    ("INE016A01026", "2022-06", "we are expecting inflation not to abate", "Costs were the worry, and it was already raising prices."),
    ("INE303R01014", "2022-05", "For the current financial year in India we target to open 12 to 15 new showrooms", "A count of its own new shops, with partners' shops on top."),
    ("INE457L01029", "2022-05", "we are again budgeting 120% growth in FY23 for our products business", "It had just grown that business 146%, and was adding plant to do it again."),
    ("INE226A01021", "2022-05", "where we have lost some of the market share", "Already the leader, and losing ground to rivals."),
    ("INE217B01036", "2022-05", "because of the high cost of gas and the erratic supply of gas, we said we will defer the plant", "A cost it did not control stopped a new plant."),
    ("INE176A01028", "2022-05", "ASP gone up by almost about 16%", "The average pair sold for about a sixth more. Dearer shoes did part of the work."),
    ("INE758T01015", "2022-05", "some operating losses that we need to fund", "It was still losing money and said so. Past profit could not have picked this one."),
    ("INE797F01020", "2022-06", "We added 230 new stores and entered 48 new cities in FY22", "Many new shops too. The share still fell, so opening shops alone is no sign."),
    ("INE872J01023", "2022-05", "we will look at about 200 to 250 stores for the next few years", "A clear count of new shops, and the share still fell."),
    ("INE933S01016", "2022-05", "The coming year will be the year of investment for us", "Spending was to rise before sales did."),
    ("INE220G01021", "2022-05", "we are running almost at full capacity and most of the new capacities will be coming at the far end of this fiscal year", "Full, with new plant less than a year away."),
    ("INE024L01027", "2022-05", "approximately 25% growth in the volumes every year", "A number for volume, repeated from earlier calls."),
    ("INE139A01034", "2022-01", "we are determined to achieve more than our 21 lakh nameplate capacity", "Running its refinery beyond what it was built for, with a larger one on order."),
    ("INE686A01026", "2022-05", "we have an all-time high order backlog as of March 2022", "Orders at a record, though the margin had slipped to about 7%."),
    ("INE510A01028", "2022-02", "consultancy is a very good margin", "It was choosing the work that earns more."),
    ("INE389H01022", "2022-05", "we should at least do a 15% growth next year", "Orders and a number, like the winners. But it did not expect decent margins again until late in the next year."),
    ("INE603J01030", "2022-05", "we are confident of delivering 18% to 20% growth plus continued improvements in margins", "A clear number. The share still halved."),
    ("INE227W01023", "2022-06", "We doubled our anisole capacity and increased BHA capacity by 50%", "New plant arrived, and the share fell by more than half."),
    ("INE288B01029", "2022-05", "our capacity is going beyond 115%, 120%", "Full already, so there was little room to sell more."),
    ("INE092A01019", "2022-05", "our clarity is only for 18 months", "It would not look further ahead than that."),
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
    # the test: does a theme that was there before the rise in one sector also come before a rise in the others? Twelve months, against the middle share
    by = collections.defaultdict(list)
    for i, m, x in later:
        if x and i in px and m in px.index and F.get(i, {}).get("sector") is not None:
            a = px.index.get_loc(m)
            if a + 12 < len(px) and px[i].iloc[a] == px[i].iloc[a] and px[i].iloc[a + 12] == px[i].iloc[a + 12]:
                by[i].append((x, px[i].iloc[a + 12] / px[i].iloc[a] / np.nanmedian(px.iloc[a + 12] / px.iloc[a])))
    test = {}
    for out_ in sorted({F[i]["sector"] for i, *_ in early}):                     # each sector is tested on all the others, never on itself
        rest = {i: v for i, v in by.items() if F[i]["sector"] != out_}
        test[out_] = {"calls": sum(map(len, rest.values())), "companies": len(rest)}
        for k in K:
            sec = collections.defaultdict(list)
            for i, v in rest.items():
                sec[F[i]["sector"]].append((np.median([x[k] for x, y in v]), np.median([y for x, y in v])))
            a, b = [], []
            for v in sec.values():
                if len(v) >= 6:
                    a += list(rank([z[0] for z in v])); b += list(rank([z[1] for z in v]))
            test[out_][k] = round(float(np.corrcoef(a, b)[0, 1]), 2)
    out = {"themes": {k: v[0] for k, v in CT.THEMES.items()}, "start": START, "notes": notes, "test": test,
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
