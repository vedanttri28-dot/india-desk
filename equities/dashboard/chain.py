"""How it all connects: one company read as a chain, from the world outside to the weight in the fund, with every link tested for whether its two ends agree.

  the parts    the world outside -> the business -> what the chief said -> promoters and the company -> funds -> the share -> what the price needs -> your fund
  the links    each joins two parts and says whether they fit or clash, in the figures of both. A clash is the useful one: one of the two is wrong or early
  one line     two years of the share with results, calls, promoters, funds and your own trades under it, on the same dates

  page(con, key)         every company of the fund and its benchmark, the most clashes first
  page(con, key, isin)   one company

Every part is read from the page that owns it, so a figure here is the figure there. The rules are fixed and written beside each other in parts() and links(). They describe. None was tested as a way to beat the market.
"""
import sqlite3
import statistics as st
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [p for p in (str(ROOT / "scripts"),) if p not in sys.path]
import boat as B
import calls as CA
import company as C
import deeds as D
import everybody as E
import factors as X
import mine as MI
import notes as N
import pm as P
import results as RS
import today as T

OWN = N.mark(Path(__file__))
MON = {m: n + 1 for n, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
NEED = {"brent": 5, "copper": 5, "aluminium": 5, "natgas": 10, "inr_usd": 2}      # per cent between two quarters before a force counts as having moved
FORCE = {"brent": ("crude oil", "dearer", "cheaper"), "copper": ("copper", "dearer", "cheaper"), "aluminium": ("aluminium", "dearer", "cheaper"), "natgas": ("gas", "dearer", "cheaper"), "inr_usd": ("the dollar", "dearer in rupees", "cheaper in rupees")}
PART = {"world": "The world outside", "firm": "The business", "words": "What the chief said", "inside": "Promoters and the company", "funds": "Other funds", "share": "The share", "need": "What the price needs", "you": "Your fund"}
r1 = lambda v, n=1: None if v is None or v != v else round(float(v), n)
pc = lambda v, d=0: f"{abs(v):.{d}f}%"
up = lambda s: s[:1].upper() + s[1:]


def quarter(q):
    """'Sep 2026' -> first and last day."""
    m, y = MON[q[:3]], int(q[4:])
    a = m - 2
    return f"{y}-{a:02d}-01", f"{y}-{m:02d}-31"


def world(con):
    """driver -> its daily level, rupee prices for what is bought in dollars left apart from the dollar itself."""
    def build():
        days, v = X.M.frame(con)
        return list(days), {k: np.array(v[X.WORLD[k]], float) for k in NEED if X.WORLD[k] in v}
    return B.mem(("chain_world", OWN, date.today().isoformat()), build)


def forces(con, i, q):
    """What moved outside between the company's newest quarter and the same quarter a year before, and since. Only drivers with a stated link to this company."""
    sg, (days, W), out = X.signs(con).get(i, {}), world(con), []
    if not q:
        return out
    a, z = quarter(q)
    old = lambda d: f"{int(d[:4]) - 1}{d[4:]}"
    mean = lambda v, lo, hi: (lambda x: float(np.mean(x)) if len(x) >= 30 else None)([y for d, y in zip(days, v) if lo <= d <= hi and y == y])
    for k, e in sg.items():
        if k not in W or not e["dir"]:
            continue
        now, was, last = mean(W[k], a, z), mean(W[k], old(a), old(z)), [y for y in W[k][-10:] if y == y]
        if not now or not was or not last:
            continue
        ch, since = 100 * (now / was - 1), 100 * (last[-1] / now - 1)
        out.append({"k": k, "name": FORCE[k][0], "ch": r1(ch), "since": r1(since), "dir": e["dir"], "size": e["mag"], "v": 0 if abs(ch) < NEED[k] else e["dir"] * (1 if ch > 0 else -1), "next": 0 if abs(since) < NEED[k] else e["dir"] * (1 if since > 0 else -1), "why": e["why"], "ev": e["ev"], "url": e["url"], "page": e["page"]})
    return sorted(out, key=lambda f: -f["size"] * abs(f["ch"] / NEED[f["k"]]))


def move(f, k="ch"):
    n, a, b = FORCE[f["k"]]
    return f"{n} {pc(f[k])} {a if f[k] > 0 else b}"


def flows(con):
    """{isin: {month: ₹ crore}} what active funds and insurers bought less what they sold, month by month. A fund counts only where it has a full list at both ends."""
    def build():
        F, px = E.frame(con), E.prices(con)
        if not F:
            return {}, []
        d, ms, L = F["D"], F["months"], E.funds(con)
        act = {n for n, z in enumerate(L) if not z["passive"]}
        out = defaultdict(dict)
        for m in range(1, len(ms)):
            x, y = d[d.m == m - 1], d[d.m == m]
            ok = (set(x.f) & set(y.f) & act) - {n for n, k in enumerate(F["funds"]) if {(k, ms[m - 1]), (k, ms[m])} & E.gaps()}
            a, b = (z[z.f.isin(ok) & z.q.notna()].groupby("i").q.sum() for z in (x, y))
            ch = b.sub(a, fill_value=0)
            if ms[m] not in px.index:
                continue
            p = px.loc[ms[m]]
            for i, q in ch.items():
                s = F["shares"][i]
                v = p.get(s)
                if v == v and v is not None:
                    out[s][ms[m]] = round(float(q) * float(v) / 1e7, 1)
        return dict(out), ms[1:]
    return B.mem(("chain_flows", OWN, E.mark()), build)


def parts(con, key, i, S):
    """The eight parts. v: 1 points up, -1 points down, 0 neither, None not known."""
    r, u, name = S["res"].get(i), S["uni"].get(i) or {}, N.person(i, con)
    out = {}
    put = lambda k, v, big, line, tab: out.__setitem__(k, {"k": k, "name": PART[k], "v": v, "big": big, "line": line, "tab": tab})
    # the world outside
    fo = forces(con, i, r["q"] if r else None)
    hot = [f for f in fo if f["v"]]
    net = sum(f["v"] * f["size"] for f in hot)
    put("world", (1 if net > 0 else -1 if net < 0 else 0) if fo else None, up(move(hot[0])) if hot else "Quiet" if fo else "No link on file",
        f"{up(T.joined([move(f) for f in hot[:3]]))} in the quarter to {r['q']} than a year before." if hot else f"Nothing that is known to matter to it moved much in the quarter to {r['q']}." if fo else "We have no stated link between it and crude, metals or the dollar.", "factors")
    # the business
    if r and r.get("sy") is not None:
        opg = 100 * (r["op"] / r["opy"] - 1) if r.get("op") and (r.get("opy") or 0) > 0 and r.get("m") is not None else None
        g, my, what = opg if opg is not None else r.get("ny"), r.get("my"), "operating profit" if opg is not None else "profit"
        v = None if g is None else -1 if g < 0 or r["sy"] < 0 else 1 if g >= 10 else 0
        put("firm", v, f"Sales {'+' if r['sy'] >= 0 else '−'}{pc(r['sy'])}", f"Sales {'rose' if r['sy'] >= 0 else 'fell'} {pc(r['sy'])} in the quarter to {r['q']}" + (f" and {what} {'rose' if g >= 0 else 'fell'} {pc(g)}" if g is not None and abs(g) < 500 else "") + (f". It kept ₹{abs(my):.1f} {'more' if my > 0 else 'less'} of every ₹100 of sales." if my is not None and abs(my) >= .1 else "."), "proof")
        out["firm"] |= {"g": g, "my": my, "sy": r["sy"], "q": r["q"]}
    else:
        put("firm", None, "No figures", "We hold no quarter to set beside a year before.", "numbers")
    # words
    c = (S["call"].get(i) or [None])[-1]
    if c and c["v"] != "new":
        v = {"surer": 1, "less": -1}.get(c["v"], 0)
        put("words", v, {1: "Surer than usual", -1: "Less sure than usual"}.get(v, "As usual" if c["v"] == "same" else "Mixed"), f"{up(CA.SURE[c['v']]).lower().capitalize()}, by the count of doubting words and straight answers on the call of {T.day(c['at'][:10]) if c.get('at') else T.month(c['m'])}." + (f" {c['refused']} question{'s' if c['refused'] > 1 else ''} went unanswered." if c.get("refused") else ""), "papers")
    else:
        put("words", None, "No reading", "There are too few calls on file to know how this chief usually sounds.", "papers")
    # promoters and the company
    lo = B.back(S["last"], 6)
    mk = sum(x for (j, m), x in S["mk"].items() if j == i and m > lo)
    hs = S["own"].get(i, {}); ys = sorted(hs)
    yr = u.get("proch")
    act = [x for x in S["deed"].get(i, []) if x["k"] != "dividend" and x["on"][:7] > B.back(S["last"], 12)]
    v = (1 if mk >= .1 else -1 if mk <= -.1 else 1 if (yr or 0) >= 1 else -1 if (yr or 0) <= -1 else 0) if hs or mk or yr is not None else None
    say = f"Promoters {'bought' if mk > 0 else 'sold'} {abs(mk):.2f}% of the company in the market in six months." if abs(mk) >= .1 else f"Promoters own {abs(yr):.1f} points {'more' if yr > 0 else 'less'} than a year ago." if yr is not None and abs(yr) >= 1 else "Promoters have hardly moved in a year." if v is not None and (u.get("promoter") or 0) >= 1 else "It has no promoter to speak of."
    if act:
        say += f" The company: {D.KIND[act[0]['k']][0].lower()}, {T.month(act[0]['on'][:7])}."
    put("inside", v if (u.get("promoter") or 0) >= 1 or mk else None, "Bought" if v == 1 else "Sold down" if v == -1 else "No change", say, "deeds")
    # other funds
    b = S["board"].get(i)
    if b and b["buy"] + b["sell"] >= 3:
        v = 1 if b["cr"] > 0 and b["buy"] > b["sell"] else -1 if b["cr"] < 0 and b["sell"] > b["buy"] else 0
        put("funds", v, f"{b['buy']} bought, {b['sell']} sold", f"{b['buy']} active funds chose to buy in three months and {b['sell']} sold. The net change is {'+' if b['cr'] >= 0 else '−'}₹{abs(b['cr']):,.0f} crore.", "buyers")
        out["funds"]["cr"] = b["cr"]
    else:
        put("funds", None, "Hardly traded", "Too few funds traded it in three months to say.", "buyers")
    # the share
    px, sec = S["px"].get(i), S["sec"].get(S["fact"][i]["sector"])
    a = 100 * (px.iloc[-1] / px.iloc[-13] - 1) if px is not None and len(px) > 12 and px.iloc[-1] == px.iloc[-1] and px.iloc[-13] == px.iloc[-13] and i not in S["cut"] else None
    if a is not None and sec is not None:
        put("share", 1 if a - sec >= 5 else -1 if a - sec <= -5 else 0, f"{'+' if a >= 0 else '−'}{pc(a)} in a year", f"The share {'rose' if a >= 0 else 'fell'} {pc(a)} in twelve months. The middle share of its sector {'rose' if sec >= 0 else 'fell'} {pc(sec)}.", "chart")
        out["share"]["a"] = a
    else:
        put("share", None, "No full year", "It has no clean year of prices, because it is new to the market or split off a business.", "chart")
    # what the price needs
    n, g5 = u.get("need"), u.get("g5")
    if n is not None and g5 is not None:
        put("need", 1 if n <= g5 - 3 else -1 if n >= g5 + 3 else 0, f"{n:.0f}% a year", f"Today's price needs cash to grow about {n:.0f}% a year for ten years. Sales grew {g5:.0f}% a year over the last five.", "dcf")
        out["need"] |= {"n": n, "g5": g5}
    else:
        put("need", None, "Cannot say", "The cash flow on file is too small or too uneven to work back from the price.", "dcf")
    w, z = S["W"].get(i, (0, 0))[:2]
    w, z = w or 0, z or 0
    put("you", 1 if w - z >= .1 else -1 if w - z <= -.1 else 0, f"{w:.1f}% held", (f"You hold {w:.2f}% against {z:.2f}% in the benchmark." if z >= .005 else f"You hold {w:.2f}%. It is not in the benchmark.") if w >= .005 else (f"You hold none. The benchmark has {z:.2f}%." if z >= .005 else "Neither you nor the benchmark holds it."), "you")
    out["you"] |= {"w": r1(w, 2), "b": r1(z, 2)}
    return out, fo


def links(p, fo, r):
    """Each link: [from, to, 1 fits, -1 clashes, 0 says little, the sentence, where to look]."""
    L, A = [], lambda a, b, v, say, go: L.append({"a": a, "b": b, "v": v, "say": say, "go": go})
    V = lambda k: p[k]["v"]
    f = p["firm"]
    if V("world") and f.get("my") is not None:
        hot = T.joined([move(x) for x in fo if x["v"] == V("world")][:2])
        m, side = f["my"], "help" if V("world") > 0 else "hurt"
        if abs(m) < .5:
            A("world", "firm", 0, f"{up(hot)} should {side} it, yet the margin hardly moved. Prices or other costs made up the difference.", "proof")
        elif (m > 0) == (V("world") > 0):
            A("world", "firm", 1, f"{up(hot)} should {side} it, and the margin {'rose' if m > 0 else 'fell'} {abs(m):.1f} points.", "proof")
        else:
            A("world", "firm", -1, f"{up(hot)} should {side} it, but the margin {'rose' if m > 0 else 'fell'} {abs(m):.1f} points. Something else outweighed it: its own prices, what it sold, or another cost.", "proof")
    nx = [x for x in fo if x["next"]]
    if nx and f.get("q"):
        s = sum(x["next"] * x["size"] for x in nx)
        A("world", "firm", 0, f"Since {f['q']} closed: {T.joined([move(x, 'since') for x in nx[:2]])} than in that quarter. {'That should help the next results.' if s > 0 else 'That should weigh on the next results.' if s < 0 else 'The two pull against each other.'}", "assume")
    if V("firm") and V("words") is not None:
        if V("words"):
            fit = V("firm") == V("words")
            A("firm", "words", 1 if fit else -1, ("The figures are good and the chief sounded surer." if V("firm") > 0 else "The figures are weak and the chief sounded less sure.") if fit else ("The figures are good but the chief sounded less sure than usual. Read what they would not answer." if V("firm") > 0 else "The figures are weak but the chief sounded surer than usual. Ask what they can see that the accounts do not show."), "papers")
        else:
            A("firm", "words", 0, f"The figures are {'good' if V('firm') > 0 else 'weak'} and the chief sounded much as always.", "papers")
    if V("inside"):
        o = V("words") or V("firm")
        if o:
            src = "words" if V("words") else "firm"
            good = ("the chief sounded surer" if o > 0 else "the chief sounded less sure") if src == "words" else ("the business is growing" if o > 0 else "the business is weaker")
            A(src, "inside", 1 if o == V("inside") else -1, f"{up(good)}, {'and' if o == V('inside') else 'but'} promoters {'raised' if V('inside') > 0 else 'cut'} their stake." + ("" if o == V("inside") else " A stake can also fall because new shares went to others." if V("inside") < 0 else ""), "deeds")
    if V("firm") and V("funds"):
        A("firm", "funds", 1 if V("firm") == V("funds") else -1, f"The figures are {'good' if V('firm') > 0 else 'weak'} {'and' if V('firm') == V('funds') else 'but'} funds were net {'buyers' if V('funds') > 0 else 'sellers'}." + ("" if V("firm") == V("funds") else " They may think the price already has it." if V("firm") > 0 else " They may be looking past this quarter."), "buyers")
    if V("funds") and V("share"):
        A("funds", "share", 1 if V("funds") == V("share") else 0, f"Funds {'bought' if V('funds') > 0 else 'sold'} a share that has run {'ahead of' if V('share') > 0 else 'behind'} its sector." + (" They are following the price." if V("funds") == V("share") and V("funds") > 0 else " They are leaning against the price." if V("funds") != V("share") else ""), "buyers")
    t = (r or {}).get("ptrend") or []
    if p["share"].get("a") is not None and len(t) == 9 and not r.get("odd") and all(x is not None for x in t) and sum(t[1:5]) > 0 and sum(t[5:]) > 0:
        g, a = 100 * (sum(t[5:]) / sum(t[1:5]) - 1), p["share"]["a"]
        d = 100 * ((1 + a / 100) / (1 + g / 100) - 1)
        if abs(g) < 300:
            A("firm", "share", 0 if abs(d) < 10 else 1 if (a > 0) == (g > 0) else -1, f"Profit {'rose' if g >= 0 else 'fell'} {pc(g)} over four quarters and the share {'rose' if a >= 0 else 'fell'} {pc(a)}. " + ("So the price has kept pace with profit." if abs(d) < 10 else f"So investors now pay {pc(d)} {'more' if d > 0 else 'less'} for each rupee of profit than a year ago."), "numbers")
    if V("need") is not None and "n" in p["need"] and f.get("sy") is not None:
        n, s = p["need"]["n"], f["sy"]
        A("share", "need", 1 if s >= n else -1, f"The price needs {n:.0f}% a year. " + (f"Sales are growing {s:.0f}% now, so it is getting that for the moment." if s >= n else f"Sales are growing {s:.0f}% now, so it is not getting that." if s >= 0 else f"Sales are falling {abs(s):.0f}% now, so it is not getting that."), "dcf")
    know = [V(k) for k in ("firm", "words", "inside", "funds", "need") if V(k) is not None]
    s = sum(know)
    n = sum(x == (1 if s > 0 else -1) for x in know)
    if V("you") and abs(s) >= 2 and len(know) >= 3 and n >= .6 * len(know):
        A("need", "you", 1 if (s > 0) == (V("you") > 0) else -1, f"{n} of {len(know)} parts point {'up' if s > 0 else 'down'} and you hold {'more' if V('you') > 0 else 'less'} of it than the benchmark.", "you")
    return L


def setting(con, key):
    """Everything the parts are read from, once for all companies."""
    def build():
        px, F = E.prices(con), B.facts(con)
        sec = defaultdict(list)
        for i in F:
            if i in px and len(px) > 12 and px[i].iloc[-1] == px[i].iloc[-1] and px[i].iloc[-13] == px[i].iloc[-13]:
                sec[F[i]["sector"]].append(100 * (px[i].iloc[-1] / px[i].iloc[-13] - 1))
        import buyers as BY
        import sides
        deed = defaultdict(list)
        for x in D.every(con):
            deed[x["isin"]].append(x)
        lo = B.back(px.index[-1], 12)
        return {"fact": F, "res": RS.every(con), "uni": C.universe(con), "call": CA.book() if CA.FILE.exists() else {}, "own": D.stakes(con), "mk": D.market(con), "deed": deed, "board": {r["isin"]: r for r in BY.board(con, key, 3)}, "px": {i: px[i] for i in px}, "sec": {s: st.median(v) for s, v in sec.items() if len(v) >= 5},
                "last": px.index[-1], "cut": {i for i, d in sides.parted(con).items() if d > lo}, "W": MI.ours(con, P.unit(con, key, None), 0) or {}}
    return B.mem(("chain_set", OWN, key, E.mark(), date.today().isoformat()), build)


def page(con, key, isin=None):
    B.fresh(con)
    if key not in B.base(con)["schemes"]:
        return {"found": False, "why": "Choose a fund with a portfolio file first."}
    S = setting(con, key)
    return one(con, key, isin, S) if isin else B.mem(("chain_all", OWN, key, date.today().isoformat()), lambda: whole(con, key, S))


def whole(con, key, S):
    rows = []
    for i, x in S["W"].items():
        if i not in S["fact"] or max(x[0] or 0, x[1] or 0) < .02:
            continue
        p, fo = parts(con, key, i, S)
        L = links(p, fo, S["res"].get(i))
        know = [p[k]["v"] for k in ("firm", "words", "inside", "funds", "share", "need") if p[k]["v"] is not None]
        bad = [l for l in L if l["v"] < 0]
        rows.append({"isin": i, "name": N.person(i, con), "w": p["you"]["w"], "b": p["you"]["b"], "v": {k: p[k]["v"] for k in PART}, "big": {k: p[k]["big"] for k in PART}, "up": sum(v > 0 for v in know), "down": sum(v < 0 for v in know), "of": len(know), "clash": len(bad), "say": [l["say"] for l in bad]})
    rows.sort(key=lambda r: -max(r["w"], r["b"]))
    big = [r for r in rows if r["w"] >= 1]
    agst = [r for r in rows if r["w"] - r["b"] >= .5 and r["down"] - r["up"] >= 2]
    miss = [r for r in rows if r["b"] - r["w"] >= .5 and r["up"] - r["down"] >= 2]
    say = [f"{sum(r['up'] > r['down'] for r in big)} of your {len(big)} holdings of 1% or more have more parts pointing up than down."]
    nm = lambda L: T.joined([r["name"] for r in sorted(L, key=lambda r: -abs(r["w"] - r["b"]))[:4]])
    if agst:
        say.append(f"You hold more than the benchmark of {nm(agst)}, where most parts point down.")
    if miss:
        say.append(f"You hold less than the benchmark of {nm(miss)}, where most parts point up.")
    return {"found": True, "parts": PART, "rows": rows, "say": say, "src": SRC}


def one(con, key, i, S):
    if i not in S["fact"]:
        return {"found": False, "why": "We hold no record of this company."}
    p, fo = parts(con, key, i, S)
    r = S["res"].get(i)
    L = links(p, fo, r)
    name = N.person(i, con)
    know = {k: p[k]["v"] for k in ("firm", "words", "inside", "funds", "share", "need") if p[k]["v"] is not None}
    u, d = [PART[k] for k, v in know.items() if v > 0], [PART[k] for k, v in know.items() if v < 0]
    one_ = lambda x: "s" if len(x) == 1 and x[0] not in (PART["funds"], PART["inside"]) else ""
    low = lambda x: T.joined([y[0].lower() + y[1:] for y in x])
    say = [(f"For {name}, {low(u)} point{one_(u)} up" if u else f"For {name}, nothing points up") + (f" and {low(d)} point{one_(d)} down." if d else " and nothing points down.")]
    bad = [l for l in L if l["v"] < 0]
    say.append(f"The parts clash in {len(bad)} place{'s' if len(bad) > 1 else ''}. That is where to look first." if bad else "No two parts clash.")
    # the line through time
    ms = list(S["px"][i].index)[-25:] if i in S["px"] else []
    px = [r1(v, 2) for v in S["px"][i].reindex(ms)] if ms else []
    fl, fm = flows(con)
    at = lambda d: d[:10]
    ev = {"res": [{"at": x["at"], "v": None if x["yoy"] is None else 1 if x["yoy"] >= 10 else -1 if x["yoy"] < 0 else 0, "t": f"Results, {x['q'] or 'quarter not read'}: " + (f"sales {'up' if x['yoy'] >= 0 else 'down'} {pc(x['yoy'])}" if x["yoy"] is not None else "no year before to compare") + (f". The share moved {'+' if x['raw1'] >= 0 else '−'}{pc(x['raw1'], 1)} that day" if x["raw1"] is not None else "")} for x in C.reactions(con, i) if ms and x["at"][:7] > ms[0]],
          "call": [{"at": at(c["at"]) if c.get("at") else c["m"] + "-15", "v": {"surer": 1, "less": -1}.get(c["v"], 0), "t": f"Call: {CA.SURE[c['v']].lower()}"} for c in S["call"].get(i) or [] if ms and c["m"] > ms[0]],
          "deed": [{"at": x["on"], "v": 0, "t": D.KIND[x["k"]][0] + (f": {x['say']}" if x["say"] else "")} for x in S["deed"].get(i, []) if ms and ms[0] < x["on"][:7] <= S["last"]] + [{"at": m + "-28", "v": 1 if v > 0 else -1, "t": f"Promoters {'bought' if v > 0 else 'sold'} {abs(v):.2f}% of the company in the market"} for (j, m), v in S["mk"].items() if j == i and abs(v) >= .05 and ms and m > ms[0]],
          "mine": []}
    import mirror as MR
    import rivals as R
    v = R.versus(con, key); col = {x[3]: n for n, x in enumerate(v["rows"])}
    if i in col:
        ev["mine"] = [{"at": t["p"] + "-28", "v": 1 if t["buy"] else -1, "t": f"You {'bought' if t['buy'] else 'sold'} {abs(t['bp'] or 0) / 100:.2f}% of the fund"} for t in MR.trades(v, key)[0] if t["i"] == col[i] and ms and t["p"] > ms[0]]
    f = fl.get(i, {})
    import ties as TI
    return {"found": True, "private": TI.of(con, i), "isin": i, "name": name, "sector": S["fact"][i]["sector"], "say": say, "parts": list(p.values()), "links": L, "forces": fo, "months": ms, "px": px, "flow": [f.get(m) if m in fm else None for m in ms], "ev": ev, "on": T.day(E.last()), "src": SRC}


SRC = [["Outside prices", "daily closes of crude, metals, gas and the dollar", None, "outside"], ["Which force matters to which company", "its own annual report where it says so, else the usual economics of its sector", None, "filed"], ["Results, calls, promoters", "filings with the exchange", "https://www.nseindia.com/companies-listing/corporate-filings-announcements", "filed"], ["Funds", "month end portfolio files of mutual funds, insurers and pension funds", None, "filed"], ["What the price needs, fits and clashes", "our sums and fixed rules, not tested as a way to beat the market", None, "ours"]]


def _selftest(con=None):
    assert quarter("Sep 2026") == ("2026-07-01", "2026-09-31") and quarter("Mar 2026")[0] == "2026-01-01"
    assert move({"k": "brent", "ch": -12.3}) == "crude oil 12% cheaper"
    if con is None:
        return
    key = "s-uti-utitransportationandlogistics"
    d = page(con, key)
    assert len(d["rows"]) > 30
    for s in d["say"]:
        T.assert_plain(s)
    for r in d["rows"][:25]:
        o = page(con, key, r["isin"])
        for s in o["say"] + [x["line"] for x in o["parts"]] + [l["say"] for l in o["links"]]:
            T.assert_plain(s)
        assert sum(l["v"] < 0 for l in o["links"]) == r["clash"]


if __name__ == "__main__":
    _selftest(sqlite3.connect(f"file:{(ROOT / 'data/research.db').as_posix()}?mode=ro", uri=True))
    print("ok")
