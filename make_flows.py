"""Writes flows.json, what the front page draws: which fund house bought or sold which stock between its last two published portfolios, in rupees crore.
Run by .github/workflows/refresh.yml after the two dashboards are copied, so the front page never has to load the books itself. Holdings are public; no rating goes in."""
import json
import os

import together

SMALL = 5                                                          # crore: a smaller trade cannot be seen in the picture


def outside():
    """What the equity funds of the mutual fund houses keep outside Indian shares: cash, bonds, foreign shares, futures margin. One free finding, shown before the username."""
    import pandas as pd
    import landing
    import provider_ctx as PC
    L = []
    for h, p in PC.PROVIDERS.items():
        if p.get("kind", "AMC") == "AMC" and os.path.exists(f"data/{h}/fund_factsheet.csv"):
            L.append(landing.equity_funds(h).assign(h=p.get("short") or p["name"]))      # the same list as the fund size on the house's card
    d = pd.concat(L).dropna(subset=["AUM_mn", "Equity_pct"])
    d = d[(d["m"] == d["m"].max()) & (d["Classification"] == "Equity")]
    d = d.assign(cr=d["AUM_mn"] / 10, out=d["AUM_mn"] / 10 * (100 - d["Equity_pct"]).clip(0, 100) / 100)
    g = d.groupby("h")[["out", "cr"]].sum().sort_values("out", ascending=False)
    return {"month": d["m"].max().strftime("%b %Y"), "funds": len(d), "houses": len(g), "cr": round(d["cr"].sum()), "out": round(d["out"].sum()), "top": [[h, round(r.out), round(100 * r.out / r.cr, 1), round(r.cr)] for h, r in g.head(5).iterrows()]}


def make():
    import pandas as pd
    import provider_ctx as PC
    import season as S
    import who as W
    d = W.books()
    assert not {PC.PROVIDERS[h].get("kind") for h in d["house"].unique()} & {"PMS", "AIF"}, "private holdings must not be published"
    u = pd.read_csv("assets/universe.csv", usecols=["symbol", "isin"]).drop_duplicates("symbol").set_index("symbol")["isin"]
    isin = {c: u[s] for c, s in S.symbols().items() if s in u.index}
    g = d.dropna(subset=["trade_cr"]).groupby(["house", "Company"])["trade_cr"].sum().reset_index()
    held = d.groupby("Company")["held_cr"].sum()
    stocks = [c for c in held.sort_values(ascending=False).index if c in isin and held[c] > SMALL]
    houses = list(d.groupby("house")["held_cr"].sum().sort_values(ascending=False).index)
    s_at, h_at = {c: i for i, c in enumerate(stocks)}, {h: i for i, h in enumerate(houses)}
    full = {k: {n: [round(x[x > 0].sum()), round(-x[x < 0].sum()), int((x >= .5).sum()), int((x <= -.5).sum()), round(x.sum())] for n, x in g.groupby(k)["trade_cr"]} for k in ("Company", "house")}      # everything, small trades too: the same sums as What changed
    moved = round(g["trade_cr"].abs().sum())
    g = g[g["Company"].isin(s_at) & (g["trade_cr"].abs() >= SMALL)]

    def name(h):
        p = PC.PROVIDERS[h]
        n = p.get("short") or p["name"]
        return n if p.get("kind") != "Life insurer" or "life" in n.lower() else n + " Life"
    x = d.dropna(subset=["Since"])
    first = x[(pd.PeriodIndex(x["Month"], freq="M") - 1).strftime("%Y-%m") != x["Since"]].groupby("house")["Since"].min()      # a month was not published: these trades cover longer
    return {"month": d.groupby("house")["Month"].max().mode()[0],
            "houses": [[h, name(h), first.get(h, "")] for h in houses],
            "outside": outside(),
            "stocks": [[isin[c], W.short(c), c] for c in stocks],
            "sums": [[full["house"].get(h, [0] * 5) for h in houses], [full["Company"].get(c, [0] * 5) for c in stocks]], "moved": moved,      # bought, sold, how many bought, how many sold, net
            "trades": [[h_at[r.house], s_at[r.Company], round(r.trade_cr)] for r in g.itertuples()]}


if __name__ == "__main__":
    together.join()
    os.chdir(together.SALES)
    out = make()
    assert len(out["houses"]) > 20 and len(out["trades"]) > 500, "too little to draw: the old picture stays"
    (together.HERE / "flows.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(out["month"], len(out["houses"]), "houses", len(out["stocks"]), "stocks", len(out["trades"]), "trades")
