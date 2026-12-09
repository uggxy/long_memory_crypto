"""Portfolio layer: covariance estimators, risk-based weight rules, monthly-rebalanced backtest with costs.

Covariance variants (all keep a Ledoit-Wolf-shrunk CORRELATION matrix; they differ in the volatilities):
  sample       : rolling sample covariance
  LW           : Ledoit-Wolf shrinkage covariance
  <model>_scaled : D(sigma_model) R_LW D(sigma_model), sigma_model = holding-period vol forecast from the
                   volatility model (EWMA / GARCH / FIGARCH ...)  <- 'long-memory-informed' when model is FIGARCH
"""
from __future__ import annotations
import numpy as np, pandas as pd
from scipy.optimize import minimize, linprog
from sklearn.covariance import LedoitWolf
import backtests as bt


# ---------------- covariance ----------------
def corr_from_cov(S):
    d = np.sqrt(np.diag(S)); return S / np.outer(d, d)

def cov_variants(Rwin: np.ndarray, vols: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    out = {"sample": np.cov(Rwin.T), "LW": LedoitWolf().fit(Rwin).covariance_}
    C = corr_from_cov(out["LW"])
    for m, v in vols.items(): out[f"{m}_scaled"] = np.outer(v, v) * C
    return out


# ---------------- weight rules (long-only, fully invested, max weight cap) ----------------
def cap_redistribute(w, wmax):
    w = np.asarray(w, float).copy()
    for _ in range(50):
        over = w > wmax + 1e-12
        if not over.any(): break
        excess = (w[over] - wmax).sum(); w[over] = wmax
        free = ~over & (w < wmax - 1e-12)
        w[free] += excess * w[free] / w[free].sum()
    return w / w.sum()

def w_ew(k, wmax): return cap_redistribute(np.ones(k) / k, wmax)

def w_ivol(S, wmax):
    v = 1 / np.sqrt(np.diag(S)); return cap_redistribute(v / v.sum(), wmax)

def w_minvar(S, wmax):
    k = len(S); S = S * 1e4
    r = minimize(lambda w: w @ S @ w, np.ones(k) / k, jac=lambda w: 2 * S @ w, method="SLSQP",
                 bounds=[(0, wmax)] * k, constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}])
    return cap_redistribute(np.clip(r.x, 0, None), wmax)

def w_rp(S, wmax):
    """Equal risk contribution via the convex problem min 0.5 x'Sx - (1/k) sum log x, then normalise and cap."""
    k = len(S); S = S * 1e4
    f = lambda x: 0.5 * x @ S @ x - np.log(x).sum() / k
    g = lambda x: S @ x - 1 / (k * x)
    r = minimize(f, np.ones(k) / np.sqrt(np.trace(S)), jac=g, method="L-BFGS-B", bounds=[(1e-9, None)] * k)
    return cap_redistribute(r.x / r.x.sum(), wmax)

def w_mincvar(scen, wmax, alpha=0.05):
    """Rockafellar-Uryasev LP: minimise CVaR_alpha of portfolio loss over historical scenarios (T x k returns)."""
    T, k = scen.shape
    c = np.r_[np.zeros(k), 1.0, np.ones(T) / (alpha * T)]
    A = np.c_[-scen, -np.ones(T), -np.eye(T)]           # -r'w - zeta - u <= 0
    res = linprog(c, A_ub=A, b_ub=np.zeros(T), A_eq=np.r_[np.ones(k), 0, np.zeros(T)][None, :], b_eq=[1.0],
                  bounds=[(0, wmax)] * k + [(None, None)] + [(0, None)] * T, method="highs")
    return cap_redistribute(np.clip(res.x[:k], 0, None), wmax) if res.success else w_ew(k, wmax)

RULES = {"EW": None, "IVOL": w_ivol, "MINVAR": w_minvar, "RP": w_rp}


# ---------------- backtest ----------------
def run_backtest(ret: pd.DataFrame, rebal_pos, W: np.ndarray, cost_bps: float):
    """W[j] = target weights set at the close of rebal_pos[j]. Weights drift between rebalances; cost =
    cost_bps * one-way turnover, charged on the first day after each rebalance. Returns (net returns, turnover per rebal)."""
    R = np.nan_to_num(np.expm1(ret.values)); n, k = R.shape; rp = list(rebal_pos) + [n - 1]
    rets, idx, turn = [], [], []; drift = None
    for j in range(len(W)):
        a, b = rp[j], rp[j + 1]
        t = np.abs(W[j] - (drift if drift is not None else 0 * W[j])).sum() if drift is not None else 1.0
        turn.append(t); V = W[j].copy()
        for d in range(a + 1, b + 1):
            wd = V / V.sum(); r = wd @ R[d]
            if d == a + 1: r -= cost_bps / 1e4 * t
            rets.append(r); idx.append(ret.index[d]); V = V * (1 + R[d])
        drift = V / V.sum()
    return pd.Series(rets, index=idx), np.array(turn)


def metrics(r: pd.Series, turn: np.ndarray, rebal_per_year=12, alpha=0.05, ann=365):
    wealth = (1 + r).cumprod(); dd = (wealth / wealth.cummax() - 1).min()
    q = np.quantile(r, alpha)
    return dict(ann_ret=r.mean() * ann, ann_vol=r.std() * np.sqrt(ann), sharpe=r.mean() / r.std() * np.sqrt(ann),
                max_dd=dd, cvar95=-r[r <= q].mean(), avg_turnover=turn[1:].mean(), ann_turnover=turn[1:].mean() * rebal_per_year)


def risk_contributions(W: np.ndarray, S: np.ndarray):
    rc = np.array([w * (S @ w) / (w @ S @ w) for w in W]); return rc.mean(0)


# ---------------- schedule helpers ----------------
def rebal_positions(index: pd.DatetimeIndex, freq: str, first: int):
    """Positions of the first observation of each week ('W'), month ('M') or quarter ('Q') from `first` on.
    The last period is dropped (no holding period left)."""
    per = {"W": "W", "M": "M", "Q": "Q"}[freq]
    s = pd.Series(np.arange(len(index)), index=index); s = s[s >= first]
    pos = s.groupby(s.index.to_period(per)).first().values
    return [int(p) for p in pos[:-1]]


def eligible(Rv: np.ndarray, p: int, need: int) -> np.ndarray:
    """Asset i is eligible at position p if it has `need` consecutive finite returns ending at p."""
    return np.isfinite(Rv[p + 1 - need: p + 1]).all(0)


def breakeven(cost_grid, sharpe_variant, sharpe_base):
    """Cost (bps) at which Sharpe(variant) - Sharpe(base) changes sign, by linear interpolation on the grid.
    Returns (label, bps): 'dominates' if variant is better at every cost, 'never' if worse at every cost."""
    d = np.asarray(sharpe_variant) - np.asarray(sharpe_base); c = np.asarray(cost_grid, float)
    if (d > 0).all(): return "dominates", np.nan
    if (d <= 0).all(): return "never", np.nan
    i = np.where(np.sign(d[:-1]) != np.sign(d[1:]))[0][0]
    return ("better below" if d[0] > 0 else "better above"), float(c[i] - d[i] * (c[i + 1] - c[i]) / (d[i + 1] - d[i]))
