"""Rolling one-day-ahead VaR / CVaR (ES) forecasts.

Convention: VaR and ES are stored as (negative) RETURN quantiles, e.g. VaR_0.05 = -0.07 means a 5% chance
of losing more than 7%. Estimation is done in percent for numerical stability, output is in decimals.

No look-ahead: parameters are fitted on data strictly before each block; the volatility filter is then run
with those fixed parameters, and the sigma used for day t depends only on returns up to t-1.
"""
from __future__ import annotations
import warnings
import numpy as np, pandas as pd
from scipy import stats
from scipy.optimize import minimize, brentq
from scipy.special import gammaln
from arch import arch_model
import config

SPECS = {
    "GARCH_t":   dict(vol="GARCH",   p=1, o=0, q=1),
    "GJR_t":     dict(vol="GARCH",   p=1, o=1, q=1),
    "EGARCH_t":  dict(vol="EGARCH",  p=1, o=1, q=1),
    "FIGARCH_t": dict(vol="FIGARCH", p=1, q=1),   # long memory; arch default truncation = 1000 lags
}


# ---- standardised (unit-variance) distribution helpers: lower-tail quantile and ES of z --------------
def q_es_param(alpha: float, nu: float | None):
    """Return (quantile, expected shortfall) of the standardised innovation at tail prob alpha."""
    if nu is None:                                   # normal
        q = stats.norm.ppf(alpha)
        return q, -stats.norm.pdf(q) / alpha
    k = np.sqrt((nu - 2) / nu)
    q = stats.t.ppf(alpha, nu)
    es = -(stats.t.pdf(q, nu) / alpha) * ((nu + q ** 2) / (nu - 1))
    return q * k, es * k


def q_es_fhs(alpha: float, z: np.ndarray):
    q = np.quantile(z, alpha)
    return q, z[z <= q].mean()


def _store(out, i, mu, sig, nu, z, alphas, tails):
    for a in alphas:
        for tl in tails:
            q, es = q_es_param(a, nu) if tl == "param" else q_es_fhs(a, z)
            out[f"VaR_{a}_{tl}"][i] = mu + sig * q
            out[f"ES_{a}_{tl}"][i] = mu + sig * es


def _empty(n, alphas, tails):
    out = {"mu": np.full(n, np.nan), "sigma": np.full(n, np.nan), "converged": np.ones(n, bool),
           "replaced": np.zeros(n, bool)}
    for a in alphas:
        for tl in tails:
            out[f"VaR_{a}_{tl}"] = np.full(n, np.nan); out[f"ES_{a}_{tl}"] = np.full(n, np.nan)
    return out


# ---- EWMA (RiskMetrics) -------------------------------------------------------------------------------
def forecast_ewma(r: pd.Series, window=config.WINDOW, lam=config.EWMA_LAMBDA,
                  alphas=config.ALPHAS, tails=config.TAILS) -> pd.DataFrame:
    y = r.values; n = len(y)
    s2 = np.empty(n); s2[0] = np.var(y[:30])
    for t in range(1, n):
        s2[t] = lam * s2[t - 1] + (1 - lam) * y[t - 1] ** 2     # forecast for t uses data to t-1
    sig = np.sqrt(s2); out = _empty(n, alphas, tails)
    for t in range(window, n):
        z = y[t - window:t] / sig[t - window:t]
        out["mu"][t], out["sigma"][t] = 0.0, sig[t]
        _store(out, t, 0.0, sig[t], None, z, alphas, tails)
    return pd.DataFrame(out, index=r.index)


# ---- GARCH-type models via `arch` ---------------------------------------------------------------------
def _build(y, spec):
    return arch_model(y, mean="Constant", dist="t", **spec)


# ---- causal fit guard: everything below uses the ESTIMATION window only (no out-of-sample information) ----
def _sigma_bounds(w):
    """[floor, cap] for daily sigma (same units as w), from the estimation window only."""
    return config.SIGMA_FLOOR_MULT * np.std(w), config.SIGMA_CAP_MULT * np.max(np.abs(w))


