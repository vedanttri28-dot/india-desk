"""Call transcripts from before a big move, fetched from the public filing links already on file (screener.db books and company_document).

Kept in data/calls (never committed). One request at a time per site, robots.txt obeyed, a site that refuses is left alone.
Usage: py scripts/early_calls.py <sector> <from YYYY-MM> <to YYYY-MM>
"""
import hashlib, json, re, sqlite3, sys, threading, time, urllib.parse, urllib.robotparser, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/calls"
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
UA = {"User-Agent": "Mozilla/5.0"}


def ym(label):
    m = re.search(r"([A-Z][a-z]{2})[a-z]* (20\d\d)", label or "")
    return f"{m[2]}-{MON[m[1]]:02d}" if m and m[1] in MON else None


def links(isins, lo, hi):
    """{(isin, month): url} of transcripts between two months."""
    out = {}
    r = sqlite3.connect(f"file:{ROOT / 'data/research.db'}?mode=ro", uri=True)
    s = sqlite3.connect(f"file:{ROOT / 'data/screener.db'}?mode=ro", uri=True)
    for i in isins:
        for p, u in r.execute("SELECT period_label, url FROM company_document WHERE isin=? AND doc_type='transcript'", (i,)):
            out.setdefault((i, ym(p)), u)
        b = s.execute("SELECT body FROM book WHERE isin=?", (i,)).fetchone()
        for p, docs in (json.loads(zlib.decompress(b[0]))["docs"].get("calls") or []) if b else []:
            for k, u in docs:
                if k == "Transcript":
                    out.setdefault((i, ym(p)), u)
    return {k: u for k, u in out.items() if k[1] and lo <= k[1] <= hi}


def fetch(jobs):
    import requests
    hosts, log, lock = {}, {}, threading.Lock()
    for k, u in jobs.items():
        hosts.setdefault(urllib.parse.urlsplit(u).netloc, []).append((k, u))

    def run(host, todo):
        s = requests.Session(); s.headers.update(UA)
        rp = urllib.robotparser.RobotFileParser()
        try:
            t = s.get(f"https://{host}/robots.txt", timeout=20)
            rp.parse(t.text.splitlines() if t.ok and "<html" not in t.text[:500].lower() else [])
        except requests.RequestException:
            rp.parse([])
        bad = 0
        for (i, m), u in sorted(todo):
            p = OUT / f"{i}_{m}.pdf"
            if p.exists():
                note = "had"
            elif not rp.can_fetch("*", u):
                note = "robots"
            elif bad >= 3:
                note = "site refuses"
            else:
                try:
                    r = s.get(u, timeout=40); ok = r.ok and r.content[:5] == b"%PDF-"
                    if ok:
                        p.write_bytes(r.content)
                    bad = 0 if ok else bad + 1; note = "ok" if ok else f"{r.status_code} not a pdf"
                except requests.RequestException as e:
                    bad += 1; note = type(e).__name__
                time.sleep(1)
            with lock:
                log[f"{i}_{m}"] = [note, u]
    ts = [threading.Thread(target=run, args=a) for a in hosts.items()]
    [t.start() for t in ts]; [t.join() for t in ts]
    return log


if __name__ == "__main__":
    sys.path[:0] = [str(ROOT / "dashboard"), str(ROOT / "scripts")]
    import boat
    con = sqlite3.connect(f"file:{ROOT / 'data/research.db'}?mode=ro", uri=True); boat.load(con)
    F = boat.facts(con); sector, lo, hi = sys.argv[1:4]
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = links([i for i in F if F[i]["sector"] == sector], lo, hi)
    log = fetch(jobs); f = OUT / "log.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    f.write_text(json.dumps({**old, **log}, indent=0))
    import collections
    print(len(jobs), collections.Counter(v[0] for v in log.values()), {urllib.parse.urlsplit(v[1]).netloc for v in log.values() if v[0] not in ("ok", "had")})
