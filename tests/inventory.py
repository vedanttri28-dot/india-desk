"""Every page of Sales with its section titles, tables, columns, tabs, charts and controls.
    python tests/inventory.py out.json [folder of the app] [part/parts]     before and after a change
    python tests/inventory.py --compare before.json after.json              prints what is missing afterwards"""
import collections
import json
import re
import sys
import time
from pathlib import Path

VIEWS = ("houses", "call", "street", "ask", "managers", "navs", "results", "changes", "history", "markets", "impact", "desk", "log")
PAGES = ("command", "callsheet", "explore", "xray", "deepdive", "valuation", "compare", "news", "data")          # app.SLUG
HOUSES = ("icici", "sbi", "hdfc")
WAITING = re.compile(r"(Reading|Loading|Fetching)[^<]{0,80}…")
strip = lambda h: re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", h)).strip()


def look(root, q):
    from streamlit.testing.v1 import AppTest
    app = f"import sys\nsys.path.insert(0, r'{root}')\nimport together; together.join()\nimport runpy; runpy.run_path(r'{root}/sales/app.py', run_name='__main__')\n"
    t = AppTest.from_string(app, default_timeout=100)
    for k, v in q.items():
        t.query_params[k] = v
    for n in range(4):                                     # some pages read a source in the background and fill in on a later run
        t.run()
        all_ = list(walk(t._tree))
        html = " ".join(str(getattr(x, "value", "") if x.type == "markdown" else x.proto.body) for x in all_ if x.type in ("markdown", "html"))
        if not WAITING.search(html) or n == 3:
            break
        time.sleep(6)
    html = re.sub(r"<style.*?</style>|<script.*?</script>", "", html, flags=re.S)
    frames = [x.value for x in all_ if x.type in ("arrow_data_frame", "dataframe")]
    return {"errors": [str(e.value)[:200] for e in t.exception], "waiting": bool(WAITING.search(html)),
            "tables": [list(map(str, f.columns)) for f in frames], "rows": [len(f) for f in frames],
            "html_tables": [[strip(c) for c in re.findall(r"<th[^>]*>(.*?)</th>", h, re.S)] for h in re.findall(r"<table.*?</table>", html, re.S)],
            "titles": [strip(x) for x in re.findall(r"<h[1-4][^>]*>.*?</h[1-4]>", html, re.S)],
            "parts": [f"{x.type}: {getattr(x, 'label', '')}" for x in all_ if x.type in ("tab", "expander", "expandable")],
            "charts": sum(x.type == "plotly_chart" for x in all_),
            "controls": sorted(f"{x.type}: {x.label}" for x in all_ if x.type in ("selectbox", "multiselect", "button", "button_group", "text_input", "radio", "toggle", "checkbox", "slider"))}


def walk(b):
    for c in b.children.values():
        yield c
        if hasattr(c, "children"):
            yield from walk(c)


def compare(a, b):
    a, b = (json.loads(Path(p).read_text(encoding="utf-8")) for p in (a, b))
    lost = 0
    for page, x in a.items():
        y = b.get(page) or {}
        flat = lambda z: {"column": collections.Counter(c for k in ("tables", "html_tables") for t in z.get(k, []) for c in t), "title": collections.Counter(z.get("titles", [])),
                          "part": collections.Counter(z.get("parts", [])), "control": collections.Counter(z.get("controls", [])), "chart": collections.Counter({"charts": z.get("charts", 0)}),
                          "table": collections.Counter({"tables": len(z.get("tables", [])) + len(z.get("html_tables", []))})}
        fa, fb = flat(x), flat(y)
        for k in fa:
            gone, new = fa[k] - fb[k], fb[k] - fa[k]
            if gone or new:
                lost += sum(gone.values())
                print(f"{page} | {k} | gone {dict(gone)} | new {dict(new)}")
    print("nothing gone" if not lost else f"{lost} things gone or renamed: check each line above", "|", len(a), "pages")


if __name__ == "__main__":
    if sys.argv[1] == "--compare":
        compare(*sys.argv[2:4])
        sys.exit()
    root = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent).resolve()
    sys.path.insert(0, str(root))
    k, n = map(int, (sys.argv[3] if len(sys.argv) > 3 else "0/1").split("/"))
    todo = [(v, {"provider": "home", "view": v}) for v in VIEWS] + [(f"{h} | {p}", {"provider": h, "page": p}) for h in HOUSES for p in PAGES]
    if len(sys.argv) > 4:                                  # only the pages whose name holds this text
        todo = [x for x in todo if sys.argv[4] in x[0]]
    out = {}
    for name, q in todo[k::n]:
        try:
            out[name] = look(root, q)
        except Exception as e:
            out[name] = {"errors": [repr(e)[:200]]}
        o = out[name]
        print(name, "| tables", o.get("rows"), "html", len(o.get("html_tables", [])), "titles", len(o.get("titles", [])), "charts", o.get("charts"), "waiting" if o.get("waiting") else "", o["errors"], flush=True)
        Path(sys.argv[1]).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
