"""Checks for hygarch.py: nesting (hy=1 -> FIGARCH weights, hy=0 -> GARCH(1,1)), and that forecast_logged reproduces the saved
500-day FIGARCH_t / GARCH_t forecasts exactly (so the supplementary runs use the same procedure as the main runs)."""
import numpy as np, pandas as pd
from arch.univariate.recursions_python import figarch_weights_python
import config, data, models, hygarch as H
phi, d, beta = 0.2, 0.4, 0.3
assert np.allclose(H.hy_weights(phi, d, beta, 1.0), figarch_weights_python(np.array([phi, d, beta]), 1, 1, 1000)), "hy=1 != FIGARCH"
lam0 = H.hy_weights(phi, d, beta, 0.0); k = np.arange(1, 1001)
assert np.allclose(lam0, (phi - beta) * beta ** (k - 1)), "hy=0 != GARCH(1,1)"
# simulated fit sanity: HYGARCH fits and returns hy in [0,1]
rng = np.random.default_rng(0); r = pd.Series(rng.standard_t(6, 1500) * 0.02)
fc, log = H.forecast_logged(r, H.build_hy, H.stationary_hy, window=500, refit_every=250)
assert np.isfinite(fc["sigma"].iloc[500:]).all() and all(0 <= x["hy"] <= 1 for x in log if "hy" in x)
# reproduces saved main-run forecasts
ret = data.log_returns(data.load_prices("core4"), common=False, calendar="daily"); x = ret["BTC"].dropna().iloc[:700]
for m in ("FIGARCH_t", "GARCH_t"):
    b, s = H.build_spec(m); f, _ = H.forecast_logged(x, b, s, window=500, refit_every=20)
    ref = pd.read_csv(f"results/core4_w500/forecast_BTC_{m}_h1.csv", index_col=0, parse_dates=True).loc[f.index]
    cols = [c for c in ref.columns if c.startswith(("sigma", "VaR", "ES"))]
    assert np.allclose(f[cols].values, ref[cols].values, equal_nan=True, rtol=1e-9, atol=1e-12), m
print("test_hygarch: passed")
# vectorised recursion equals arch's own FIGARCH recursion when hy = 1
import warnings; warnings.filterwarnings("ignore")
from arch import arch_model
y = ret["ETH"].dropna().iloc[:900].values * 100
m1 = arch_model(y, mean="Constant", dist="t", vol="FIGARCH", p=1, q=1); res = m1.fit(disp="off", show_warning=False)
p = res.params; m2 = H.build_hy(y)
par = np.array([p["omega"], p["phi"], p["d"], p["beta"], 1.0])
v1 = np.asarray(m1.fix(p).conditional_volatility)
pp = pd.concat([p[["mu"]], pd.Series(par, index=["omega", "phi", "d", "beta", "hy"]), p[["nu"]]])
v2 = np.asarray(m2.fix(pp).conditional_volatility)
assert np.allclose(v1, v2, rtol=1e-8), np.abs(v1 - v2).max()
print("test_hygarch: vectorised recursion matches arch FIGARCH")