def _stationary(params, model):
    p = params
    g = lambda k: float(p[k]) if k in p.index else 0.0
    if model in ("GARCH_t", "GJR_t"):
        return g("alpha[1]") + g("beta[1]") + 0.5 * g("gamma[1]") <= 1.0 + config.STATIONARITY_TOL
    if model == "EGARCH_t":
        if config.EGARCH_ALPHA_RULE and g("alpha[1]") <= 0: return False   # alpha<=0: larger shocks lower next-day vol
        return abs(g("beta[1]")) < 1.0
    if model == "FIGARCH_t":
        return g("d") < 1.0 and abs(g("beta[1]")) < 1.0
    return True


def _accept_fit(res, w, model):
    """New parameters are accepted only if finite, converged, stationary and the in-sample filtered sigma
    over the estimation window stays inside the bounds."""
    try:
        if res.convergence_flag != 0 or not np.isfinite(res.params).all() or not _stationary(res.params, model):
            return False
        lo, hi = _sigma_bounds(w); cv = np.asarray(res.conditional_volatility)
        return bool(np.isfinite(cv).all() and cv.min() >= lo and cv.max() <= hi)
    except Exception:
        return False


def _ewma_block(y, st, s, e, lam=config.EWMA_LAMBDA):
    """EWMA sigma for t in [s, e) and standardised window residuals, using data before t only."""
    s2 = np.empty(e - st); s2[0] = np.var(y[st:st + 30])
    for i in range(1, e - st): s2[i] = lam * s2[i - 1] + (1 - lam) * y[st + i - 1] ** 2
    sig = np.sqrt(s2); return sig[s - st:], y[st:s] / sig[: s - st]


def forecast_garch(r: pd.Series, model: str, window=config.WINDOW, refit_every=config.REFIT_EVERY,
                   alphas=config.ALPHAS, tails=config.TAILS, expanding=False) -> pd.DataFrame:
    spec = SPECS[model]
    y = r.values * 100.0; n = len(y); out = _empty(n, alphas, tails)
    last = None
    for s in range(window, n, refit_every):
        e = min(s + refit_every, n); st = 0 if expanding else s - window; w = y[st:s]
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                res = _build(w, spec).fit(disp="off", show_warning=False)
            ok = _accept_fit(res, w, model)
        except Exception:
            ok = False
        if ok:
            last = (res.params, np.asarray(res.std_resid)[np.isfinite(res.std_resid)])
        if last is None:                                # no accepted parameters yet: EWMA for this block
            sg, z = _ewma_block(y, st, s, e)
            for j, t in enumerate(range(s, e)):
                out["mu"][t], out["sigma"][t] = 0.0, sg[j] / 100
                out["converged"][t] = False; out["replaced"][t] = True
                _store(out, t, 0.0, sg[j] / 100, None, z, alphas, tails)
            continue
        params, z = last                                # fresh parameters if accepted, else last accepted
        fixed = _build(y[st:e], spec).fix(params)       # filter with fixed params; cond_vol[i] uses y[:i]
        lo, hi = _sigma_bounds(w)                       # clip with window-only bounds
        cv = np.clip(np.asarray(fixed.conditional_volatility)[s - st:], lo, hi)
        mu, nu = params["mu"], params["nu"]
        for j, t in enumerate(range(s, e)):
            out["mu"][t], out["sigma"][t] = mu / 100, cv[j] / 100
            out["converged"][t] = ok; out["replaced"][t] = not ok
            _store(out, t, mu / 100, cv[j] / 100, nu, z, alphas, tails)
    return pd.DataFrame(out, index=r.index)



# =====================================================================================================
# GAS-t volatility (score-driven, Creal-Koopman-Lucas 2013; Harvey's Beta-t-GARCH family)
#   f_{t+1} = omega + beta f_t + alpha s_t,   s_t = f_t (nu+3)/nu * [ (nu+1) e_t^2 / ((nu-2) f_t + e_t^2) - 1 ]
# s_t is the score for the variance scaled by the inverse Fisher information of the standardised-t scale;
# nu -> infinity gives GARCH(1,1). Outliers get bounded influence. omega is set by variance targeting.
# =====================================================================================================
def _gas_filter(e, a, b, nu, w, f0):
    n = len(e); f = np.empty(n + 1); f[0] = f0; c = (nu + 3) / nu; k = nu - 2
    for t in range(n):
        ft = f[t]; r2 = e[t] * e[t]
        f[t + 1] = max(w + b * ft + a * ft * c * ((nu + 1) * r2 / (k * ft + r2) - 1.0), 1e-10)
    return f                                    # f[t] = variance forecast for obs t given obs < t; f[n] = next day


