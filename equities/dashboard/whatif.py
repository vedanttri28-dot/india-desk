"""What next: where official forecasters see each force, how far it usually travels in three months, and what that would do to the fund, its benchmark and its rivals.

  page(con, key)    forces, their forecasts and past ranges, the fund's own sensitivity to each, the demand gauges and the supply chain of the sector
The page multiplies: (what the shares did in the past when a force moved) x (the move the reader picks). It never says which move will come.
Sensitivities are weekly, three years, all forces and the market together, on today's holdings. Descriptive; no test, no odds.
"""
import json
import math
import sqlite3
from pathlib import Path

import numpy as np

import boat as B
import drivers as D
import notes as N
import proof as X
import rivals as R
import supply
import today as T

ROOT = Path(__file__).resolve().parents[1]
OWN = N.mark(Path(__file__))
RBI = {"url": "https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=64116", "on": "4 Dec 2026", "repo": 6.0,       # read from the resolution itself (data/raw/rbi_mpc/resolution_2026-12-04.html), paragraphs 5 and 7
       "x": ["Oct to Dec 2026", "Jan to Mar 2027", "Apr to Jun 2027", "Jul to Sep 2027"], "cpi": [6.3, 6.1, 5.8, 5.3], "gdp": [7.5, 7.1, 7.2, 7.3]}
