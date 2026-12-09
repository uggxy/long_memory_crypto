"""VaR backtests (Kupiec, Christoffersen), ES check, scoring losses and Diebold-Mariano."""
from __future__ import annotations
import numpy as np, pandas as pd
from scipy import stats
from scipy.special import xlogy


def hits(r, var):  # 1 if the return breaches the VaR
    return (np.asarray(r) < np.asarray(var)).astype(int)


def kupiec_uc(h, p):
    """Unconditional coverage LR test (Kupiec 1995)."""
    h = np.asarray(h); T, x = len(h), h.sum()
    ll0 = xlogy(T - x, 1 - p) + xlogy(x, p)
    pi = x / T
    ll1 = xlogy(T - x, 1 - pi) + xlogy(x, pi)
    lr = -2 * (ll0 - ll1)
    return lr, 1 - stats.chi2.cdf(lr, 1)


def christoffersen_ind(h):
    """Independence LR test on first-order Markov hit sequence (Christoffersen 1998)."""
    h = np.asarray(h); a, b = h[:-1], h[1:]
    n00 = ((a == 0) & (b == 0)).sum(); n01 = ((a == 0) & (b == 1)).sum()
    n10 = ((a == 1) & (b == 0)).sum(); n11 = ((a == 1) & (b == 1)).sum()
    p01 = n01 / max(n00 + n01, 1); p11 = n11 / max(n10 + n11, 1); p = (n01 + n11) / max(len(a), 1)
    ll0 = xlogy(n00 + n10, 1 - p) + xlogy(n01 + n11, p)
    ll1 = xlogy(n00, 1 - p01) + xlogy(n01, p01) + xlogy(n10, 1 - p11) + xlogy(n11, p11)
    lr = -2 * (ll0 - ll1)
    return lr, 1 - stats.chi2.cdf(lr, 1)


def christoffersen_cc(h, p):
    lr = kupiec_uc(h, p)[0] + christoffersen_ind(h)[0]
    return lr, 1 - stats.chi2.cdf(lr, 2)


def pinball(r, var, alpha):
    """Quantile (tick) loss; lower is better."""
    r, var = np.asarray(r), np.asarray(var)
    return ((r < var) - alpha) * (var - r)


def fz0(r, var, es, alpha):
    """Fissler-Ziegel FZ0 joint (VaR, ES) loss, Patton-Ziegel-Chen (2019). Needs var<0 and es<0."""
    r, var, es = map(np.asarray, (r, var, es))
    return -(1 / (alpha * es)) * (r <= var) * (var - r) + var / es + np.log(-es) - 1


def es_exceedance_test(r, var, es, sigma):
    """McNeil-Frey (2000): on VaR breaches, (r - ES)/sigma should have mean zero. One-sided t-test
    for mean < 0 (i.e. ES too small in magnitude). Returns (n_breaches, mean, p-value)."""
    r, var, es, sigma = map(np.asarray, (r, var, es, sigma)); m = r < var
    if m.sum() < 5: return int(m.sum()), np.nan, np.nan
    d = (r[m] - es[m]) / sigma[m]
    t = stats.ttest_1samp(d, 0.0, alternative="less")
    return int(m.sum()), d.mean(), t.pvalue


def dm_test(l1, l2):
    """Diebold-Mariano (1995) for one-step losses; Newey-West HAC with T^(1/3) lags. H1: model 1 has
    lower loss than model 2 (negative statistic favours model 1). Returns (stat, two-sided p)."""
    d = np.asarray(l1) - np.asarray(l2); T = len(d); L = int(T ** (1 / 3)); dc = d - d.mean()
    v = dc @ dc / T
    for k in range(1, L + 1):
        v += 2 * (1 - k / (L + 1)) * (dc[k:] @ dc[:-k] / T)
    stat = d.mean() / np.sqrt(v / T)
    return stat, 2 * (1 - stats.norm.cdf(abs(stat)))


def summarize(r: pd.Series, f: pd.DataFrame, alphas, tails) -> pd.DataFrame:
    """One row per (alpha, tail) for a single asset/model forecast frame."""
    ok = f["sigma"].notna(); rows = []
    rr = (f["ret_h"] if "ret_h" in f.columns else r.reindex(f.index))[ok]; ff = f[ok]
    for a in alphas:
        for tl in tails:
            v, e = ff[f"VaR_{a}_{tl}"].values, ff[f"ES_{a}_{tl}"].values
            h = hits(rr.values, v); uc = kupiec_uc(h, a); ind = christoffersen_ind(h); cc = christoffersen_cc(h, a)
            nb, mexc, pes = es_exceedance_test(rr.values, v, e, ff["sigma"].values)
            rows.append(dict(alpha=a, tail=tl, T=len(h), hit_rate=h.mean(), expected=a,
                             kupiec_p=uc[1], ind_p=ind[1], cc_p=cc[1],
                             pinball=pinball(rr.values, v, a).mean(), fz0=fz0(rr.values, v, e, a).mean(),
                             es_breaches=nb, es_resid_mean=mexc, es_test_p=pes))
    return pd.DataFrame(rows)