def _gas_nll(theta, e, v):
    a, b, nu = theta; f = _gas_filter(e, a, b, nu, (1 - b) * v, v)[:-1]
    ll = (gammaln((nu + 1) / 2) - gammaln(nu / 2) - 0.5 * np.log(np.pi * (nu - 2)) - 0.5 * np.log(f)
          - (nu + 1) / 2 * np.log1p(e * e / ((nu - 2) * f)))
    return -ll.mean()


def gas_fit(y):
    mu = float(np.mean(y)); e = y - mu; v = float(np.var(e))
    best = None
    for x0 in ([0.05, 0.90, 6.0], [0.10, 0.80, 4.0]):
        r = minimize(_gas_nll, x0, args=(e, v), method="L-BFGS-B", bounds=[(1e-4, 0.5), (0.5, 0.9995), (2.5, 60)])
        if best is None or r.fun < best.fun: best = r
    a, b, nu = best.x
    return dict(mu=mu, alpha=a, beta=b, nu=nu, omega=(1 - b) * v, f0=v, ok=bool(best.success and np.isfinite(best.fun)))


def forecast_gas(r, window=config.WINDOW, refit_every=config.REFIT_EVERY, alphas=config.ALPHAS,
                 tails=config.TAILS, expanding=False) -> pd.DataFrame:
    y = r.values * 100.0; n = len(y); out = _empty(n, alphas, tails); last = None
    for s in range(window, n, refit_every):
        e = min(s + refit_every, n); st = 0 if expanding else s - window
        p = gas_fit(y[st:s]); ok = p["ok"]
        if ok: last = p
        elif last is None: continue
        p = last
        f = _gas_filter(y[st:e] - p["mu"], p["alpha"], p["beta"], p["nu"], p["omega"], p["f0"])
        z = (y[st:s] - p["mu"]) / np.sqrt(f[: s - st])
        for t in range(s, e):
            sg = np.sqrt(f[t - st]); out["mu"][t], out["sigma"][t], out["converged"][t] = p["mu"] / 100, sg / 100, ok
            _store(out, t, p["mu"] / 100, sg / 100, p["nu"], z, alphas, tails)
    return pd.DataFrame(out, index=r.index)


# =====================================================================================================
# Two-regime Markov-switching variance (regime-specific mean and variance; Hamilton filter)
# NOT a full MS-GARCH (no within-regime GARCH dynamics): it is a regime-switching benchmark that can mimic
# long memory through slow regime changes. Fitted by statsmodels; filtered with fixed parameters.
# =====================================================================================================
def _ms_fit(w):
    import statsmodels.api as sm
    try:
        np.random.seed(0)
        mod = sm.tsa.MarkovRegression(w, k_regimes=2, trend="c", switching_variance=True)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore"); res = mod.fit(disp=False, search_reps=5, rng=0)   # statsmodels >= 0.14 seeds the start-parameter search via rng, not the global np.random state
        d = dict(zip(mod.param_names, np.asarray(res.params)))
        P = np.array([[d["p[0->0]"], 1 - d["p[0->0]"]], [d["p[1->0]"], 1 - d["p[1->0]"]]])
        m = dict(P=P, mu=np.array([d["const[0]"], d["const[1]"]]), s2=np.array([d["sigma2[0]"], d["sigma2[1]"]]))
        m["ok"] = bool(np.isfinite(list(d.values())).all() and (m["s2"] > 0).all() and (0 <= P).all())
        return m
    except Exception:
        return dict(ok=False)


def _ms_pred(y, m):
    """pred[t] = P(regime_t | y[:t]); pred[n] is the next-day regime distribution."""
    P, mu, s2 = m["P"], m["mu"], m["s2"]
    xi = np.linalg.lstsq(np.vstack([(np.eye(2) - P.T), np.ones((1, 2))]), np.array([0, 0, 1.0]), rcond=None)[0]
    xi = np.clip(xi, 1e-6, None); xi /= xi.sum()
    pred = np.empty((len(y) + 1, 2)); pred[0] = xi
    for t in range(len(y)):
        lik = np.exp(-0.5 * (y[t] - mu) ** 2 / s2) / np.sqrt(2 * np.pi * s2)
        post = pred[t] * lik; tot = post.sum()
        post = post / tot if tot > 1e-300 else pred[t]
        pred[t + 1] = post @ P
    return pred


