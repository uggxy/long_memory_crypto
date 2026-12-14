"""Supplementary models for results/extra/ (nothing here is used by the main pipeline).

HYGARCH(1,d,1) (Davidson 2004) as a custom `arch` volatility process, and a rolling one-day forecaster that is a line-for-line copy of
models.forecast_garch (same window / refit / causal fit guard / Student-t / FHS / window-only sigma clip) plus a per-refit parameter log.

  sigma2_t = omega/(1-beta) + sum_{k>=1} lam_k eps2_{t-k},   lam(L) = 1 - (1-beta L)^-1 (1 - phi L) [1 + hy ((1-L)^d - 1)]
hy = 1 gives FIGARCH(1,d,1); hy = 0 gives GARCH(1,1) (alpha1 = phi - beta). 0 <= hy < 1 is covariance stationary with hyperbolic decay
(long memory in the autocorrelation of eps2 for d > 0). ARCH(inf) truncated at 1000 lags, as arch's FIGARCH.
"""
import warnings
import numpy as np, pandas as pd
from arch import arch_model
from arch.univariate import FIGARCH
import config, models

TRUNC = 1000


def hy_weights(phi, d, beta, hy, trunc=TRUNC):
    """ARCH(inf) weights lam_1..lam_trunc (index 0 = lag 1)."""
    k = np.arange(trunc + 1); delta = np.empty(trunc + 1); delta[0] = 1.0
    for i in range(1, trunc + 1): delta[i] = (i - 1 - d) / i * delta[i - 1]          # coefficients of (1-L)^d
    a = hy * delta; a[0] = 1.0                                                      # 1 + hy((1-L)^d - 1)
    b = a.copy(); b[1:] -= phi * a[:-1]                                             # times (1 - phi L)
    c = np.empty(trunc + 1); c[0] = b[0]
    for i in range(1, trunc + 1): c[i] = b[i] + beta * c[i - 1]                    # divide by (1 - beta L)
    return -c[1:]


class HYGARCH(FIGARCH):
    """Parameters: omega, phi, d, beta, hy."""
    def __init__(self, truncation: int = TRUNC):
        super().__init__(p=1, q=1, truncation=truncation)
        self._num_params = 5; self._name = "HYGARCH"

    def parameter_names(self): return ["omega", "phi", "d", "beta", "hy"]
    def _generate_name(self): return "HYGARCH"
    def __str__(self): return "HYGARCH(p: 1, q: 1)"

    def bounds(self, resids):
        eps = np.sqrt(np.finfo(float).eps); v = float(np.mean(np.asarray(resids) ** 2))
        return [(0.0, 10.0 * v), (0.0, 0.99), (0.0, 1 - eps), (0.0, 1 - eps), (0.0, 1.0)]

    def constraints(self):
        a = np.array([[1, 0, 0, 0, 0], [0, 0, 0, 0, 1], [0, 0, 0, 0, -1]], float); b = np.array([0, 0, -1], float)
        return a, b

    def compute_variance(self, parameters, resids, sigma2, backcast, var_bounds):
        parameters, resids, backcast, var_bounds = self._check_compute_variance(parameters, resids, sigma2, backcast, var_bounds)
        omega, phi, d, beta, hy = (float(x) for x in parameters)
        lam = hy_weights(phi, d, beta, hy, self.truncation); nobs = resids.shape[0]
        T = self.truncation; eps2 = resids ** 2
        bcw = np.cumsum(lam[::-1])[::-1][:nobs] if nobs <= T else np.concatenate([np.cumsum(lam[::-1])[::-1], np.zeros(nobs - T)])   # weight on the backcast
        s = np.full(nobs, omega / (1 - beta)) + bcw * backcast
        if nobs > 1: s[1:] += np.convolve(eps2, lam)[: nobs - 1]
        neg = float(np.maximum(-lam, 0.0).sum())                  # smooth penalty outside the admissible region (non-negative ARCH(inf) weights)
        if neg > 0: s = s + 1e4 * neg ** 2 * float(np.mean(eps2)) + 1e2 * neg * float(np.mean(eps2))
        lo, hi = var_bounds[:, 0], var_bounds[:, 1]
        s = np.where(s < lo, lo, s); big = s > hi
        s = np.where(big, hi + np.where(np.isinf(s), 1000.0, np.log(np.where(np.isinf(s), 1.0, s) / hi)), s)
        sigma2[:] = s
        return sigma2

    def starting_values(self, resids):
        resids = np.asarray(resids, float); target = np.mean(resids ** 2); cand = []
        for d in (0.2, 0.5):
            for hy in (0.3, 0.7):
                for pr in (0.2, 0.6):
                    for br in (0.1, 0.6):
                        phi = 0.5 * pr * (1 - d) / 1; beta = (d + phi) * br
                        lam = hy_weights(phi, d, beta, hy); s = lam.sum()
                        if s >= 0.98 or (lam < -1e-12).any(): continue
                        cand.append((target * (1 - beta) * (1 - s), phi, d, beta, hy))
        if not cand: cand = [(0.05 * target, 0.1, 0.3, 0.3, 0.5)]
        bc = self.backcast(resids); vb = self.variance_bounds(resids)
        ll = [self._gaussian_loglikelihood(np.array(c), resids, bc, vb) for c in cand]
        return np.array(cand[int(np.nanargmax(ll))])


