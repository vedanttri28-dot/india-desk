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


def dataframe(data, **k):
    """st.dataframe, with every column whose format asks for commas (₹%,.0f cr) shown the Indian way. Sorting still goes by the number."""
    cfg, fns = dict(k.get("column_config") or {}), {}
    if isinstance(data, pd.DataFrame) and data.columns.is_unique and data.index.is_unique:
        for c, v in cfg.items():
            t = (v or {}).get("type_config") or {} if isinstance(v, dict) else {}
            if c in data and re.fullmatch(r".*?%\+?,\.\df.*", str(t.get("format") or "")) and pd.api.types.is_numeric_dtype(data[c]):
                fns[c] = _cell(t["format"])
                cfg[c] = {**v, "type_config": {**t, "format": None}}
    if fns:
        k["column_config"], data = cfg, data.style.format(fns)
    return st.dataframe(data, **k)