def _ms_mix(p, m):
    mean = p @ m["mu"]; var = p @ (m["s2"] + m["mu"] ** 2) - mean ** 2
    return mean, var


def _mix_q_es(p, m, alpha):
    mu, sd = m["mu"], np.sqrt(m["s2"])
    cdf = lambda x: (p * stats.norm.cdf((x - mu) / sd)).sum() - alpha
    q = brentq(cdf, (mu - 12 * sd).min(), (mu + 12 * sd).max())
    a = (q - mu) / sd
    return q, (p * (mu * stats.norm.cdf(a) - sd * stats.norm.pdf(a))).sum() / alpha


def forecast_ms(r, window=config.WINDOW, refit_every=config.REFIT_EVERY, alphas=config.ALPHAS,
                tails=config.TAILS, expanding=False) -> pd.DataFrame:
    y = r.values * 100.0; n = len(y); out = _empty(n, alphas, tails); last = None
    for s in range(window, n, refit_every):
        e = min(s + refit_every, n); st = 0 if expanding else s - window
        m = _ms_fit(y[st:s]); ok = m["ok"]
        if ok: last = m
        elif last is None: continue
        m = last; pred = _ms_pred(y[st:e], m)
        mv = np.array([_ms_mix(p, m) for p in pred[: s - st]]); z = (y[st:s] - mv[:, 0]) / np.sqrt(mv[:, 1])
        for t in range(s, e):
            p = pred[t - st]; mean, var = _ms_mix(p, m); sg = np.sqrt(var)
            out["mu"][t], out["sigma"][t], out["converged"][t] = mean / 100, sg / 100, ok
            for a in alphas:
                for tl in tails:
                    if tl == "param": q, es = _mix_q_es(p, m, a)
                    else:
                        qz, ez = q_es_fhs(a, z); q, es = mean + sg * qz, mean + sg * ez
                    out[f"VaR_{a}_{tl}"][t] = q / 100; out[f"ES_{a}_{tl}"][t] = es / 100
    return pd.DataFrame(out, index=r.index)


# =====================================================================================================
# HAR-RV baseline (Corsi 2009), log form, from 5-minute realised variance (Binance USDT pairs; USDT is not USD).
#   log RV_{o+1..o+h} (mean) = b0 + b1 log RV_o + b2 mean(log RV_{o-4..o}) + b3 mean(log RV_{o-21..o}) + e,   OLS, rolling window
# One-day sigma = sqrt(exp(pred + 0.5 s2)), s2 = OLS residual variance. h-day horizons use a direct regression for the mean
# log RV over the next h days. Tails: Student-t (ML nu on unit-variance z) and FHS, z = return / in-window fitted sigma.
# Only information dated before the forecast day is used (RV of day t-1 is complete at the end of UTC day t-1); the same
# window-only sigma clip as the arch models is applied. Missing RV days are forward-filled in the lags (causal).
# =====================================================================================================
def _har_frame(rv: pd.Series):
    rv = rv[~rv.index.duplicated()].sort_index(); cal = pd.date_range(rv.index.min(), rv.index.max(), freq="D")
    lr = np.log(rv.reindex(cal).where(lambda x: x > 0)); f = lr.ffill()
    X = pd.DataFrame({"d": f, "w": f.rolling(5).mean(), "m": f.rolling(22).mean()})
    return lr, X


def _har_target(lr: pd.Series, h: int) -> pd.Series:
    """Mean of log RV over days o+1..o+h at origin o (needs >= 80% of the days)."""
    fwd = lr[::-1].rolling(h, min_periods=max(1, int(np.ceil(0.8 * h)))).mean()[::-1]
    return fwd.shift(-1)


# Short-memory comparators of HAR-RV (one-day only): same OLS window / refit / sigma formula / tails / guard, fewer lags.
#   HAR_DW : log RV_t = c + b_d log RV_{t-1} + b_w mean(log RV_{t-1..t-5})     (no 22-day term)
#   AR1_RV : log RV_t = c + phi log RV_{t-1}
HAR_SPECS = {"HAR_RV": ("d", "w", "m"), "HAR_DW": ("d", "w"), "AR1_RV": ("d",)}


