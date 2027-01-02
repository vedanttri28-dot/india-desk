"""Whether the research side speaks in buys and sells. With calls_enabled false in config/calls.json (the default) the same six questions are shown as flags to look at:
the page's files and every answer pass through neutral(). Nothing is worked out differently and nothing is removed; set it to true and the old words are back."""
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
import untested  # noqa: E402
SAY = {
    "Buy, wait or sell?": "Flags to look at", "Buy, wait or sell": "Flags to look at", "whether the case is to buy, wait or sell": "which flags to look at",
    "the case to buy, wait or sell": "the flags to look at", "behind buy, wait or sell": "behind the flags", "a buy, wait or sell": "a flags", "buy, wait or sell": "flags to look at",
    "Case to buy": "Mostly good flags", "Case to sell": "Mostly bad flags", 'wait: ["Wait"': 'wait: ["Mixed flags"', '["wait", "Wait"': '["wait", "Mixed flags"', 'wait: "Wait"': 'wait: "Mixed flags"',
    '["Wait", "Everything else': '["Mixed flags", "Everything else', "<h2>Wait: what stands in the way of each</h2>": "<h2>Mixed flags: what stands out on each</h2>",
    "There is a case to buy these": "Mostly good flags on these", "There is a case to sell these": "Mostly bad flags on these", "There is a case to buy more of these": "Mostly good flags, and you own less than the benchmark",
    "There is a case to buy ": "Mostly good flags on ", "The case has turned against ": "Mostly bad flags on ", "Nothing you hold has a case to sell today": "Nothing you hold has mostly bad flags today",
    "Nothing has a case to buy today": "Nothing has mostly good flags today", "has a case to buy that you": "has mostly good flags that you",
    "What should I buy, hold back on or sell?": "Which companies have flags to look at?", "Should I buy ${S}?": "What are the good flags on ${S}?", "Should I sell ${S}?": "What are the bad flags on ${S}?",
    "Worth buying more of": "Rivals own more, good flags", "Worth cutting": "You own more, bad flags", "Look at cutting": "Look at the bad flags", "the reading is still to buy": "its flags are still mostly good",
    "The case still stands": "The flags still hold", "Check a purchase": "Check the limits for adding", "Check a buy": "Check the limits for adding", "Check a sale": "Check the limits for cutting",
    "\"a sale\" : \"a buy\"": "\"the limits for cutting\" : \"the limits for adding\"",
    "No buy candidate": "No name passes every check", "It has no buy candidate": "No name passes every check", "with no buy candidate": "with no name that passes every check", "buy candidate": "name that passes every check",
    "The six questions lean towards buying ": "The flags are mostly good on ", "Among your holdings they lean towards selling ": "Among your holdings they are mostly bad on ",
    "never put forward to buy": "never put forward", "It is better at what to sell, and not proven": "It is better at the weak names, and not proven", "Should I buy": "What are the flags on", "should i buy": "flags on",
    "Watch and avoid": "Watching and flagged",
}
HIDE = "<style>/* config/calls.json: no buy or sell links */.chk2,[data-call]{display:none!important}</style>"
RX = re.compile("|".join(re.escape(k) for k in sorted(SAY, key=len, reverse=True)))


def enabled():
    return bool(json.loads((HERE / "config/calls.json").read_text(encoding="utf-8")).get("calls_enabled"))


def neutral(text):
    t = RX.sub(lambda m: SAY[m[0]], text)
    return t if untested.label() else t.replace(untested.LABEL, "")


def answer(b):
    """The JSON of one answer. Quotes in the map are only for the page's own code, so a key is never touched."""
    return b if enabled() else neutral(b.decode("utf-8")).replace('"Wait"', '"Mixed flags"').encode("utf-8")


def site():
    """The folder the page is served from: web/ itself, or a copy of it in neutral words."""
    web = HERE / "web"
    if enabled():
        return web
    out = Path(tempfile.gettempdir()) / "fund_desk_site"
    shutil.copytree(web, out, dirs_exist_ok=True)
    for p in [out / "index.html", out / "bridge.js", *(out / "assets").glob("*.js")]:
        t = neutral(p.read_text(encoding="utf-8"))
        if p.name == "index.html":
            t = t.replace("</head>", HIDE + "</head>", 1).replace('x-text="r.w ? \'Sell?\' : \'Buy?\'"', 'x-text="\'Check\'" data-call', 1).replace(
                "Buy?</button>", "Check adding</button>").replace("Sell?</button>", "Check cutting</button>")
        p.write_text(t, encoding="utf-8", newline="\n")
    return out


if __name__ == "__main__":
    s = site()
    left = [(p.name, m[0]) for p in s.rglob("*") if p.suffix in (".html", ".js") and "vendor" not in p.parts for m in re.finditer(r"Buy\?|Sell\?|[Cc]ase to (?:buy|sell)|[Bb]uy, wait|Should I (?:buy|sell)|Worth (?:buying|cutting)", p.read_text(encoding="utf-8"))]
    assert not left, left
    assert answer(b'{"case": "buy", "t": "Case to buy"}') == b'{"case": "buy", "t": "Mostly good flags"}'
    print("no buy or sell verdict left in", s)
