"""The listed companies each prospectus names as its own rivals -> data/processed/ipo_rivals.json

  py scripts/ipo_rivals.py <folder of prospectus files> [only]     [only] = one file number, printed and not saved

SEBI makes every offer set its price beside listed companies in the same trade, under "Basis for Offer Price". Only names printed on the pages of that comparison count,
with their Limited, and only when they are a listed company on AMFI's list. Exchanges, raters and banks stand there as sources, so they are left out unless the offer is in their own trade.
"""
import json, re, sqlite3, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEEP, OUT = ROOT / "data/processed/ipo.json", ROOT / "data/processed/ipo_rivals.json"
PEER = re.compile(r"(?i)(?:listed|industry) (?:industry )?peers?|peer (?:group|compan)|listed compan(?:y|ies) in the same")
TABLE = re.compile(r"(?i)comparison (?:of|with)[^.]{0,90}(?:peers?|listed)|peer group P ?/ ?E|P ?/ ?E ratio")
NONE = re.compile(r"(?i)(?:there are )?no (?:directly comparable )?listed (?:compan\w+|peers?|entit\w+)[^.]{0,60}(?:india|comparable|similar|same)|not have (?:any|a)[^.]{0,30}comparable listed peer")
SOURCE = {"bse", "national stock exchange", "crisil", "icra", "care ratings", "icici securities", "jm financial", "motilal oswal financial services", "nuvama wealth management", "iifl capital services", "dam capital advisors", "axis bank", "icici bank", "hdfc bank", "state bank", "emkay global financial services", "choice international", "kfin technologies", "national securities depository", "central depository services", "anand rathi wealth"}
MONEY = re.compile(r"(?i)bank|financ|capital|securit|exchange|broking|asset|invest|credit|depositor|fund|insur|wealth|microfin|fintech|technologies")


def plain(s):
    return re.sub(r"\s+", " ", re.sub(r"\b(the|india)\b|[^a-z0-9 ]", " ", s.lower().replace("&", " and "))).strip()


def found(t, names, me):
    """[(plain name, isin)] of the listed companies a text names with their Limited, in order."""
    w = t.split(" ")
    for n, x in enumerate(w):
        if re.match(r"(?i)(limited|ltd)\b", x):
            for m in range(min(7, n), 0, -1):                                  # the longest name that ends here
                p = plain(" ".join(w[n - m:n]))
                if p in names and not me.endswith(p):                          # not the tail of its own name
                    yield p, names[p]
                    break


def read(a):
    f, names, me = a
    import pypdfium2
    try:
        d = pypdfium2.PdfDocument(f)
        T, own = {}, []
        for k in range(min(4, len(d))):                                        # the cover prints who the promoters are
            t = re.sub(r"\s+", " ", d[k].get_textpage().get_text_range())
            for m in re.finditer(r"(?i)(?:our promoters?|promoters? of (?:our|the) company)\W*(?:is|are|:|–|-)?\W*(?=\w)", t):
                own += [i for _, i in found(t[m.end():m.end() + 260], names, me) if i not in own]
        for k in range(50, min(len(d), 330)):
            t = re.sub(r"\s+", " ", d[k].get_textpage().get_text_range())
            if PEER.search(t):
                T[k] = t
    except Exception as e:
        return {"error": type(e).__name__}
    at = [k for k, t in T.items() if TABLE.search(t) and len(re.findall(r"\d+\.\d\d", t)) >= 12]     # a page of figures, not a mention in the text
    if not at:
        return {"own": own, "none": any(NONE.search(t) for t in T.values())}
    first = at[0]
    got, page = {}, None
    for k in (k for k in T if first <= k <= first + 12):
        for p, i in found(T[k], names, me):
            got.setdefault(i, [p, 0])[1] += 1
            page = page or k + 1
    mine = bool(MONEY.search(me))
    return {"own": own, "page": page, "rivals": [i for i, (p, c) in got.items() if mine and c > 1 or p not in SOURCE]}


def names():
    con = sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True)
    out, call = {}, {}
    for i, n in con.execute("SELECT isin, company FROM amfi_cap_rank WHERE isin IS NOT NULL ORDER BY as_of"):
        p = plain(re.sub(r"(?i)\b(ltd|limited)\b\.?", "", n))
        if len(p) > 2:
            out[p], call[i] = i, n
    for i, n in con.execute("SELECT isin, name_current FROM entity"):
        out[plain(re.sub(r"(?i)\b(ltd|limited)\b\.?", "", n))], call[i] = i, n
    return out, call


def main(box, only=None):
    N, call = names()
    D = json.loads(DEEP.read_text(encoding="utf8"))["issues"]
    jobs = {u: (f"{box}/{re.search(r'_(\d+)\.html', u)[1]}.pdf", N, plain(re.sub(r"(?i)\b(ltd|limited)\b\.?", "", x["name"]))) for u, x in D.items()}
    jobs = {u: j for u, j in jobs.items() if Path(j[0]).exists() and (not only or only in u)}
    with ProcessPoolExecutor(5) as p:
        R = dict(zip(jobs, p.map(read, jobs.values(), chunksize=3)))
    for u, r in R.items():
        for k in ("rivals", "own"):
            r[k] = [[i, call[i]] for i in r.get(k, []) if i != D[u].get("isin")]
        if only:
            print(D[u]["name"], r)
    if only:
        return
    OUT.write_text(json.dumps({"made": date.today().isoformat(), "issues": R}, ensure_ascii=False, separators=(",", ":")), encoding="utf8", newline="\n")
    print(len(D), "offers,", len(R), "files read,", sum(bool(r["rivals"]) for r in R.values()), "name a listed rival,", sum(bool(r.get("none")) for r in R.values()), "say there is none,", sum("error" in r for r in R.values()), "unreadable")


if __name__ == "__main__":
    main(*sys.argv[1:])
