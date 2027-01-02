"""Numbers written the Indian way, 1,39,482 and not 139,482, in sentences and in tables."""
import re

import pandas as pd
import streamlit as st


def group(s):
    """'139482.50' -> '1,39,482.50'. s: digits with an optional point."""
    whole, dot, rest = s.partition(".")
    head, last = whole[:-3], whole[-3:]
    return (re.sub(r"(?<=\d)(?=(?:\d\d)+$)", ",", head) + "," if head else "") + last + dot + rest


class IN:
    """f"{IN(x):,.0f}" is f"{x:,.0f}" with the commas where an Indian reader expects them. Any other format is left as it was."""
    __slots__ = ("x",)

    def __init__(self, x):
        self.x = x

    def __format__(self, spec):
        if "," not in spec:
            return format(self.x, spec)
        s = format(self.x, spec)
        m = re.search(r"\d[\d,]*(?:\.\d+)?", s)
        return s[:m.start()] + group(m[0].replace(",", "")) + s[m.end():] if m else s


def _cell(fmt):
    a, plus, d, b = re.fullmatch(r"(.*?)%(\+?),\.(\d)f(.*)", fmt).groups()
    b = b.replace("%%", "%")

    def show(v):
        if v is None or pd.isna(v):
            return ""
        return f"{'−' if v < 0 and round(abs(v), int(d)) else '+' if plus and v > 0 else ''}{a}{IN(abs(v)):,.{d}f}{b}"
    return show


PEOPLE = ("Manager", "Managers", "Who to call", "Who to call first")


def team(v, fits=30):
    """Ankit Pande & Sanjeev Sharma & Lokesh Garg is "Ankit Pande +2" when the whole list would be cut off."""
    names = [x for x in re.split(r"\s+&\s+", v) if x] if isinstance(v, str) else []
    return f"{names[0]} +{len(names) - 1}" if len(names) > 1 and len(v) > fits else "" if v is None or v is pd.NA or v != v else v


FIRST = 8                                                  # columns a table opens with; the rest are one press away


def phone():
    try:
        return "Mobi" in (st.context.headers.get("User-Agent") or "")
    except Exception:                                      # no visitor: a test or a script
        return False


def _lay(data, k, first=None):
    """The first column stays in view when a table slides sideways (on a phone, or with every column shown), and a wide table opens with its first eight columns and a
    switch for the rest. first: the columns to open with, when the first eight are not the ones that matter; () opens with all.
    Returns the switch to draw under the table, or None. Nothing is ever taken out of the data."""
    d = getattr(data, "data", data)                        # a styled table carries its figures in .data
    if not isinstance(d, pd.DataFrame) or not d.columns.is_unique or k.get("column_order") is not None:
        return None
    cfg = dict(k.get("column_config") or {})
    shown = [c for c in d.columns if c not in cfg or cfg[c] is not None]
    sw = f"{k.get('key')}_all"
    if k.get("hide_index") and len(shown) > 4 and (st.session_state.get(sw) or phone()) and all(isinstance(c, str) for c in shown):
        c, v = shown[0], cfg.get(shown[0])
        if v is None or isinstance(v, dict) and v.get("pinned") is None:
            k["column_config"] = {**cfg, c: {**(v or {}), "pinned": True}}
    if first == () or not k.get("key") or len(shown) <= FIRST + 1:        # hiding a single column would save nothing
        return None
    open_ = [c for c in first or shown[:FIRST] if c in shown]
    if not st.session_state.get(sw):
        k["column_order"] = open_
    return sw, f"Show all {len(shown)} columns", "Also: " + ", ".join(str(c) for c in shown if c not in open_)


def dataframe(data, first=None, **k):
    """st.dataframe, laid out by _lay, with every column whose format asks for commas (₹%,.0f cr) shown the Indian way. Sorting still goes by the number."""
    more = _lay(data, k, first)
    if isinstance(k.get("height"), int) and k["height"] >= 36 + 33 * len(getattr(data, "data", data)):      # every row fits: the table ends where its rows do, with no empty one under them
        k["height"] = "content"
    cfg, fns = dict(k.get("column_config") or {}), {}
    if isinstance(data, pd.DataFrame) and data.columns.is_unique and data.index.is_unique:
        for c, v in cfg.items():
            t = (v or {}).get("type_config") or {} if isinstance(v, dict) else {}
            if c in data and re.fullmatch(r".*?%\+?,\.\df.*", str(t.get("format") or "")) and pd.api.types.is_numeric_dtype(data[c]):
                fns[c] = _cell(t["format"])
                cfg[c] = {**v, "type_config": {**t, "format": None}}
        # only where the whole list stays one press away: the row opens the fund, or the switch for every column is there and not yet on
        if (more or k.get("on_select")) and data.size < 200_000 and not (more and st.session_state.get(more[0])):
            fns.update({c: team for c in PEOPLE if c in data})
    if fns:
        k["column_config"], data = cfg, data.style.format(fns)
    out = st.dataframe(data, **k)
    if more:
        st.toggle(more[1], key=more[0], help=more[2])
    return out