# ---------------- bootstrap tools ----------------
def _block_idx(T, B, block, rng):
    nb = int(np.ceil(T / block)); starts = rng.integers(0, T, (B, nb))
    return ((starts[:, :, None] + np.arange(block)[None, None, :]) % T).reshape(B, -1)[:, :T]   # circular blocks


def mcs(L: pd.DataFrame, alpha=0.10, B=1000, block=None, seed=0):
    """Model Confidence Set (Hansen, Lunde & Nason 2011), T_max statistic, circular block bootstrap.
    L: T x m frame of losses (lower = better). Returns (MCS p-values per model, list of models in the {1-alpha} set)."""
    rng = np.random.default_rng(seed); L = L.dropna(); T = len(L); block = block or max(2, int(round(T ** (1 / 3))))
    idx = _block_idx(T, B, block, rng); keep = list(L.columns); pv, pmax = {}, 0.0
    while True:
        X = L[keep].values; k = len(keep)
        if k == 1: pv[keep[0]] = 1.0; break          # the last survivor always has MCS p-value 1 (Hansen-Lunde-Nason): the set is never empty
        dbar = X.mean(0) - X.mean()
        bm = np.vstack([X[idx[i:i + 200]].mean(1) for i in range(0, B, 200)]); db = bm - bm.mean(1, keepdims=True)
        sd = np.sqrt(((db - dbar) ** 2).mean(0)) + 1e-12
        tmax = (dbar / sd).max(); p = (((db - dbar) / sd).max(1) >= tmax).mean(); pmax = max(pmax, p)
        if pmax >= alpha:
            for m in keep: pv[m] = pmax
            break
        worst = keep[int(np.argmax(dbar / sd))]; pv[worst] = pmax; keep.remove(worst)
    return pv, [m for m, p in pv.items() if p >= alpha]


def sharpe_diff_bootstrap(r1, r2, ann=365, B=2000, block=10, seed=0):
    """Annualised Sharpe(r1) - Sharpe(r2) with a circular block-bootstrap 95% CI and two-sided p-value
    (paired resampling, so cross-correlation of the two return series is preserved)."""
    a, b = np.asarray(r1), np.asarray(r2); n = min(len(a), len(b)); a, b = a[-n:], b[-n:]
    sh = lambda x: x.mean(-1) / x.std(-1) * np.sqrt(ann)
    d = sh(a) - sh(b); idx = _block_idx(n, B, block, np.random.default_rng(seed))
    db = sh(a[idx]) - sh(b[idx]); lo, hi = np.percentile(db, [2.5, 97.5])
    return d, lo, hi, float((np.abs(db - d) >= abs(d)).mean())


def vol_diff_bootstrap(r1, r2, B=1000, block=None, seed=0):
    """Log ratio of realised volatility, 0.5*log(mean(r1^2)/mean(r2^2)) (negative = r1 less volatile), with a paired
    circular block-bootstrap 95% percentile CI and a two-sided p-value from the recentred bootstrap distribution.
    Cross-check on the Diebold-Mariano test on squared returns; the two give the same inference in the power study
    (the 17-24% rejections at d=0 for FIGARCH vs GARCH come from the constant-variance DGP at d=0, not from the test). Default block = max(10, 2*round(T^(1/3))), fixed in advance.
    Returns (stat, lo, hi, p)."""
    a, b = np.asarray(r1, float), np.asarray(r2, float); n = min(len(a), len(b)); a, b = a[-n:], b[-n:]
    block = block or max(10, 2 * int(round(n ** (1 / 3))))
    s = lambda x, y: 0.5 * np.log((x ** 2).mean(-1) / (y ** 2).mean(-1))
    d = float(s(a, b)); idx = _block_idx(n, B, block, np.random.default_rng(seed))
    db = s(a[idx], b[idx]); lo, hi = np.percentile(db, [2.5, 97.5])
    return d, float(lo), float(hi), float((np.abs(db - d) >= abs(d)).mean())
