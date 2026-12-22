"""The single confirmatory test on posts after 23 April 2026. Runs once.

Refuses to run if the preregistered files changed since the tag, or if results already exist.
"""
import datetime as dt
import json
import subprocess
import sys

import numpy as np
import pandas as pd

from .claims import CLAIMS, THRESHOLDS
from .collect import BOUNDARY, PREREG_TAG, ROOT
from .features import load
from .model import CHOICE, brier, evaluate, fit_predict, window
from .stats import adjusted, compare, holm

OUT = ROOT / "results" / "test_results.json"
LOCKED = ["PREREG.md", "model_choice.json", "requirements.txt"] + [
    f"showhn/{m}.py" for m in ("claims", "features", "stats", "model", "confirm", "collect")]


def run_claims(d):
    rows = []
    for c in CLAIMS:
        g, keep = c["group"](d), c["among"](d)
        for y in THRESHOLDS:
            r = compare(d[y][keep], g[keep], d["day"][keep])
            rows.append(dict(id=c["id"], claim=c["text"], expected=c["expected"], outcome=y, **r))
    adj = holm([r["p"] for r in rows])
    for r, a in zip(rows, adj):
        sign = 1 if r["expected"] == "higher" else -1
        r["p_holm"] = float(a)
        r["verdict"] = ("supported" if sign * r["diff"] > 0 else "contradicted") if a < 0.05 else "not supported"
    return rows


def run_adjusted(d):
    """Secondary: all claims in one regression with calendar month. Never changes a verdict."""
    X = np.column_stack([c["group"](d) for c in CLAIMS] + [d["month"] == m for m in sorted(d["month"].unique())[1:]])
    out = []
    for y in THRESHOLDS:
        for c, (b, lo, hi) in zip(CLAIMS, adjusted(d[y], X, d["day"])):
            out.append(dict(id=c["id"], outcome=y, diff=b, diff_lo=lo, diff_hi=hi))
    return out


def run_model(dev, test):
    choice, out = json.loads(CHOICE.read_text()), {}
    for y in THRESHOLDS:
        c = choice[y]
        tr, recent = window(dev, BOUNDARY, c["months"]), window(dev, BOUNDARY, c["baseline_months"])
        p, base = fit_predict(tr, recent, y, test, c["words"], c["C"]), recent[y].mean()
        r = evaluate(test[y], p, base, test["day"])
        # a baseline told the true later rate: isolates ranking value from drift in the base rate
        r["brier_oracle_base"] = brier(test[y], np.full(len(test), test[y].mean()))
        q = pd.qcut(pd.Series(p), 10, duplicates="drop")
        cal = pd.DataFrame({"p": p, "y": test[y].to_numpy()}).groupby(q, observed=True).agg(
            n=("y", "size"), predicted=("p", "mean"), actual=("y", "mean"))
        r["calibration"] = cal.reset_index(drop=True).to_dict("records")
        r["n_train"] = len(tr)
        s = r["brier_skill"]
        r["verdict"] = "barely helps" if s[0] < 0.02 or s[1] <= 0 else "helps"
        out[y] = r
    return out


def main():
    if subprocess.run(["git", "diff", "--quiet", PREREG_TAG, "--", *LOCKED], cwd=ROOT).returncode:
        sys.exit("Refusing: preregistered files differ from the tag.")
    if OUT.exists():
        sys.exit("Refusing: the test has already been run once.")
    dev, test = load("dev"), load("test")
    res = dict(run_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               tag_commit=subprocess.run(["git", "rev-list", "-1", PREREG_TAG], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
               test_from=test.day.min(), test_to=test.day.max(), n_test=len(test), n_days=int(test.day.nunique()),
               rates={y: float(test[y].mean()) for y in THRESHOLDS},
               claims=run_claims(test), adjusted=run_adjusted(test),
               dev_claims=run_claims(window(dev, BOUNDARY, 12)), model=run_model(dev, test))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, default=float) + "\n")
    t = pd.DataFrame(res["claims"])
    for c in ("p1", "p0", "diff", "diff_lo", "diff_hi"):
        t[c] *= 100
    print({k: v for k, v in res.items() if k not in ("claims", "model", "adjusted", "dev_claims")})
    print(t[["id", "outcome", "n1", "n0", "p1", "p0", "diff", "diff_lo", "diff_hi", "rr", "p_holm", "verdict"]].round(3).to_string(index=False))
    print(json.dumps(res["model"], indent=1, default=float))


if __name__ == "__main__":
    main()
