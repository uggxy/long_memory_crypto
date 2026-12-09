"""Sanity checks for the weight rules."""
import numpy as np, portfolio as pf
rng = np.random.default_rng(0)
A = rng.standard_normal((4, 4)); S = (A @ A.T + 4 * np.eye(4)) * 1e-3
for rule in (pf.w_ivol, pf.w_minvar, pf.w_rp):
    for wmax in (0.5, 0.35):
        w = rule(S, wmax); assert abs(w.sum() - 1) < 1e-8 and (w >= -1e-9).all() and (w <= wmax + 1e-8).all(), (rule, w)
# uncapped risk parity => equal risk contributions; min-var no worse than EW
w = pf.w_rp(S, 1.0); rc = w * (S @ w) / (w @ S @ w); assert np.allclose(rc, 0.25, atol=1e-3), rc
assert pf.w_minvar(S, 1.0) @ S @ pf.w_minvar(S, 1.0) <= np.ones(4) @ S @ np.ones(4) / 16 + 1e-9
# diagonal covariance: min-var = inverse variance
D = np.diag([1., 2., 4., 8.]) * 1e-3; assert np.allclose(pf.w_minvar(D, 1.0), (1 / np.diag(D)) / (1 / np.diag(D)).sum(), atol=1e-4)
# min-CVaR LP: puts weight on the low-risk asset
sc = np.c_[rng.standard_normal(500) * 0.01, rng.standard_normal(500) * 0.05]; w = pf.w_mincvar(sc, 1.0); assert w[0] > 0.9, w
print("all portfolio sanity checks passed")
