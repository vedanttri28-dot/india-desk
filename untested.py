"""The label on every call section while the track record is young. The record began on record_from and its first results came due on record_results (desk_config.json);
until three months of results are in, no list of names on either half may look proven."""
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

CFG = json.loads((Path(__file__).resolve().parent / "desk_config.json").read_text(encoding="utf-8"))
FROM, FIRST = date.fromisoformat(CFG["record_from"]), date.fromisoformat(CFG["record_results"])
LABEL = f"Untested: track record starts {FROM.day} {FROM:%b %Y}"           # the pages of Equities carry these very words; equities/wording.py takes them out when they no longer hold


def until():
    """The day three months of results are in."""
    m = FIRST.month - 1 + CFG["record_months"]
    return date(FIRST.year + m // 12, m % 12 + 1, min(FIRST.day, 28))


def label(today=None):
    return LABEL if (today or datetime.now(timezone(timedelta(hours=5, minutes=30))).date()) < until() else ""


def html():
    """The label as a small tag for the pages of Sales; nothing once the record is old enough."""
    return f'<p class="unt" style="display:inline-block;margin:0 0 .5rem;padding:.15rem .55rem;border:1px solid rgba(128,138,150,.45);border-radius:6px;font-size:.8rem;line-height:1.4">{label()}</p>' if label() else ""
