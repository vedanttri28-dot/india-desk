"""What the Equities half says about a stock, so that a call made here never stands beside the opposite view without a word about it.

Equities answers the same six questions about every Nifty 500 company each day (equities/dashboard/reading.py). Once it is open in this server its own answers of today are used;
until then the ones saved in market.json (make_market.py)."""
import sys

import pandas as pd

import market as MK
from rupee import IN

BAD, GOOD = "Equities research flags concerns on this stock", "Equities research rates this stock well"
LEAN = 2                                                   # this many more answers one way than the other is a lean, when Equities itself names no case


def side(cr, name=""):
    """How a fund stands against its benchmark, in rupees: a position, never an order."""
    return ("Light on " if cr > 0 else "Heavy in ") * bool(name) + (name or ("Light" if cr > 0 else "Heavy")) + f" by ₹{IN(abs(cr)):,.0f} cr"


def readings():
    """{ISIN: (case, answers for, answers against, its line)}"""
    boat = getattr(sys.modules.get("server"), "boat", None)
    for k, v in list(boat.STORE["now"].items()) if boat else ():
        if isinstance(k, tuple) and k[0] == "readings":
            return {i: (r["case"], r["yes"], r["no"], r["line"]) for i, r in v.items()}
    return {i: tuple(r) for i, r in MK.read().get("says", {}).items()}


def lean(r):
    """1: Equities rates it well. -1: mostly bad flags. 0: mixed, or not followed there."""
    if not r:
        return 0
    case, yes, no, _ = r
    return 1 if case == "buy" or case != "sell" and yes - no >= LEAN else -1 if case == "sell" or no - yes >= LEAN else 0


def beside(x, buy, bb="BB"):
    """x with what Equities says of each call. tier: 0 both halves agree, 1 Equities takes no side, 2 it says the opposite. says: the note. page: where to read why.
    buy: True where the call is to buy. bb: the column with the BB code."""
    R, ids = readings(), [MK.codes().get(b) for b in x[bb]]
    L, way = [lean(R.get(i)) for i in ids], [1 if b else -1 for b in buy]
    return x.assign(tier=pd.Series([1 if not v else 0 if v == w else 2 for v, w in zip(L, way)], index=x.index, dtype=int),
                    says=pd.Series([{1: GOOD, -1: BAD}.get(v, "No clear view" if R.get(i) else "Not followed there") for v, i in zip(L, ids)], index=x.index, dtype=object),
                    page=pd.Series([f"/equities?stock={i}" if R.get(i) else None for i in ids], index=x.index, dtype=object))


def ranked(x):
    """The biggest score first, and the calls Equities speaks against after all the others."""
    return x.assign(late=x["tier"] == 2).sort_values(["late", "score"], ascending=[True, False]).drop(columns="late")


def shown(x, n=None, by=None):
    """The calls to print: the first n (one per `by`), then those that their size alone would have put there and that only the other half's view moved down. None is dropped.
    Calls both halves agree on lead."""
    cut = lambda d: (d.drop_duplicates(by) if by else d).head(n or len(d))
    a, b = cut(ranked(x)), cut(x.sort_values("score", ascending=False))
    return pd.concat([a, b[~b.index.isin(a.index)]]).sort_values(["tier", "score"], ascending=[True, False])


def note(bb, rating):
    """(the note, the link) for one stock and its rating when the two halves point opposite ways, else None."""
    i = MK.codes().get(bb)
    v, r = lean(readings().get(i)), str(rating).upper()
    if v == -1 and r in ("BUY", "ACCUMULATE"):
        return BAD, f"/equities?stock={i}"
    return (GOOD, f"/equities?stock={i}") if v == 1 and r in ("SELL", "REDUCE") else None


def aside(says):
    """The same note as a few words after a call, when Equities may speak against it."""
    return f". {says}" if says in (BAD, GOOD) else ""