def _har_ols(X, T, lo, hi, min_rows=100, cols=("d", "w", "m")):
    """OLS on origins in [lo, hi]. Returns (beta, s2, fitted Series over those rows) or None."""
    cols = list(cols); d = pd.concat([X[cols], T.rename("y")], axis=1).loc[lo:hi].dropna()
    if len(d) < min_rows: return None
    A = np.column_stack([np.ones(len(d)), d[cols].values]); b, *_ = np.linalg.lstsq(A, d["y"].values, rcond=None)
    res = d["y"].values - A @ b; s2 = float(res @ res / max(len(d) - len(cols) - 1, 1))
    return b, s2, pd.Series(A @ b, index=d.index)


def _t_nu_ml(z):
    """ML degrees of freedom of a zero-mean, unit-variance Student-t fitted to z."""
    from scipy.optimize import minimize_scalar
    z = np.asarray(z, float); z = z[np.isfinite(z)]
    def nll(nu):
        k = np.sqrt((nu - 2) / nu); return -(stats.t.logpdf(z / k, nu) - np.log(k)).sum()
    return float(minimize_scalar(nll, bounds=(2.1, 100.0), method="bounded").x)


def forecast_har(r: pd.Series, rv: pd.Series, window=config.WINDOW, refit_every=config.REFIT_EVERY,
                 alphas=config.ALPHAS, tails=config.TAILS, expanding=False, cols=("d", "w", "m")) -> pd.DataFrame:
    """One-day-ahead HAR-RV forecasts at the dates of r (daily close-to-close log returns, decimal). `cols` picks the regressors (see HAR_SPECS)."""
    cols = list(cols)
    n = len(r); y = r.values; idx = r.index; out = _empty(n, alphas, tails); one = pd.Timedelta(days=1)
    lr, X = _har_frame(rv); T = _har_target(lr, 1); last = None
    for s in range(window, n, refit_every):
        e = min(s + refit_every, n); st = 0 if expanding else s - window; w = y[st:s]; t0 = idx[s]
        fit = _har_ols(X, T, idx[st] - one, t0 - 2 * one, cols=cols)
        ok = fit is not None
        if ok:
            b, s2, fv = fit; u = fv.index + one                          # return date that each fitted origin predicts
            sg = pd.Series(np.sqrt(np.exp(fv.values + 0.5 * s2)), index=u); wr = pd.Series(w, index=idx[st:s])
            j = pd.concat([wr, sg], axis=1, join="inner").dropna()
            if len(j) < 100: ok = False
            else: last = (b, s2, (j.iloc[:, 0] / j.iloc[:, 1]).values, _t_nu_ml((j.iloc[:, 0] / j.iloc[:, 1]).values))
        if last is None: continue
        b, s2, z, nu = last; lo, hi = _sigma_bounds(w)
        for t in range(s, e):
            xo = X.loc[idx[t] - one, cols] if (idx[t] - one) in X.index else None
            if xo is None or xo.isna().any(): continue
            sig = float(np.clip(np.sqrt(np.exp(b[0] + b[1:] @ xo.values + 0.5 * s2)), lo, hi))
            out["mu"][t], out["sigma"][t] = 0.0, sig; out["converged"][t] = ok; out["replaced"][t] = not ok
            _store(out, t, 0.0, sig, nu, z, alphas, tails)
    return pd.DataFrame(out, index=idx)