SPEC_HY = None   # marker; builder below


def build_hy(y):
    am = arch_model(y, mean="Constant", dist="t", vol="GARCH", p=1, q=1); am.volatility = HYGARCH(); return am


def stationary_hy(p):
    """Same spirit as models._stationary for FIGARCH (d < 1, |beta| < 1), plus hy <= 1 and non-negative ARCH(inf) weights.
    hy = 1 (the FIGARCH boundary) is allowed: the model nests FIGARCH and the data may prefer it."""
    lam = hy_weights(float(p["phi"]), float(p["d"]), float(p["beta"]), float(p["hy"]))
    return bool(p["d"] < 1 and p["beta"] < 1 and p["hy"] <= 1 + 1e-9 and (lam > -1e-8).all())


def build_spec(model):
    return (lambda y: models._build(y, models.SPECS[model])), (lambda p: models._stationary(p, model))


def forecast_logged(r: pd.Series, build, stationary, window=config.WINDOW, refit_every=config.REFIT_EVERY,
                    alphas=config.ALPHAS, tails=config.TAILS):
    """Copy of models.forecast_garch; `build(y)` returns an arch model, `stationary(params)` the model-specific condition.
    Returns (forecast frame, list of dict(refit_start, accepted, params...))."""
    y = r.values * 100.0; n = len(y); out = models._empty(n, alphas, tails); last = None; log = []
    for s in range(window, n, refit_every):
        e = min(s + refit_every, n); st = s - window; w = y[st:s]; rec = dict(date=r.index[s], accepted=False)
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                res = build(w).fit(disp="off", show_warning=False)
            ok = False
            if res.convergence_flag == 0 and np.isfinite(res.params).all() and stationary(res.params):
                lo, hi = models._sigma_bounds(w); cv = np.asarray(res.conditional_volatility)
                ok = bool(np.isfinite(cv).all() and cv.min() >= lo and cv.max() <= hi)
            rec.update({k: float(v) for k, v in res.params.items()})
        except Exception:
            ok = False
        rec["accepted"] = ok; log.append(rec)
        if ok: last = (res.params, np.asarray(res.std_resid)[np.isfinite(res.std_resid)])
        if last is None:
            sg, z = models._ewma_block(y, st, s, e)
            for j, t in enumerate(range(s, e)):
                out["mu"][t], out["sigma"][t] = 0.0, sg[j] / 100; out["converged"][t] = False; out["replaced"][t] = True
                models._store(out, t, 0.0, sg[j] / 100, None, z, alphas, tails)
            continue
        params, z = last
        fixed = build(y[st:e]).fix(params)
        lo, hi = models._sigma_bounds(w)
        cv = np.clip(np.asarray(fixed.conditional_volatility)[s - st:], lo, hi)
        mu, nu = params["mu"], params["nu"]
        for j, t in enumerate(range(s, e)):
            out["mu"][t], out["sigma"][t] = mu / 100, cv[j] / 100; out["converged"][t] = ok; out["replaced"][t] = not ok
            models._store(out, t, mu / 100, cv[j] / 100, nu, z, alphas, tails)
    return pd.DataFrame(out, index=r.index), log
