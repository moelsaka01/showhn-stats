"""Build site/index.html: a self-contained local page holding aggregate counts only.

No titles, URLs, IDs or usernames are written to the page.
"""
import json

import pandas as pd

from .collect import ROOT
from .confirm import OUT
from .features import AI_ANY, AI_CASED, OPEN_SOURCE, PREFIX, load
from .model import DAY

MONTHS = 24
LEN_EDGES = [30, 45, 60]           # chars after "Show HN:": <=30, 31-45, 46-60, 61+
CAP = 500                          # scores above this are pooled


def cells(d):
    k = pd.DataFrame({
        "link": d["link"], "len": sum((d["chars"] > e).astype(int) for e in LEN_EDGES),
        "ai": d["ai"].astype(int), "os": d["open_source"].astype(int),
        "time": (d["dow"] >= 5).astype(int) * 6 + d["hour"] // 4, "pts": d["points"].clip(0, CAP).astype(int)})
    out = {}
    for key, g in k.groupby(["link", "len", "ai", "os", "time"]):
        out["|".join(map(str, key))] = [[int(a), int(b)] for a, b in g["pts"].value_counts().sort_index().items()]
    return out


def claim_rows(claims):
    """One row per claim, those that held up first. Reads the stored verdicts, never recomputes them."""
    rows = []
    for cid in dict.fromkeys(c["id"] for c in claims):
        by = {c["outcome"]: c for c in claims if c["id"] == cid}
        held = [y for y in by if by[y]["verdict"] == "supported"]
        if len(held) == 2:
            result = "Held up"
        elif held:
            result = f"Held up at {held[0][1:]}+ points only"
        else:
            result = "Didn't hold up"
            if cid == "mon00":
                result += f", based on only {by['y10']['n1']} posts"
        rows.append(dict(id=cid, claim=by["y10"]["claim"], held=len(held), result=result,
                         **{y: {k: by[y][k] for k in ("p1", "p0", "diff", "diff_lo", "diff_hi")} for y in by}))
    return sorted(rows, key=lambda r: (-r["held"], -abs(r["y10"]["diff"])))


def main():
    res = json.loads(OUT.read_text())
    d = pd.concat([load("dev"), load("test")])
    d = d[d.t >= d.t.max() - MONTHS * 30.4375 * DAY]
    m = res["model"]
    data = dict(cells=cells(d), n=len(d), first=d.day.min(), last=d.day.max(), lenEdges=LEN_EDGES, cap=CAP,
                re=dict(aiCased=AI_CASED, aiAny=AI_ANY, os=OPEN_SOURCE.pattern, prefix=PREFIX.pattern),
                model={y: dict(verdict=m[y]["verdict"], skill=m[y]["brier_skill"], auc=m[y]["auc"],
                               top=m[y]["top_decile_rate"], rate=m[y]["rate"]) for y in m},
                claims=claim_rows(res["claims"]),
                testFrom=res["test_from"], testTo=res["test_to"], nTest=res["n_test"])
    html = (ROOT / "showhn" / "page_template.html").read_text(encoding="utf-8")
    out = ROOT / "site" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")).replace("</", "<\\/")), encoding="utf-8")
    print(out.relative_to(ROOT), f"{out.stat().st_size/1024:.0f} KB from {len(d)} posts")


if __name__ == "__main__":
    main()