def forecast_har_multiday(r: pd.Series, rv: pd.Series, h: int, window=config.WINDOW, refit_every=config.REFIT_EVERY,
                          alphas=config.ALPHAS, tails=config.TAILS, expanding=False) -> pd.DataFrame:
    """Direct h-day HAR-RV forecasts at non-overlapping origins (same origins as forecast_multiday)."""
    y = r.values; idx = r.index; n = len(y); origins = list(range(window, n - h + 1, h)); one = pd.Timedelta(days=1)
    out = _empty(len(origins), alphas, tails); realised = np.array([y[t:t + h].sum() for t in origins])
    lr, X = _har_frame(rv); T = _har_target(lr, h); last, last_fit = None, -10 ** 9
    for j, t in enumerate(origins):
        st = 0 if expanding else t - window; w = y[st:t]; ok = True
        if t - last_fit >= refit_every or last is None:
            fit = _har_ols(X, T, idx[st] - one, idx[t] - one - h * one); last_fit = t; ok = fit is not None
            if ok:
                b, s2, fv = fit; sgd = pd.Series(np.sqrt(np.exp(fv.values + 0.5 * s2)), index=fv.index + one)   # daily-sigma scale at block start
                bs = pd.Series([y[k:k + h].sum() for k in range(st, t - h + 1)], index=idx[st:t - h + 1])
                d = pd.concat([bs, sgd * np.sqrt(h)], axis=1, join="inner").dropna()
                if len(d) < 100: ok = False
                else: zz = (d.iloc[:, 0] / d.iloc[:, 1]).values; last = (b, s2, zz, _t_nu_ml(zz))
        if last is None: continue
        b, s2, z, nu = last; lo, hi = _sigma_bounds(w); od = idx[t] - one
        if od not in X.index or X.loc[od].isna().any(): continue
        sig = float(np.clip(np.sqrt(np.exp(b[0] + b[1:] @ X.loc[od].values + 0.5 * s2)), lo, hi)) * np.sqrt(h)
        out["converged"][j] = ok; out["replaced"][j] = not ok; out["mu"][j] = 0.0; out["sigma"][j] = sig
        _store(out, j, 0.0, sig, nu, z, alphas, tails)
    df = pd.DataFrame(out, index=idx[origins]); df["ret_h"] = realised; return df


def _har_horizon_vol(r, rv, rebal_pos, window, horizon):
    idx = r.index; y = r.values; one = pd.Timedelta(days=1); lr, X = _har_frame(rv); T = _har_target(lr, horizon); out, last = [], None
    for i in rebal_pos:
        w = y[max(0, i + 1 - window): i + 1]; o = idx[i]; lo_d = idx[max(0, i + 1 - window)] - one
        fit = _har_ols(X, T, lo_d, o - horizon * one)
        if fit is not None: last = fit[:2]
        if last is None or o not in X.index or X.loc[o].isna().any(): out.append(np.nan); continue
        b, s2 = last; lo, hi = _sigma_bounds(w)
        out.append(float(np.clip(np.sqrt(np.exp(b[0] + b[1:] @ X.loc[o].values + 0.5 * s2)), lo, hi)))
    return out



ALL_MODELS = ["EWMA", "GARCH_t", "GJR_t", "EGARCH_t", "FIGARCH_t", "GAS_t", "MS_var"]


def forecast(r: pd.Series, model: str, **kw) -> pd.DataFrame:
    """One-day-ahead rolling forecasts for any model name. HAR_RV needs rv= (daily realised variance, UTC date index)."""
    rv = kw.pop("rv", None)
    if model in HAR_SPECS: return forecast_har(r, rv, cols=HAR_SPECS[model], **{k: v for k, v in kw.items() if k in ("window", "refit_every", "alphas", "tails", "expanding")})
    if model == "EWMA":
        return forecast_ewma(r, **{k: v for k, v in kw.items() if k in ("window", "alphas", "tails")})
    if model == "GAS_t": return forecast_gas(r, **kw)
    if model == "MS_var": return forecast_ms(r, **kw)
    return forecast_garch(r, model, **kw)


# =====================================================================================================
# Multi-day (h-day) VaR / ES: non-overlapping h-day returns, forecast at the start of each block from
# information strictly before it. Paths are simulated from the fitted model ('param': model innovations,
# 'fhs': bootstrapped standardised residuals). Non-overlapping blocks keep Kupiec/Christoffersen valid.
# =====================================================================================================
def _tail_from_sims(S, alpha):
    q = np.quantile(S, alpha); return q, S[S <= q].mean()


def _ewma_sims(y, t, st, h, tails, nsim, rng):
    """h-day simulated returns from EWMA using data before t only."""
    s2 = np.var(y[:30]); sig = np.empty(t + 1); sims = {}
    for i in range(t):
        sig[i] = s2; s2 = config.EWMA_LAMBDA * s2 + (1 - config.EWMA_LAMBDA) * y[i] ** 2
    sg = np.sqrt(s2); zz = y[st:t] / np.sqrt(np.maximum(sig[st:t], 1e-12))
    if "param" in tails: sims["param"] = sg * np.sqrt(h) * rng.standard_normal(nsim)
    if "fhs" in tails: sims["fhs"] = sg * rng.choice(zz, (nsim, h)).sum(1)
    return sims