FORCES = [("nifty500", "Indian shares (Nifty 500)", None), ("brent", "Crude oil", "brent"), ("usdinr", "Dollar against the rupee", None), ("aluminium", "Aluminium", "aluminium"), ("copper", "Copper", "copper"), ("in10y", "India's 10-year bond yield", None)]
PTS = {"in10y"}                                                                 # a yield moves in points, not in per cent
WORD = {"in10y": ("a higher yield", "a lower yield"), "brent": ("dearer oil", "cheaper oil"), "usdinr": ("a weaker rupee", "a stronger rupee"), "aluminium": ("dearer aluminium", "cheaper aluminium"), "copper": ("dearer copper", "cheaper copper"), "nifty500": ("a rising market", "a falling market")}
# official figures of demand, by what they say. IIP: output against a year before. CREDIT: bank loans outstanding, the change over a year is ours
SERIES = {"vehicles": ("Vehicles made", "IIP22.MANUFACTURING_MANUFACTURE_OF_MOTOR_VEHIC_YOY"), "vloans": ("Vehicle loans", "CREDIT.4_7_VEHICLE_LOANS"), "transport": ("Bank loans to transport operators", "CREDIT.3_1_TRANSPORT_OPERATORS"), "rubber": ("Tyres and plastics made", "IIP22.MANUFACTURING_MANUFACTURE_OF_RUBBER_AND__YOY"),
          "credit": ("All bank loans", "CREDIT.I_GROSS_BANK_CREDIT_II_III"), "personal": ("Personal loans", "CREDIT.4_PERSONAL_LOANS"), "homes": ("Home loans", "CREDIT.4_2_HOUSING"), "cards": ("Credit card loans", "CREDIT.4_5_CREDIT_CARD_OUTSTANDING"), "industry": ("Bank loans to industry", "CREDIT.2_INDUSTRY_MICRO_AND_SMALL_MEDIUM_AND_LA"), "nbfc": ("Bank loans to other lenders", "CREDIT.3_9_NON_BANKING_FINANCIAL_COMPANIES_NBFC"),
          "margin": ("Loans to individuals against shares", "CREDIT.4_4_ADVANCES_TO_INDIVIDUALS_AGAINST_SHAR"), "software": ("Bank loans to software companies", "CREDIT.3_2_COMPUTER_SOFTWARE"), "realty": ("Bank loans to commercial property", "CREDIT.3_8_COMMERCIAL_REAL_ESTATE"), "trade": ("Bank loans to shops and wholesalers", "CREDIT.3_7_TRADE"), "retail": ("Bank loans to shops", "CREDIT.3_7_2_RETAIL_TRADE"),
          "hotels": ("Bank loans to hotels and restaurants", "CREDIT.3_3_TOURISM_HOTELS_RESTAURANTS"), "ships": ("Bank loans to shipping", "CREDIT.3_4_SHIPPING"), "air": ("Bank loans to airlines", "CREDIT.3_5_AVIATION"), "durloans": ("Loans for household goods", "CREDIT.4_1_CONSUMER_DURABLES"), "farm": ("Farm loans", "CREDIT.1_AGRICULTURE_ALLIED_ACTIVITIES"),
          "medicines": ("Medicines made", "IIP22.MANUFACTURING_MANUFACTURE_OF_BASIC_PHARM_YOY"), "chemicals": ("Chemicals made", "IIP22.MANUFACTURING_MANUFACTURE_OF_CHEMICALS_A_YOY"), "metals": ("Basic metals made", "IIP22.MANUFACTURING_MANUFACTURE_OF_BASIC_METAL_YOY"), "metalgoods": ("Metal goods made", "IIP22.MANUFACTURING_MANUFACTURE_OF_FABRICATED__YOY"), "machines": ("Machinery made", "IIP22.MANUFACTURING_MANUFACTURE_OF_MACHINERY_A_YOY"),
          "electrical": ("Electrical equipment made", "IIP22.MANUFACTURING_MANUFACTURE_OF_ELECTRICAL__YOY"), "electronics": ("Electronics made", "IIP22.MANUFACTURING_MANUFACTURE_OF_COMPUTER_EL_YOY"), "food": ("Food made", "IIP22.MANUFACTURING_MANUFACTURE_OF_FOOD_PRODUC_YOY"), "drinks": ("Drinks made", "IIP22.MANUFACTURING_MANUFACTURE_OF_BEVERAGES_YOY"), "tobacco": ("Tobacco goods made", "IIP22.MANUFACTURING_MANUFACTURE_OF_TOBACCO_PRO_YOY"),
          "textiles": ("Textiles made", "IIP22.MANUFACTURING_MANUFACTURE_OF_TEXTILES_YOY"), "clothes": ("Clothes made", "IIP22.MANUFACTURING_MANUFACTURE_OF_WEARING_APP_YOY"), "fuels": ("Fuels refined", "IIP22.MANUFACTURING_MANUFACTURE_OF_COKE_AND_RE_YOY"), "cement": ("Cement, glass and the like made", "IIP22.MANUFACTURING_MANUFACTURE_OF_OTHER_NON_M_YOY"), "othertransport": ("Ships, aircraft, railway stock and two-wheelers made", "IIP22.MANUFACTURING_MANUFACTURE_OF_OTHER_TRANS_YOY"),
          "building": ("Building goods made", "IIP22.INFRASTRUCTURE_CONSTRUCTION_GOODS_YOY"), "capital": ("Capital goods made", "IIP22.CAPITAL_GOODS_YOY"), "durables": ("Household goods that last, made", "IIP22.CONSUMER_DURABLES_YOY"), "daily": ("Daily use goods made", "IIP22.CONSUMER_NON_DURABLES_YOY"), "power": ("Electricity supplied", "IIP22.ELECTRICITY_GAS_SUPPLY_ELECTRICITY_YOY"), "renew": ("Renewable electricity", "IIP22.ELECTRICITY_GAS_SUPPLY_RENEWABLE_ELECTRI_YOY"),
          "gas": ("Gas supplied", "IIP22.ELECTRICITY_GAS_SUPPLY_GAS_SUPPLY_YOY"), "coal": ("Coal, oil and gas mined", "IIP22.MINING_QUARRYING_FUEL_MINERALS_YOY"), "ores": ("Metal ores mined", "IIP22.MINING_QUARRYING_METALLIC_MINERALS_INCL__YOY"), "factory": ("All factory output", "IIP22.GENERAL_YOY")}
