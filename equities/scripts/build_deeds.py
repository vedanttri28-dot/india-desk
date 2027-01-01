"""config/deeds.json: buybacks, placements, preferential issues, rights issues and open offers since January 2019, one line per event.
Read from the NSE announcements kept by the research project (one file per company). Filings about the same thing within six months are one event; its date is the first filing.
Usage: py scripts/build_deeds.py <folder with one announcements file per company>
"""
import collections, glob, html, json, re, sqlite3, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = re.compile(r"monitoring agency|daily buy|deviation|newspaper|credit rating|dividend|loss of share|trading window|investor meet|litigation|clarification|news verification|notice of|postal|voting|resignation|appointment", re.I)
NOT = re.compile(r"debenture|\bncds?\b|\bbonds?\b|\bunits?\b|invit|commercial paper|subsidiar(?:y|ies)|associate compan|preference shares|financial results|\bwos\b|further investment", re.I)
KINDS = {  # kind: (words, kinds of filing that prove the event)
    "buyback": (r"buy.?back", r"buy.?back|closure"),
    "placement": (r"qualified institution", r"qualified institution|allotment of sec"),
    "preferential": (r"preferential|\bwarrants?\b", r"preferential|allotment of sec|outcome of board"),
    "rights": (r"rights issue|rights basis|rights equity", r"rights issue|allotment of sec|outcome of board"),
    "offer": (r"open offer", r"open offer"),
}
num = lambda s: float(s.replace(",", "")) if s else None


def facts(t):
    n = re.search(r"([\d][\d, ]{4,}\d)\s*(?:\([^)]{0,160}\)\s*)?(?:fully |partly |paid|convertible |-|up |rights |new )*(?:equity shares|securities|warrants|shares)", t, re.I)
    p = re.search(r"(?:price of|at a price of|issue price of|price being)\s*(?:INR|Rs\.?|₹|Re\.?)\s*([\d,]+(?:\.\d+)?)", t, re.I)
    c = re.search(r"(?:INR|Rs\.?|₹)\s*([\d,]+(?:\.\d+)?)\s*crores?", t, re.I)
    return num(n[1].replace(" ", "")) if n else None, num(p[1]) if p else None, num(c[1]) if c else None


def main(folder):
    con = sqlite3.connect(f"file:{ROOT / 'data/research.db'}?mode=ro", uri=True)
    now = dict(con.execute("SELECT symbol, isin FROM company_classification"))
    out, last = [], ""
    for f in sorted(glob.glob(f"{folder}/*.json")):
        a = json.load(open(f, encoding="utf8")); i = now.get(a["symbol"])
        last = max([last] + [str(x.get("sort_date") or "")[:10] for x in a["rows"].values()])
        if not i:
            continue
        got = collections.defaultdict(list)
        for x in a["rows"].values():
            d, t = x.get("desc") or "", html.unescape(re.sub(r"\s+", " ", x.get("attchmntText") or ""))
            if SKIP.search(d) or SKIP.search(t[:60]):
                continue
            for k, (w, proof) in KINDS.items():
                if re.search(w, f"{d} {t}", re.I) and not (k in ("preferential", "placement", "rights") and NOT.search(t)) and re.search(r"20\d\d-\d\d-\d\d", str(x.get("sort_date"))):
                    got[k].append((str(x["sort_date"])[:10], bool(re.search(proof, d, re.I)), d, t, x.get("attchmntFile") or ""))
        for k, L in got.items():
            L.sort(); runs = [[L[0]]]
            for r in L[1:]:
                near = (date.fromisoformat(r[0]) - date.fromisoformat(runs[-1][-1][0])).days <= 183
                runs[-1].append(r) if near else runs.append([r])
            for r in runs:
                if not any(z[1] for z in r):
                    continue
                F = [facts(z[3]) for z in r]; pick = lambda n: next((v[n] for v in F if v[n]), None)
                best = max((z for z in r if z[1]), key=lambda z: (any(facts(z[3])), len(z[3]) > 90, -len(z[3])))
                say = re.sub(r"^.{0,90}?has (?:informed|submitted to) the Exchange (?:that |regarding |about |a copy of )*", "", best[3])[:260].strip(" '\"")
                out.append([k, i, r[0][0], r[-1][0], say, best[4], pick(0), pick(1), pick(2)])
    out.sort(key=lambda r: r[2])
    p = ROOT / "config/deeds.json"
    p.write_text(json.dumps({"to": last, "rows": out}, ensure_ascii=False, separators=(",", ":")), encoding="utf8", newline="\n")
    print(p.stat().st_size, last, collections.Counter(r[0] for r in out))
    for k in KINDS:
        for r in [r for r in out if r[0] == k][-4:]:
            print(r)


if __name__ == "__main__":
    main(sys.argv[1])
