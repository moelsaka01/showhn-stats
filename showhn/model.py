"""A simple success model (title, time, link type) against always guessing the base rate.

  python -m showhn.model select    # choose the variant inside development data only
"""
import json
import sys

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy.optimize import brentq
from scipy.special import expit
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .collect import BOUNDARY, ROOT
from .features import load

CHOICE = ROOT / "model_choice.json"
DAY = 86400


def frame(d):
    """Model inputs. Contains nothing that is unknown when the post is submitted."""
    return pd.DataFrame({
        "body": d["body"].to_numpy(), "link": d["link"].to_numpy(),
        "slot": (d["dow"].astype(str) + "_" + (d["hour"] // 4).astype(str)).to_numpy(),
        "hour": d["hour"].astype(str).to_numpy(),
        "chars": d["chars"].to_numpy(float), "chars2": (d["chars"].to_numpy(float) - 40) ** 2,
        "open_source": d["open_source"].to_numpy(float), "ai": d["ai"].to_numpy(float), "digit": d["digit"].to_numpy(float)})


def build(words, C):
    parts = [("cat", OneHotEncoder(handle_unknown="ignore"), ["link", "slot", "hour"]),
             ("num", StandardScaler(), ["chars", "chars2", "open_source", "ai", "digit"])]
    if words:
        parts.append(("txt", TfidfVectorizer(ngram_range=(1, 2), min_df=20, sublinear_tf=True), "body"))
    return make_pipeline(ColumnTransformer(parts), LogisticRegression(C=C, max_iter=2000))


def fit_predict(train, recent, y, target, words, C):
    """Fit on `train`, then shift the intercept so the mean prediction on `recent` posts equals
    their actual rate. Success rates have fallen for years, so without the shift a long training
    window would be punished for drift that the base-rate baseline is allowed to track."""
    m = build(words, C).fit(frame(train), train[y])
    r, rate = m.decision_function(frame(recent)), recent[y].mean()
    shift = brentq(lambda a: expit(r + a).mean() - rate, -10, 10)
    return expit(m.decision_function(frame(target)) + shift)


def brier(y, p):
    return float(np.mean((np.asarray(y) - p) ** 2))


def logloss(y, p):
    y, p = np.asarray(y), np.clip(p, 1e-6, 1 - 1e-6)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def evaluate(y, p, base, day, reps=1000, seed=0):
    """Scores with 95% intervals from resampling whole UTC days."""
    y, p = np.asarray(y, float), np.asarray(p, float)
    b = np.full_like(p, base)
    top = p >= np.quantile(p, 0.9)
    _, c = np.unique(np.asarray(day), return_inverse=True)
    G = c.max() + 1
    s = lambda v: np.bincount(c, v, minlength=G)
    ll = lambda q: -(y * np.log(q) + (1 - y) * np.log(1 - q))
    pc = np.clip(p, 1e-6, 1 - 1e-6)
    M = np.c_[s((y - p) ** 2), s((y - b) ** 2), s(ll(pc)), s(ll(b)), s(y * top), s(top.astype(float)), s(y), s(np.ones_like(y))]
    f = lambda m: np.array([1 - m[0] / m[1], 1 - m[2] / m[3], (m[4] / m[5]) / (m[6] / m[7])])
    rng = np.random.default_rng(seed)
    boots, aucs = [], []
    idx_by = np.split(np.argsort(c, kind="stable"), np.cumsum(np.bincount(c))[:-1])
    for i in range(reps):
        w = rng.integers(0, G, G)
        boots.append(f(M[w].sum(0)))
        if i < 300:
            j = np.concatenate([idx_by[k] for k in w])
            aucs.append(roc_auc_score(y[j], p[j]))
    lo, hi = np.percentile(boots, [2.5, 97.5], axis=0)
    pt = f(M.sum(0))
    r = dict(n=len(y), rate=float(y.mean()), base_guess=float(base), brier_model=brier(y, p), brier_base=brier(y, b),
             logloss_model=logloss(y, p), logloss_base=logloss(y, b),
             accuracy_model=float(np.mean((p >= .5) == y)), accuracy_base=float(np.mean((b >= .5) == y)),
             top_decile_rate=float(y[top].mean()), auc=[float(roc_auc_score(y, p)), *map(float, np.percentile(aucs, [2.5, 97.5]))])
    for i, k in enumerate(["brier_skill", "logloss_skill", "top_decile_lift"]):
        r[k] = [float(pt[i]), float(lo[i]), float(hi[i])]
    return r


def window(d, end, months):
    return d[(d.t < end) & (d.t >= end - months * 30.4375 * DAY)]


def select():
    """Validate on the last 6 months of development data, train strictly before it."""
    d = load("dev")
    cut = BOUNDARY - int(6 * 30.4375 * DAY)
    val, choice = d[d.t >= cut], {"validation_from": str(pd.Timestamp(cut, unit="s"))}
    for k in ("y10", "y50"):
        bases = {m: brier(val[k], np.full(len(val), window(d, cut, m)[k].mean())) for m in (6, 12, 24, 60)}
        bm = min(bases, key=bases.get)
        recent = window(d, cut, bm)
        grid = [(m, w, C) for m in (12, 24, 60) for w, C in ((False, 0.1), (True, 0.03), (True, 0.1), (True, 0.3))]
        ps = Parallel(n_jobs=4)(delayed(fit_predict)(window(d, cut, m), recent, k, val, w, C) for m, w, C in grid)
        rows = [dict(months=m, words=w, C=C, brier=brier(val[k], p), auc=roc_auc_score(val[k], p),
                     skill=1 - brier(val[k], p) / bases[bm]) for (m, w, C), p in zip(grid, ps)]
        t = pd.DataFrame(rows).sort_values("brier")
        print(k, "baseline briers by window", {a: round(b, 5) for a, b in bases.items()})
        print(t.round(5).to_string(index=False), "\n")
        b = t.iloc[0]
        choice[k] = dict(months=int(b.months), words=bool(b.words), C=float(b.C), baseline_months=int(bm),
                         validation_skill=round(float(b.skill), 5), validation_auc=round(float(b.auc), 4))
    CHOICE.write_text(json.dumps(choice, indent=2) + "\n")
    print(json.dumps(choice, indent=2))


if __name__ == "__main__":
    if sys.argv[1:] != ["select"]:
        sys.exit(__doc__)
    from showhn.model import select as run       # worker processes need the importable module
    run()
