"""Effect sizes, day-clustered intervals, Holm correction."""
import numpy as np
from scipy import stats as st


def compare(y, group, cluster):
    """Success-rate comparison of group==True against group==False.

    Returns the difference in rates (percentage points) and the rate ratio, each with a 95%
    interval from cluster-robust standard errors. Clusters are UTC days, because posts made on
    the same day share the same front page. Uses a t reference with (clusters - 1) df.
    """
    y, g = np.asarray(y, float), np.asarray(group, bool)
    _, c = np.unique(np.asarray(cluster), return_inverse=True)
    n1, n0 = int(g.sum()), int((~g).sum())
    if min(n1, n0) == 0:
        raise ValueError("empty group")
    p1, p0 = y[g].mean(), y[~g].mean()
    infl = np.where(g, (y - p1) / n1, -(y - p0) / n0)     # influence on the difference
    per = np.bincount(c, infl)
    G = len(per)
    adj = G / (G - 1)
    se = np.sqrt(adj * (per ** 2).sum())
    # few clusters may contain the smaller group: use their number for the df
    df = max(1, min(len(np.unique(c[g])), len(np.unique(c[~g]))) - 1)
    q = st.t.ppf(0.975, df)
    diff = p1 - p0
    out = dict(n1=n1, n0=n0, p1=p1, p0=p0, diff=diff, diff_lo=diff - q * se, diff_hi=diff + q * se,
               p=float(2 * st.t.sf(abs(diff) / se, df)) if se > 0 else 1.0)
    # Rare events in a small group: the clustered normal approximation is too optimistic, so be
    # conservative and take the larger p-value and the wider interval of the two methods.
    k1, k0, pool = y[g].sum(), y[~g].sum(), y.mean()
    out["small"] = bool(min(k1, k0, n1 * pool, n0 * pool) < 10)
    if out["small"]:
        out["p"] = max(out["p"], float(st.fisher_exact([[k1, n1 - k1], [k0, n0 - k0]])[1]))
        (l1, u1), (l0, u0) = wilson(k1, n1), wilson(k0, n0)
        out["diff_lo"] = min(out["diff_lo"], diff - np.hypot(p1 - l1, u0 - p0))      # Newcombe
        out["diff_hi"] = max(out["diff_hi"], diff + np.hypot(u1 - p1, p0 - l0))
    if p1 > 0 and p0 > 0:
        li = np.where(g, (y - p1) / (n1 * p1), -(y - p0) / (n0 * p0))
        sl = np.sqrt(adj * (np.bincount(c, li) ** 2).sum())
        r = p1 / p0
        out.update(rr=r, rr_lo=r * np.exp(-q * sl), rr_hi=r * np.exp(q * sl))
    else:
        out.update(rr=p1 / p0 if p0 else np.nan, rr_lo=np.nan, rr_hi=np.nan)
    return out


def holm(p):
    """Holm step-down adjusted p-values."""
    p = np.asarray(p, float)
    order, m = np.argsort(p), len(p)
    adj = np.maximum.accumulate(np.minimum(1, (m - np.arange(m)) * p[order]))
    out = np.empty(m)
    out[order] = adj
    return out


def wilson(k, n, conf=0.95):
    if n == 0:
        return (0.0, 1.0)
    z = st.norm.ppf(0.5 + conf / 2)
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def adjusted(y, X, cluster):
    """Linear probability model with an intercept: coefficients and 95% day-clustered intervals."""
    y, X = np.asarray(y, float), np.asarray(X, float)
    X = np.c_[np.ones(len(y)), X]
    inv = np.linalg.pinv(X.T @ X)
    b = inv @ X.T @ y
    _, c = np.unique(np.asarray(cluster), return_inverse=True)
    score = X * (y - X @ b)[:, None]
    S = np.stack([np.bincount(c, score[:, j]) for j in range(X.shape[1])], 1)
    G = len(S)
    se = np.sqrt(np.diag(inv @ (S.T @ S) @ inv) * G / (G - 1))
    q = st.t.ppf(0.975, G - 1)
    return np.c_[b, b - q * se, b + q * se][1:]
