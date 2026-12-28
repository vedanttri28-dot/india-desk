"""Every page of Sales with its section titles, tables and their columns: python tests/inventory.py out.json. Run before and after a change; nothing may be missing afterwards."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
APP = f"""
import sys
sys.path.insert(0, r'{ROOT}')
import together; together.join()
import runpy; runpy.run_path(r'{ROOT}/sales/app.py', run_name='__main__')
"""
VIEWS = ("houses", "call", "ask", "managers", "navs", "results", "changes", "history", "markets", "impact", "ratings", "log")


def look(q):
    import re
    from streamlit.testing.v1 import AppTest
    t = AppTest.from_string(APP, default_timeout=100)
    for k, v in q.items():
        t.query_params[k] = v
    t.run()
    html = " ".join(str(getattr(x, "value", "") or getattr(getattr(x, "proto", None), "body", "")) for x in t.main if True) + " ".join(str(x.proto.body) for x in t.get("html"))
    return {"errors": [str(e.value)[:200] for e in t.exception], "tables": [list(map(str, d.value.columns)) for d in t.dataframe], "rows": [len(d.value) for d in t.dataframe],
            "titles": sorted(set(re.sub("<[^>]+>", "", x).strip() for x in re.findall(r"<h\d[^>]*>.*?</h\d>|<div class=\"lp-h\">.*?</div>", html, re.S))),
            "inputs": sorted(str(w.label) for k in ("selectbox", "button", "text_input", "radio", "toggle") for w in t.get(k))}


if __name__ == "__main__":
    out = {}
    for v in VIEWS:
        try:
            out[v] = look({"provider": "home", "view": v})
        except Exception as e:
            out[v] = {"errors": [repr(e)[:200]]}
        print(v, len(out[v].get("tables", [])), "tables", out[v].get("rows"), out[v]["errors"], flush=True)
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
