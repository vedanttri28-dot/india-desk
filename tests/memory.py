"""Memory of the whole app on Linux with both dashboards open, as on Streamlit's servers: python tests/memory.py. Fails above LIMIT MB."""
import os
import re
import subprocess
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

LIMIT, U = 2300, "http://localhost:8501/"
P = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "streamlit_app.py", "--server.port", "8501"], stdout=open("app.log", "w"), stderr=subprocess.STDOUT)


def say(what):
    s = open(f"/proc/{P.pid}/status").read()
    now, peak = (int(re.search(rf"{k}:\s+(\d+)", s)[1]) // 1024 for k in ("VmRSS", "VmHWM"))
    print(f"{what:34} now {now:5} MB   peak {peak:5} MB", flush=True)
    return peak


def sign(p, name):
    p.get_by_label("Username").fill(name, timeout=60000)
    p.get_by_role("button", name="Continue").click()


try:
    for _ in range(60):
        try:
            urllib.request.urlopen(U + "_stcore/health")
            break
        except OSError:
            time.sleep(1)
    with sync_playwright() as w:
        b = w.chromium.launch()
        a, e = b.new_page(), b.new_page()
        a.goto(U), a.locator(".door[data-to=sales]").wait_for(timeout=60000), say("front page")
        e.goto(U), e.locator(".door[data-to=equities]").click(timeout=60000), sign(e, "equities")
        e.frame_locator('iframe[title*="fund_desk"]').get_by_text("Prices, news and your fund").first.wait_for(timeout=120000)
        e.wait_for_timeout(60000), say("equities open")
        a.locator(".door[data-to=sales]").click(), sign(a, "sales")
        a.get_by_text("Who do you want to reach today").wait_for(timeout=120000)
        a.wait_for_timeout(15000), say("and sales open")
        for v in ("call", "ask", "managers", "results", "changes", "history", "markets", "impact"):
            a.goto(f"{U}sales?provider=home&view={v}"), sign(a, "sales"), a.wait_for_timeout(20000), say(f"sales {v}")
            assert not a.locator('[data-testid="stException"]').count(), v
        for h in ("hdfc", "sbimf", "icici", "ppfas", "axis", "kotak"):
            a.goto(f"{U}sales?provider={h}"), sign(a, "sales"), a.wait_for_timeout(15000), say(f"sales house {h}")
        top = say("end")
        b.close()
    print(open("app.log").read()[-1500:])
    sys.exit(top > LIMIT)
finally:
    P.kill()
