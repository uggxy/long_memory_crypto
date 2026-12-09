"""Sanity checks for GAS-t, MCS, breaks, GPH and break-even helpers."""
import numpy as np, pandas as pd
import models, backtests as bt, diagnostics as dg, portfolio as pf
rng = np.random.default_rng(0)
# GAS-t filter collapses to GARCH(1,1) with arch coef alpha and garch coef beta-alpha when nu is huge
e = rng.standard_normal(500) * 0.02; a, b, nu, w, v = 0.08, 0.90, 1e6, 1e-6, 4e-4
f = models._gas_filter(e, a, b, nu, w, v); g = np.empty(501); g[0] = v
for t in range(500): g[t + 1] = w + (b - a) * g[t] + a * e[t] ** 2
assert np.allclose(f, g, rtol=1e-4), np.abs(f / g - 1).max()
# GAS fit recovers a plausible persistent process on simulated GARCH-t data
n = 3000; s2 = 1.0; y = np.empty(n)
for t in range(n): y[t] = np.sqrt(s2) * rng.standard_t(6) * np.sqrt(4 / 6); s2 = 0.05 + 0.08 * y[t] ** 2 + 0.90 * s2
p = models.gas_fit(y); assert p["ok"] and 0.8 < p["beta"] < 0.999 and 3 < p["nu"] < 20, p
# MCS: a clearly worse model is eliminated, identical-quality models all survive
L = pd.DataFrame({"a": rng.standard_normal(1000) * .1 + 1.0, "b": rng.standard_normal(1000) * .1 + 1.0, "bad": rng.standard_normal(1000) * .1 + 1.3})
pv, keep = bt.mcs(L, alpha=0.10, B=400); assert "bad" not in keep and {"a", "b"} <= set(keep), (pv, keep)
# ICSS finds a planted variance break; GPH ~ 0 for white noise
x = np.r_[rng.standard_normal(800) * 1.0, rng.standard_normal(800) * 3.0]; brk = dg.icss(x); assert any(abs(b - 800) < 60 for b in brk), brk
assert abs(dg.gph(np.abs(rng.standard_normal(4000)))[0]) < 0.25
# break-even helper
assert pf.breakeven([0, 10, 20], [1, 1, 1], [0.5, 0.6, 0.7])[0] == "dominates"
lab, bps = pf.breakeven([0, 10, 20], [1.0, 0.8, 0.6], [0.8, 0.8, 0.8]); assert lab == "better below" and abs(bps - 10) < 1e-9
# rebalance schedule: first obs of each month, last period dropped
idx = pd.date_range("2021-01-01", periods=200, freq="D"); pos = pf.rebal_positions(idx, "M", 40)
assert all(idx[p].day == 1 for p in pos[1:]) and idx[pos[-1]].month < idx[-1].month
print("all model/diagnostic sanity checks passed")


# reproducibility: simulated multi-day forecasts must be identical between runs
import numpy as _np, pandas as _pd
_r = _pd.Series(_np.random.default_rng(3).standard_t(5, 900) * 0.02, index=_pd.date_range("2020-01-01", periods=900))
for _m in ("GARCH_t", "EGARCH_t"):
    _a = models.forecast_multiday(_r, _m, 5, window=500, nsim=500); _b = models.forecast_multiday(_r, _m, 5, window=500, nsim=500)
    assert _np.allclose(_a.filter(like="VaR").values, _b.filter(like="VaR").values, equal_nan=True), f"{_m} multi-day forecast not reproducible"
print("multi-day reproducibility test passed")


# MS_var reproducibility: two fits on the same window must be identical (statsmodels' random start search is seeded via rng)
_w = _np.random.default_rng(11).standard_t(5, 500) * 2.0
_m1, _m2 = models._ms_fit(_w), models._ms_fit(_w)
assert _m1["ok"] and _np.allclose(_m1["s2"], _m2["s2"]) and _np.allclose(_m1["P"], _m2["P"]), "MS_var fit not reproducible"
print("MS_var reproducibility test passed")