# NSE's wider industry of a company -> its place in the official supply table, and the figures of demand that speak of it
ABOUT = {"Automobiles": ("vehicles", "vehicles vloans othertransport"), "Auto Components": ("vehicles", "vehicles vloans rubber"), "Agricultural, Commercial & Construction Vehicles": ("vehicles", "vehicles transport farm machines"), "Transport Services": ("transport", "transport factory ships air"), "Transport Infrastructure": ("transport", "transport factory ships"),
         "Banks": ("finance", "credit personal homes industry cards"), "Finance": ("finance", "nbfc personal homes vloans"), "Financial Technology (Fintech)": ("finance", "personal cards retail"), "Capital Markets": ("finance", "margin personal"), "Insurance": ("insurance", "personal vloans homes"),
         "Pharmaceuticals & Biotechnology": ("medicines", "medicines chemicals"), "Healthcare Services": ("health", "medicines"), "Healthcare Equipment & Supplies": ("health", "medicines"), "IT - Software": ("software", "software"), "IT - Services": ("software", "software"), "Telecom - Services": ("telecom", "electronics"), "Telecom -  Equipment & Accessories": ("electronics", "electronics electrical"),
         "Electrical Equipment": ("electrical", "electrical capital power renew"), "Industrial Products": ("machines", "machines metalgoods capital"), "Industrial Manufacturing": ("machines", "machines capital othertransport"), "Aerospace & Defense": ("vehicles", "othertransport capital electronics"), "Power": ("power", "power renew coal"), "Gas": ("gaswater", "gas"), "Oil": ("oilgas", "coal fuels"), "Petroleum Products": ("fuels", "fuels transport"), "Consumable Fuels": ("coal", "coal power"),
         "Chemicals & Petrochemicals": ("chemicals", "chemicals"), "Fertilizers & Agrochemicals": ("chemicals", "farm chemicals"), "Cement & Cement Products": ("cement", "cement building homes"), "Construction": ("construction", "building capital"), "Realty": ("property", "homes realty building"), "Ferrous Metals": ("steel", "metals building"), "Non - Ferrous Metals": ("metals", "metals electrical"), "Diversified Metals": ("metals", "metals ores"), "Minerals & Mining": ("ores", "ores metals"), "Metals & Minerals Trading": ("ores", "ores metals"),
         "Consumer Durables": ("electrical", "durables durloans"), "Personal Products": ("chemicals", "daily"), "Household Products": ("chemicals", "daily"), "Diversified FMCG": ("food", "daily food"), "Food Products": ("food", "food daily"), "Agricultural Food & other Products": ("food", "food farm"), "Beverages": ("food", "drinks"), "Cigarettes & Tobacco Products": ("food", "tobacco"), "Textiles & Apparels": ("textiles", "textiles clothes"),
         "Retailing": ("trade", "retail trade durloans"), "Leisure Services": ("hotels", "hotels"), "Entertainment": ("public", "durables"), "Commercial Services & Supplies": ("business", "trade"), "Other Consumer Services": ("public", "personal"), "Diversified": ("other", "factory")}
IIP, LOANS = ("Ministry of Statistics, index of industrial production", "https://www.mospi.gov.in/iip"), ("RBI, sectoral deployment of bank credit", "https://www.rbi.org.in/Scripts/Data_Sectoral_Deployment.aspx")
r1 = lambda x: None if x is None else round(float(x), 1)


def went(k, a, b):
    return b - a if k in PTS else 100 * (b / a - 1)


def travelled(con, k):
    """How far a force went in every three-month stretch since 2019, and where it stands."""
    s = [(a, x * (2204.62 if k == "copper" else 1)) for a, x, *_ in D.series(con, k)]       # copper futures are quoted per pound, the World Bank forecasts a tonne
    v = np.array([x[1] for x in s if x[0] >= "2019-01"], float)
    m = went(k, v[:-13], v[13:])
    r = (lambda x: round(float(x), 2)) if k in PTS else r1
    return {"pt": k in PTS, "now": round(float(s[-1][1]), 2), "on": T.day(s[-1][0]) if s[-1][0][4] == "-" else s[-1][0], "lo": r(np.percentile(m, 10)), "hi": r(np.percentile(m, 90)), "min": r(m.min()), "max": r(m.max()), "n": len(m), "spark": [round(float(x), 2) for x in v[-156::4]]}


