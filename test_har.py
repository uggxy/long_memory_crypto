"""Tests for the HAR-RV model: accuracy on simulated data, causality (no RV from day t or later enters a forecast made for day t)."""
import numpy as np, pandas as pd, models

rng = np.random.default_rng(1); n = 1400
idx = pd.date_range("2020-01-01", periods=n, freq="D")
h = np.empty(n); h[0] = 1e-3
z = rng.standard_t(6, n) * np.sqrt(4 / 6); r = np.empty(n)
for t in range(n):
    r[t] = np.sqrt(h[t]) * z[t]
    if t + 1 < n: h[t + 1] = 2e-6 + 0.08 * r[t] ** 2 + 0.90 * h[t]
rv = pd.Series(h * np.exp(rng.normal(0, 0.25, n) - 0.03), index=idx); ret = pd.Series(r, index=idx)
rv.iloc[[100, 700, 701]] = np.nan; rv = rv.dropna()

f = models.forecast(ret, "HAR_RV", rv=rv, window=500)
ok = f["sigma"].notna(); assert ok.sum() >= n - 500 - 5, ok.sum()
assert np.corrcoef(f.loc[ok, "sigma"], np.sqrt(h)[ok.values])[0, 1] > 0.85
cover = (ret[ok] < f.loc[ok, "VaR_0.05_fhs"]).mean(); assert 0.02 < cover < 0.09, cover
assert (f.loc[ok, "ES_0.05_param"] < f.loc[ok, "VaR_0.05_param"]).all()

# causality: corrupt every RV from day D on; forecasts dated <= D must not change
D = idx[1000]; rv2 = rv.copy(); rv2[rv2.index >= D] *= 50
f2 = models.forecast(ret, "HAR_RV", rv=rv2, window=500)
a = f.loc[:D, ["sigma", "VaR_0.05_fhs", "ES_0.01_param"]]; b = f2.loc[:D, ["sigma", "VaR_0.05_fhs", "ES_0.01_param"]]
assert np.allclose(a.fillna(0), b.fillna(0)), "HAR_RV uses RV from the forecast day or later"
assert not np.allclose(f.loc[D + pd.Timedelta(days=5):, "sigma"].fillna(0), f2.loc[D + pd.Timedelta(days=5):, "sigma"].fillna(0))

m5 = models.forecast_multiday(ret, "HAR_RV", 5, window=500, rv=rv); assert m5["sigma"].notna().all() and len(m5) > 100
assert np.all(m5["ES_0.05_fhs"] <= m5["VaR_0.05_fhs"])
m5b = models.forecast_multiday(ret, "HAR_RV", 5, window=500, rv=rv2); k = m5.index < D - pd.Timedelta(days=6)
assert np.allclose(m5.loc[k, "sigma"], m5b.loc[k, "sigma"]), "multi-day HAR uses future RV"

pos = list(range(600, 1300, 50)); v = models.horizon_vol(ret, "HAR_RV", pos, window=500, horizon=21, rv=rv)
assert v.notna().all() and (v > 0).all()
v2 = models.horizon_vol(ret, "HAR_RV", [p for p in pos if idx[p] < D], window=500, horizon=21, rv=rv2)
assert np.allclose(v.loc[v2.index], v2), "horizon HAR uses future RV"
print("test_har: all tests passed")

# short-memory comparators: HAR_DW (daily + 5-day) and AR1_RV (daily only) are valid, causal, and differ from HAR_RV
for name in ("HAR_DW", "AR1_RV"):
    g = models.forecast(ret, name, rv=rv, window=500); og = g["sigma"].notna(); assert og.sum() >= n - 500 - 5, (name, og.sum())
    assert np.corrcoef(g.loc[og, "sigma"], np.sqrt(h)[og.values])[0, 1] > 0.8, name
    assert (g.loc[og, "ES_0.05_param"] < g.loc[og, "VaR_0.05_param"]).all()
    g2 = models.forecast(ret, name, rv=rv2, window=500)
    assert np.allclose(g.loc[:D, "sigma"].fillna(0), g2.loc[:D, "sigma"].fillna(0)), f"{name} uses RV from the forecast day or later"
    assert not np.allclose(g.loc[og, "sigma"], f.loc[og, "sigma"].reindex(g.index[og]).fillna(0)), f"{name} identical to HAR_RV"
for name in ("HAR_DW", "AR1_RV"):
    try: models.forecast_multiday(ret, name, 5, window=500, rv=rv); raise AssertionError("multi-day should be refused")
    except NotImplementedError: pass
print("test_har: comparator tests passed")
