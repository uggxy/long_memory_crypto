"""Monte Carlo: when would long memory help a risk-based portfolio?  (answers 'low power / short sample')

DGP: K assets, FIGARCH(1,d,1)-type conditional variance (truncated ARCH(inf) with weights from the fractional
filter), one common factor + idiosyncratic Student-t shocks. For each replication we run a rolling min-variance
backtest with Ledoit-Wolf correlations and volatilities from EWMA, GARCH(1,1) and FIGARCH forecasts, and record
realised portfolio volatility. Output: for each true d and sample length, mean difference in realised vol and the
share of replications where FIGARCH-scaled beats GARCH-scaled / LW (a power curve). d = 0 gives the size check.

  python simulation_power.py --reps 20 --d 0 0.2 0.4 0.6 --T 1800 --jobs 4        # slow: run overnight
"""
import argparse, json
from pathlib import Path
import numpy as np, pandas as pd
from joblib import Parallel, delayed
import config, models, portfolio as pf, backtests as bt

def figarch_lambda(d, phi, beta, trunc):
    delta = np.zeros(trunc + 1); delta[0] = 1
    for k in range(1, trunc + 1): delta[k] = delta[k - 1] * (k - 1 - d) / k
    g = delta.copy(); g[1:] -= phi * delta[:-1]
    h = np.zeros(trunc + 1); h[0] = g[0]
    for k in range(1, trunc + 1): h[k] = g[k] + beta * h[k - 1]
    return -h[1:]                                   # lambda_1..lambda_trunc  (sigma2 = w/(1-beta) + sum lam_k e2_{t-k})

def simulate(T, K, d, rng, phi=0.2, beta=None, trunc=800, rho=0.5, nu=6, burn=1000, target_vol=0.035, dgp="figarch", g_alpha=0.08, g_beta=0.90):
    """dgp='figarch': FIGARCH(1,d,1) weights. NOTE: with the link beta = phi + d, d = 0 gives phi = beta, the fractional filter
    cancels and ALL ARCH weights are zero, i.e. a constant-variance process (no clustering), so d = 0 is NOT a short-memory
    GARCH null. dgp='garch': GARCH(1,1) with alpha=g_alpha, beta=g_beta (ARCH(inf) weights alpha*beta^(k-1)) is the proper size check."""
    if dgp == "garch": lam = g_alpha * g_beta ** np.arange(trunc)
    else:
        beta = beta if beta is not None else phi + d     # classic FIGARCH(1,d,1) parameter link used in empirical work
        lam = figarch_lambda(d, phi, beta, trunc)
    lam = np.where(lam > 0, lam, 0.0)   # enforce non-negativity
    tot = lam.sum(); lam = lam * min(1.0, 0.97 / tot) if tot > 0 else lam           # keep sum < 1 (stationary variance)
    n = T + burn; e2 = np.zeros((K, trunc)); out = np.empty((n, K)); var0 = target_vol ** 2; w = var0 * (1 - lam.sum())
    fac = rng.standard_t(nu, n) * np.sqrt((nu - 2) / nu); idio = rng.standard_t(nu, (n, K)) * np.sqrt((nu - 2) / nu)
    z = np.sqrt(rho) * fac[:, None] + np.sqrt(1 - rho) * idio
    for t in range(n):
        s2 = w + e2 @ lam if t >= 1 else np.full(K, var0)
        e = np.sqrt(s2) * z[t]; out[t] = e; e2 = np.roll(e2, 1, axis=1); e2[:, 0] = e * e
    return out[burn:]