def weekly(con):
    """Week -> the forces' moves, % (points for a yield), on the weeks all of them have."""
    F = {k: {D.H.week(r[0]): r[1] for r in D.series(con, k)} for k, _, _ in FORCES}
    ks = sorted(set.intersection(*(set(f) for f in F.values())))[-157:]
    return ks, np.column_stack([[went(k, F[k][a], F[k][b]) for a, b in zip(ks, ks[1:])] for k, _, _ in FORCES])


def sums(con, v):
    """Weekly returns of today's holdings of each fund, of the benchmark and of every share, on the same weeks."""
    ks, M = weekly(con)
    last, S = v["months"][-1], {}
    for j, r in enumerate(v["rows"]):
        w = X.weeks(con, r[3])
        if sum(k in w for k in ks) > 100:
            S[j] = np.array([100 * (w[b] / w[a] - 1) if a in w and b in w else np.nan for a, b in zip(ks, ks[1:])])

    def line(w):
        num, den = np.zeros(len(ks) - 1), np.zeros(len(ks) - 1)
        for j, x in w.items():
            if j in S and x > 0:
                ok = ~np.isnan(S[j])
                num[ok] += x * S[j][ok]; den[ok] += x
        return np.divide(num, den, out=np.full(len(num), np.nan), where=den > 0), sum(x for j, x in w.items() if j in S) / max(1e-9, sum(w.values()))
    return ks, M, S, {**{f["key"]: line(v["w"][f["key"]][f["months"][-1]]) for f in v["funds"] if f["files"] and f["months"]}, "b": line(v["b"][last])}


def slope(y, M):
    ok = ~np.isnan(y)
    if ok.sum() < 100:
        return None
    b, se, r2 = X.fit(y[ok], M[ok])
    h = ok.sum() // 2
    b1, b2 = X.fit(y[ok][:h], M[ok][:h])[0], X.fit(y[ok][h:], M[ok][h:])[0]
    return [{"b": round(float(b[j]), 3), "e": round(2.58 * float(se[j]), 3), "sure": bool(abs(b[j]) > 2.58 * se[j] and b1[j] * b2[j] > 0 and b1[j] * b[j] > 0)} for j in range(len(FORCES))]


def mix(con, held):
    """{wider industry: per cent of the fund} for {isin: per cent}, the largest first."""
    wide, out = dict(con.execute("SELECT isin, broad_industry FROM company_classification")), {}
    for i, x in held.items():
        if wide.get(i) in ABOUT:
            out[wide[i]] = out.get(wide[i], 0) + x
    return dict(sorted(out.items(), key=lambda x: -x[1]))


def parts(con, M, Mb):
    """Every industry of the fund or its benchmark: what each holds, its place in the official supply table and the newest official figure of demand that speaks of it."""
    t, out = supply.table()["nodes"], []
    for g in sorted({**Mb, **M}, key=lambda g: (-M.get(g, 0), -Mb.get(g, 0))):
        k, ids = ABOUT[g]
        d = demand(con, {g: 1})
        out.append({"name": g, "w": r1(M.get(g, 0)), "b": r1(Mb.get(g, 0)), "node": k, "at": t[k]["name"], "say": d and [d[0]["name"], d[0]["now"], d[0]["was"], d[0]["on"], d[0]["src"][1]]})
    return out


def chain(con, M):
    """What the fund's main industries buy, and who buys from them: official accounts, % of each side."""
    t = supply.table()
    n, out = t["nodes"], []
    part = {}
    for g, x in M.items():
        part[ABOUT[g][0]] = part.get(ABOUT[g][0], 0) + x
    for k, name in [(k, n[k]["name"]) for k, _ in sorted(part.items(), key=lambda x: -x[1])[:3]]:
        i, o = sorted(((a, v) for a, b, v in t["flows"] if b == k), key=lambda x: -x[1]), sorted(((b, v) for a, b, v in t["flows"] if a == k), key=lambda x: -x[1])
        si, so = sum(v for _, v in i), sum(v for _, v in o)
        out.append({"id": k, "name": name, "in": [[n[a]["name"], round(100 * v / si, 1), a] for a, v in i[:8]], "out": [[n[b]["name"], round(100 * v / so, 1), b] for b, v in o[:7]], "buys": round(si / 100), "sells": round(so / 100), "w": r1(part[k])})
    return out