def forecast_multiday(r: pd.Series, model: str, h: int, window=config.WINDOW, refit_every=config.REFIT_EVERY,
                      alphas=config.ALPHAS, tails=config.TAILS, nsim=2000, seed=0, expanding=False, rv=None) -> pd.DataFrame:
    if model in ("HAR_DW", "AR1_RV"): raise NotImplementedError("HAR_DW / AR1_RV are one-day comparators only")
    if model == "HAR_RV": return forecast_har_multiday(r, rv, h, window=window, refit_every=refit_every, alphas=alphas, tails=tails, expanding=expanding)
    if model == "MS_var": raise NotImplementedError("multi-day MS_var not implemented")
    y = r.values * 100.0; n = len(y); origins = list(range(window, n - h + 1, h))
    out = _empty(len(origins), alphas, tails); realised = np.full(len(origins), np.nan)
    params, z, last_fit, fit_ok = None, None, -10 ** 9, False; rng = np.random.default_rng(seed)
    for j, t in enumerate(origins):
        st = 0 if expanding else t - window; w = y[st:t]; realised[j] = y[t:t + h].sum() / 100
        sims = {}
        if model in SPECS:
            if t - last_fit >= refit_every or params is None:
                try:
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore"); res = _build(w, SPECS[model]).fit(disp="off", show_warning=False)
                    fit_ok = _accept_fit(res, w, model)          # causal guard: window-only checks
                    if fit_ok: params = res.params
                except Exception: fit_ok = False
                last_fit = t
            use_ewma = params is None
            if not use_ewma:
                fx = _build(w, SPECS[model]).fix(params)
                fx.model.distribution._generator = np.random.default_rng(seed + j)   # arch 9 draws 'simulation' innovations from this generator, not from random_state: seed it for reproducibility
                lo, hi = _sigma_bounds(w); cv = np.asarray(fx.conditional_volatility)   # frozen filter over the WINDOW only
                if not (np.isfinite(cv).all() and cv.min() >= lo and cv.max() <= hi): use_ewma = True
            if use_ewma or not fit_ok:                           # replaced: reused old params, or EWMA fallback
                out["replaced"][j] = True; out["converged"][j] = False
            if use_ewma:
                sims = _ewma_sims(y, t, st, h, tails, nsim, rng)
            else:
                for tl, meth in (("param", "simulation"), ("fhs", "bootstrap")):
                    if tl in tails:
                        with warnings.catch_warnings():
                            warnings.simplefilter("ignore")
                            fc = fx.forecast(horizon=h, method=meth, simulations=nsim, reindex=False,
                                             random_state=np.random.RandomState(seed + j))
                        sims[tl] = fc.simulations.values[0].sum(1)
        elif model == "EWMA":
            sims = _ewma_sims(y, t, st, h, tails, nsim, rng)
        elif model == "GAS_t":
            if t - last_fit >= refit_every or params is None:
                p = gas_fit(w)
                if p["ok"]: params = p
                last_fit = t
            if params is None: continue
            p = params; f = _gas_filter(w - p["mu"], p["alpha"], p["beta"], p["nu"], p["omega"], p["f0"])
            zz = (w - p["mu"]) / np.sqrt(f[:-1]); k = p["nu"] - 2; c = (p["nu"] + 3) / p["nu"]
            for tl in tails:
                F = np.full(nsim, f[-1]); tot = np.zeros(nsim)
                for _ in range(h):
                    zd = (rng.standard_t(p["nu"], nsim) * np.sqrt(k / p["nu"])) if tl == "param" else rng.choice(zz, nsim)
                    e = np.sqrt(F) * zd; tot += p["mu"] + e; r2 = e * e
                    F = np.maximum(p["omega"] + p["beta"] * F + p["alpha"] * F * c * ((p["nu"] + 1) * r2 / (k * F + r2) - 1), 1e-10)
                sims[tl] = tot
        for tl, S in sims.items():
            for a in alphas:
                q, es = _tail_from_sims(S, a); out[f"VaR_{a}_{tl}"][j] = q / 100; out[f"ES_{a}_{tl}"][j] = es / 100
        first = next(iter(sims.values())); out["mu"][j] = first.mean() / 100; out["sigma"][j] = first.std() / 100
    df = pd.DataFrame(out, index=r.index[origins]); df["ret_h"] = realised; return df