def one_rep(seed, T, K, d, window, h, pwindow, rule, dgp="figarch"):
    rng = np.random.default_rng(seed); R = simulate(T, K, d, rng, dgp=dgp)
    idx = pd.date_range("2018-01-01", periods=T, freq="D"); ret = pd.DataFrame(R, index=idx, columns=[f"a{i}" for i in range(K)])
    pos = pf.rebal_positions(ret.index, {"7": "W", "30": "M", "91": "Q"}[str(h)], max(window, pwindow))
    vols = {m: pd.DataFrame({c: models.horizon_vol(ret[c], m, pos, window=window, horizon=h) for c in ret}) for m in ("EWMA", "GARCH_t", "FIGARCH_t")}
    fn = pf.RULES[rule]; W = {k: [] for k in ("LW", "EWMA", "GARCH_t", "FIGARCH_t")}
    for j, p in enumerate(pos):
        Rw = R[p + 1 - pwindow: p + 1]; S = pf.cov_variants(Rw, {m: vols[m].iloc[j].values for m in vols}); wm = 0.5
        W["LW"].append(fn(S["LW"], wm))
        for m in vols: W[m].append(fn(S[f"{m}_scaled"], wm))
    r = {k: pf.run_backtest(ret, pos, np.array(v), config.PORT_COST_BPS)[0] for k, v in W.items()}
    return {k: v.values for k, v in r.items()}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=20); ap.add_argument("--d", nargs="+", type=float, default=[0.0, 0.2, 0.4, 0.6])
    ap.add_argument("--T", nargs="+", type=int, default=[1800]); ap.add_argument("--K", type=int, default=6)
    ap.add_argument("--window", type=int, default=500); ap.add_argument("--pwindow", type=int, default=365)
    ap.add_argument("--hold", type=int, default=30, choices=[7, 30, 91]); ap.add_argument("--rule", default="MINVAR", choices=["IVOL", "MINVAR", "RP"])
    ap.add_argument("--jobs", type=int, default=1); ap.add_argument("--tag", default="power")
    ap.add_argument("--dgp", default="figarch", choices=["figarch", "garch"], help="garch = GARCH(1,1) short-memory DGP: the correct size check for FIGARCH vs GARCH")
    ap.add_argument("--boot", action="store_true", help="also report the block-bootstrap test on the log realised-vol ratio (bt.vol_diff_bootstrap)"); a = ap.parse_args()
    rows = []
    for T in a.T:
        for d in a.d:
            res = Parallel(n_jobs=a.jobs)(delayed(one_rep)(1000 * i + int(d * 100) + T, T, a.K, d, a.window, a.hold, a.pwindow, a.rule, a.dgp) for i in range(a.reps))
            vol = lambda r: r.std() * 365 ** .5
            for name, base in (("FIGARCH vs LW", "LW"), ("FIGARCH vs GARCH", "GARCH_t"), ("FIGARCH vs EWMA", "EWMA")):
                dv = np.array([vol(x["FIGARCH_t"]) - vol(x[base]) for x in res])
                dm = [bt.dm_test(x["FIGARCH_t"] ** 2, x[base] ** 2)[1] for x in res]
                dms = [bt.dm_test(x["FIGARCH_t"] ** 2, x[base] ** 2)[0] for x in res]
                row = dict(dgp=a.dgp, T=T, d=d, comparison=name, reps=a.reps, mean_dvol=dv.mean(), share_figarch_lower_vol=(dv < 0).mean(),
                           reject_5pct_figarch_better=np.mean([(p < 0.05 and s < 0) for p, s in zip(dm, dms)]),
                           reject_5pct_figarch_worse=np.mean([(p < 0.05 and s > 0) for p, s in zip(dm, dms)]))
                if a.boot:
                    bb = [bt.vol_diff_bootstrap(x["FIGARCH_t"], x[base]) for x in res]
                    row.update(boot_reject_figarch_better=np.mean([(p < 0.05 and s < 0) for s, lo, hi, p in bb]),
                               boot_reject_figarch_worse=np.mean([(p < 0.05 and s > 0) for s, lo, hi, p in bb]),
                               boot_mean_dlogvol=np.mean([s for s, lo, hi, p in bb]))
                rows.append(row)
            print(pd.DataFrame(rows[-3:]).round(3).to_string(index=False), flush=True)
    out = Path("results") / a.tag; out.mkdir(parents=True, exist_ok=True); df = pd.DataFrame(rows); df.to_csv(out / "power_curve.csv", index=False)
    print("\nPOWER CURVE\n", df.round(3).to_string(index=False)); print("\nSize check: use --dgp garch (GARCH(1,1) short-memory DGP). With --dgp figarch, d = 0 is a constant-variance process, not a short-memory null.")
