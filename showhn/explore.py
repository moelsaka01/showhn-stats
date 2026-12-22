"""Development-only exploration (posts up to 23 April 2026). Informs PREREG.md; proves nothing."""
import sys

import numpy as np
import pandas as pd

from .features import DAYS, load
from .stats import compare


def main():
    d = load("dev")
    print("posts", len(d), "null-free;", d.day.min(), "to", d.day.max())
    print(d.groupby("year").agg(n=("y10", "size"), y10=("y10", "mean"), y50=("y50", "mean"), gh=("link", lambda s: (s == "github").mean()),
          none=("link", lambda s: (s == "none").mean()), ai=("ai", "mean"), os=("open_source", "mean"), chars=("chars", "median")).round(3))
    r = d[d.t >= pd.Timestamp("2025-01-01", tz="UTC").timestamp()]
    print("\nmonthly since 2025"); print(r.groupby("month")[["y10", "y50"]].agg(["size", "mean"]).round(3).iloc[:, [0, 1, 3]])
    for name, x in (("2021+", d[d.year >= 2021]), ("Apr25-Apr26", d[d.day >= "2025-04-24"])):
        print(f"\n===== {name}: n={len(x)}")
        cont = lambda a, b: (a, b)
        G = {
            "Mon 00h vs rest": (x.dow.eq(0) & x.hour.eq(0), None),
            "Sun 21h-Mon 02h vs rest": ((x.dow.eq(6) & x.hour.ge(21)) | (x.dow.eq(0) & x.hour.lt(3)), None),
            "weekend vs weekday": (x.dow >= 5, None),
            "12-17 UTC vs rest": (x.hour.between(12, 16), None),
            "04-09 UTC vs rest": (x.hour.between(4, 8), None),
            "chars<=40 vs longer": (x.chars <= 40, None),
            "chars<=30 vs longer": (x.chars <= 30, None),
            "chars>=60 vs shorter": (x.chars >= 60, None),
            "github vs website": (x.link.eq("github"), x.link.isin(["github", "website"])),
            "no link vs link": (x.link.eq("none"), None),
            "open source": (x.open_source, None),
            "AI": (x.ai, None),
            "digit": (x.digit, None),
            "'I built/made'": (x.body.str.contains(r"\bI(?:'ve| have)? (?:built|made|wrote|created)\b"), None),
            "question mark": (x.body.str.contains(r"\?"), None),
            "separator (- – : ,)": (x.body.str.contains(r" [-–—] |: "), None),
            "'free'": (x.body.str.contains(r"\bfree\b", case=False), None),
        }
        rows = []
        for k, (g, keep) in G.items():
            keep = np.ones(len(x), bool) if keep is None else keep.to_numpy()
            for y in ("y10", "y50"):
                c = compare(x[y][keep], g[keep], x.day[keep])
                rows.append([k, y, c["n1"], 100 * c["p1"], 100 * c["p0"], 100 * c["diff"], 100 * c["diff_lo"], 100 * c["diff_hi"], c["rr"], c["p"]])
        print(pd.DataFrame(rows, columns="claim y n1 p1 p0 diff lo hi rr p".split()).round(3).to_string(index=False))
        print(x.groupby(pd.cut(x.chars, [-1, 20, 30, 40, 50, 60, 70, 100]))[["y10", "y50"]].agg(["size", "mean"]).round(3).iloc[:, [0, 1, 3]])
        print(x.groupby("dow")[["y10", "y50"]].mean().round(3).set_axis(DAYS).T)
        print(x.groupby("hour")[["y10", "y50"]].mean().round(3).T.to_string())


if __name__ == "__main__":
    sys.exit(main())