def demand(con, M):
    """The official figures that speak of the fund's industries: each industry's first one, the largest industry first, then their second ones."""
    sets, ids, out = [ABOUT[g][1].split() for g in M], [], []
    for k in range(5):
        for s in sets[:8]:
            if k < len(s) and s[k] not in ids and len(ids) < 6:
                ids.append(s[k])
    for name, sid in (SERIES[k] for k in ids):
        yoy = sid.startswith("IIP")
        who, url = IIP if yoy else LOANS
        r = con.execute("SELECT substr(period, 1, 7), value FROM macro_series WHERE series_id = ? AND value IS NOT NULL ORDER BY period", (sid,)).fetchall()
        d = dict(r)
        x = [[p, round(v, 1)] for p, v in d.items()] if yoy else [[p, round(100 * (v / d[q] - 1), 1)] for p, v in d.items() if (q := f"{int(p[:4]) - 1}{p[4:]}") in d and d[q]]
        x = x[-36:]
        if len(x) > 12:
            out.append({"name": name, "x": [T.month(p) for p, _ in x], "v": [v for _, v in x], "now": x[-1][1], "was": x[-4][1], "on": T.month(x[-1][0]), "src": [who, url]})
    return out


def page(con, key):
    B.fresh(con)
    if key not in B.base(con)["schemes"]:
        return {"found": False}
    return B.mem(("whatif", OWN, X.OWN, key, T.now().date().isoformat()), lambda: _page(con, key))


def _page(con, key):
    v = R.versus(con, key)
    ks, M, S, L = sums(con, v)
    last, seg = v["months"][-1], X.R.segments(con)
    F = []
    for j, (k, name, wb) in enumerate(FORCES):
        o = X.OUTLOOK.get(wb)
        t = travelled(con, k)
        F.append({"id": k, "name": name, **t, "words": WORD[k], "unit": o[1] if o else "₹ a dollar" if k == "usdinr" else "% a year" if k in PTS else "points", "bank": {"y": ["2025", "2026", "2027", "2028"], "v": list(o[2:]), "to": r1(100 * (o[4] / t["now"] - 1))} if o else None})
    funds = []
    bl = L["b"][0]
    for f in v["funds"]:
        if f["key"] not in L:
            continue
        y, cov = L[f["key"]]
        a, z = slope(y, M), slope(y - bl, M)
        if a and z and cov > .7:
            funds.append({"key": f["key"], "name": f["name"], "me": f["me"], "own": a, "gap": z, "cover": round(100 * cov)})
    b = slope(bl, M)
    w, bw = v["w"][key].get(last) or {}, v["b"][last]
    rows = []
    for j, y in S.items():
        if w.get(j, 0) < .05 and bw.get(j, 0) < .3 and not any((v["w"][f["key"]].get(f["months"][-1]) or {}).get(j, 0) > 1 for f in v["funds"] if f["files"] and f["months"]):
            continue
        s = slope(y, M)
        if s:
            r = v["rows"][j]
            f = {k: [x["v"], x["url"], x["page"]] for k, x in X.filed(con, r[3]).items()}
            rows.append({"isin": r[3], "name": N.person(r[3], con) or r[1], "seg": r[2], "w": round(w.get(j, 0), 2), "b": round(bw.get(j, 0), 2), "s": s, "filed": f})
    rows.sort(key=lambda r: -abs(r["w"] - r["b"]))
    me = next((f for f in funds if f["me"]), None)
    say = []
    if me:
        for j, (k, name, _) in enumerate(FORCES[1:], 1):
            g, f = me["gap"][j], F[j]
            big = f["hi"] if abs(f["hi"]) > abs(f["lo"]) else f["lo"]
            if g["sure"]:
                say.append([1 if g["b"] * big > 0 else -1, f"{name} is a bet you hold whether you meant to or not. When it rose {'half a point' if k in PTS else '10%'}, your holdings did {(z := .5 if k in PTS else 10) * g['b']:+.1f} points against the benchmark in the same weeks (give or take {z * g['e']:.1f}), and in both halves of the three years."])
        if not say:
            say.append([0, "None of these forces has clearly helped or hurt your holdings against the benchmark over three years. What separates you from it is the companies you picked, and the industries they are in, more than oil, metals, the rupee or interest rates."])
    held = mix(con, {v["rows"][j][3]: x for j, x in (w or bw).items()})
    return {"found": True, "name": me and me["name"], "bench": v["bench"]["name"], "forces": F, "funds": funds, "b": b, "rows": rows, "say": say, "rbi": RBI, "demand": demand(con, held), "chain": chain(con, held), "mix": [[g, r1(x)] for g, x in held.items()], "parts": parts(con, held if w else {}, mix(con, {v["rows"][j][3]: x for j, x in bw.items()})), "held": bool(w), "weeks": len(ks) - 1,
            "src": [["Forecasts for oil and metals", "World Bank, Commodity Markets Outlook, October 2026", X.CMO, "outside"], ["Growth, prices and the repo rate", "Reserve Bank of India, policy resolution of 4 December 2026, paragraphs 5 and 7", RBI["url"], "outside"],
                    ["Prices of the forces", "Yahoo Finance futures and index closes; European Central Bank for the rupee; Reserve Bank of India and NSE's bond index for the yield", "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html", "filed"], ["Who buys from whom", "Ministry of Statistics, Supply and Use Tables 2023-24", supply.table()["url"], "filed"],
                    ["Sensitivities", f"Our own sums: {len(ks) - 1} weeks to today, today's holdings, all {len(FORCES)} forces measured together", None, "ours"]]}