# =====================================================================================================
# Holding-period volatility forecasts for the portfolio layer
# =====================================================================================================
def _fit_vol(w, model, horizon, lam):
    """Average daily vol over the next `horizon` days, in the units of w (percent)."""
    if model == "EWMA":
        s2 = np.var(w[:30])
        for x in w: s2 = lam * s2 + (1 - lam) * x * x
        return np.sqrt(s2)
    if model == "GAS_t":
        p = gas_fit(w)
        if not p["ok"]: raise ValueError
        f = _gas_filter(w - p["mu"], p["alpha"], p["beta"], p["nu"], p["omega"], p["f0"])
        g, v = f[-1], []
        for _ in range(horizon): v.append(g); g = p["omega"] + p["beta"] * g
        return np.sqrt(np.mean(v))
    if model == "MS_var":
        m = _ms_fit(w)
        if not m["ok"]: raise ValueError
        p = _ms_pred(w, m)[-1]; v = []
        for _ in range(horizon): v.append(_ms_mix(p, m)[1]); p = p @ m["P"]
        return np.sqrt(np.mean(v))
    raise ValueError(model)


def _arch_horizon_vol(w, model, horizon, last_params):
    """Guarded arch holding-period vol. Returns (vol, accepted_params_or_None, replaced). New parameters must pass
    the causal guard; otherwise the last accepted parameters are re-filtered on this window; if there are none
    yet, EWMA. The result is clipped to the window-only sigma bounds."""
    spec = SPECS[model]; sim = model.startswith("EGARCH"); lo, hi = _sigma_bounds(w)
    def fc(m):
        m.model.distribution._generator = np.random.default_rng(0)       # reproducible simulation draws (EGARCH)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            f = m.forecast(horizon=horizon, method="simulation" if sim else "analytic",
                           simulations=2000 if sim else 1000, reindex=False)
        return np.sqrt(f.variance.values[-1].mean())
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            res = _build(w, spec).fit(disp="off", show_warning=False)
        if _accept_fit(res, w, model):
            v = fc(res)
            if np.isfinite(v): return float(np.clip(v, lo, hi)), res.params, False
    except Exception:
        pass
    if last_params is not None:
        try:
            v = fc(_build(w, spec).fix(last_params))
            if np.isfinite(v): return float(np.clip(v, lo, hi)), last_params, True
        except Exception:
            pass
    return float(np.clip(_fit_vol(w, "EWMA", horizon, config.EWMA_LAMBDA), lo, hi)), last_params, True


def horizon_vol(r: pd.Series, model: str, rebal_pos, window=config.WINDOW, horizon=config.PORT_HORIZON,
                lam=config.EWMA_LAMBDA, rv=None) -> pd.Series:
    """At each position i (information through and including i) forecast the average daily volatility over the
    next `horizon` days: sqrt(mean of the 1..h-step variance forecasts). Long memory matters here: GARCH variance
    reverts geometrically, FIGARCH hyperbolically. arch models use the causal fit guard (see _arch_horizon_vol); GAS/MS fall back to the previous forecast."""
    if model in ("HAR_DW", "AR1_RV"): raise NotImplementedError("HAR_DW / AR1_RV are one-day comparators only")
    if model == "HAR_RV":
        res = pd.Series(_har_horizon_vol(r, rv, list(rebal_pos), window, horizon), index=r.index[list(rebal_pos)]); res.attrs["replaced_share"] = 0.0
        return res
    y = r.values * 100.0; out, prev, last_params, nrep = [], None, None, 0
    for i in rebal_pos:
        w = y[max(0, i + 1 - window): i + 1]
        if model in SPECS:
            vol, last_params, rep = _arch_horizon_vol(w, model, horizon, last_params); nrep += rep
        else:
            try: vol = _fit_vol(w, model, horizon, lam)
            except Exception: vol = prev if prev is not None else np.std(w)
        prev = vol; out.append(vol / 100.0)
    res = pd.Series(out, index=r.index[list(rebal_pos)])
    res.attrs["replaced_share"] = nrep / max(len(out), 1)
    return res
