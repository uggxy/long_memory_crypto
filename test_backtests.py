"""Sanity checks: tests should not reject a correctly specified VaR and should reject a wrong one."""
import numpy as np, pandas as pd
import backtests as bt, models

rng = np.random.default_rng(1)
T, p = 2000, 0.05
h = (rng.random(T) < p).astype(int)
assert bt.kupiec_uc(h, p)[1] > 0.01 and bt.christoffersen_ind(h)[1] > 0.01
assert bt.kupiec_uc((rng.random(T) < 0.10).astype(int), p)[1] < 0.01          # wrong coverage
clustered = np.repeat((rng.random(T // 10) < p).astype(int), 10)                # clustered hits
assert bt.christoffersen_ind(clustered)[1] < 0.01

# FZ0 and pinball are minimised by the true VaR/ES of a N(0,1)
from scipy import stats
y = rng.standard_normal(200_000); a = 0.05
q, es = models.q_es_param(a, None)
base = bt.fz0(y, q, es, a).mean()
assert all(bt.fz0(y, q * k, es * k, a).mean() >= base - 1e-4 for k in (0.7, 0.85, 1.2, 1.5))
assert all(bt.pinball(y, q * k, a).mean() >= bt.pinball(y, q, a).mean() - 1e-5 for k in (0.7, 1.3))
# analytic t ES against Monte Carlo
nu = 5; z = stats.t.rvs(nu, size=2_000_000, random_state=2) * np.sqrt((nu - 2) / nu)
qq, ee = models.q_es_param(0.01, nu)
assert abs(np.quantile(z, 0.01) - qq) < 0.02 and abs(z[z <= qq].mean() - ee) < 0.03
# vol_diff_bootstrap: identical series -> stat 0; a series scaled by 1.3 is detected, sign convention (negative = first less volatile)
_r = np.random.default_rng(5).standard_normal(1500) * 0.02
_d, _lo, _hi, _p = bt.vol_diff_bootstrap(_r, _r); assert abs(_d) < 1e-12 and _p == 1.0, (_d, _p)
_d, _lo, _hi, _p = bt.vol_diff_bootstrap(_r, 1.3 * _r); assert _d < 0 and _hi < 0 and _p < 0.05, (_d, _lo, _hi, _p)
print("all backtest sanity checks passed")


# MCS: the set can never be empty (last survivor has p = 1), even when every other model is eliminated
_rng = np.random.default_rng(5); _T = 400
_L = pd.DataFrame({"good": _rng.normal(0, 1, _T), "bad1": _rng.normal(1.5, 1, _T), "bad2": _rng.normal(2.0, 1, _T)})
_pv, _set = bt.mcs(_L, alpha=0.10, B=300)
assert _set == ["good"] and _pv["good"] == 1.0, (_pv, _set)
print("MCS non-empty-set test passed")