def _selftest(con=None):
    c = con or sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True)
    rng = np.random.default_rng(1)
    M = rng.normal(size=(150, len(FORCES)))
    s = slope(1 * M[:, 0] - .5 * M[:, 1] + rng.normal(size=150) * .3, M)
    assert abs(s[0]["b"] - 1) < .15 and abs(s[1]["b"] + .5) < .15 and s[1]["sure"] and not s[3]["sure"] or abs(s[3]["b"]) < .1
    t = (ROOT / "data/raw/rbi_mpc/resolution_2026-12-04.html")                 # the typed projections must still be what the resolution says
    if t.exists():
        import html, re
        x = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t.read_text(encoding="utf-8", errors="replace"))))
        assert "projected to be 5.3 per cent with Q3 at 6.3 per cent; and Q4 at 6.1 per cent" in x and "projected at 7.5 per cent, Q3 at 7.5 per cent and Q4 at 7.1 per cent" in x
    p = page(c, X.RD.HOME)
    assert p["found"] and len(p["funds"]) >= 3 and len(p["rows"]) > 25 and "NaN" not in json.dumps(p)
    assert all(abs(f["bank"]["to"]) < 90 for f in p["forces"] if f["bank"])                  # a forecast in another unit than the price shows up here
    y = next(f for f in p["forces"] if f["id"] == "in10y")                          # the yield is the page 1 figure, and its moves are points
    assert y["pt"] and 4 < y["now"] < 12 and -2 < y["min"] < y["lo"] < 0 < y["hi"] < y["max"] < 2 and not any(f["pt"] for f in p["forces"] if f["id"] != "in10y")
    for c_ in p["chain"]:
        assert sum(x[1] for x in c_["in"]) <= 100.5


if __name__ == "__main__":
    import time
    c = sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True)
    B.load(c); t = time.time()
    v = R.versus(c, X.RD.HOME); print("versus", round(time.time() - t, 1))
    p = page(c, X.RD.HOME); print(round(time.time() - t, 1), "s", len(json.dumps(p)))
    for f in p["forces"]: print({k: x for k, x in f.items() if k != "spark"})
    for f in p["funds"]: print(f["name"], f["cover"], [(x["b"], x["e"], x["sure"]) for x in f["own"]], "gap", [(x["b"], x["e"], x["sure"]) for x in f["gap"]])
    print(p["say"]); print([(d["name"], d["now"], d["was"], d["on"]) for d in p["demand"]]); print(json.dumps(p["chain"])[:900])
    print([(r["name"], [(x["b"], x["sure"]) for x in r["s"]]) for r in p["rows"][:6]])
    _selftest(c); print("whatif self-test passed")
