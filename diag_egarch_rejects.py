"""Why does the causal guard reject EGARCH fits? Re-fits every 20-day block (window 500, as in the baseline) and records the FIRST failing check,
in the guard's order: not converged / non-finite / alpha<=0 / |beta|>=1 / sigma out of bounds. Diagnostic only; the guard is not changed.
  python diag_egarch_rejects.py --universe core4 --jobs 8   ->  results/egarch_rejects_<universe>.csv"""
import argparse, warnings
import numpy as np, pandas as pd
from joblib import Parallel, delayed
import config, data, models
ap = argparse.ArgumentParser(); ap.add_argument("--universe", default="core4", type=config.universe_arg, metavar=config.UNIVERSE_CHOICES, help=config.UNIVERSE_HELP); ap.add_argument("--jobs", type=int, default=4); a = ap.parse_args()
cal = config.UNIVERSE_CALENDAR[a.universe]; ret = data.log_returns(data.load_prices(a.universe), common=False, calendar=cal)
W = config.WINDOW if False else 500


def block(asset, s):
    r = ret[asset].dropna(); y = r.values * 100; w = y[s - W:s]; row = dict(asset=asset, date=str(r.index[s].date()), start=s)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore"); res = models._build(w, models.SPECS["EGARCH_t"]).fit(disp="off", show_warning=False)
    except Exception as e:
        return {**row, "reason": "fit_exception"}
    p = res.params; row.update({k: float(p[k]) for k in ("omega", "alpha[1]", "gamma[1]", "beta[1]", "nu") if k in p.index}, conv=int(res.convergence_flag))
    lo, hi = models._sigma_bounds(w); cv = np.asarray(res.conditional_volatility)
    row.update(cv_min_over_floor=float(np.nanmin(cv) / lo), cv_max_over_cap=float(np.nanmax(cv) / hi), win_std=float(np.std(w)))
    if res.convergence_flag != 0: reason = "not_converged"
    elif not np.isfinite(p).all(): reason = "non_finite"
    elif config.EGARCH_ALPHA_RULE and float(p["alpha[1]"]) <= 0: reason = "alpha<=0"
    elif abs(float(p["beta[1]"])) >= 1.0: reason = "|beta|>=1"
    elif not (np.isfinite(cv).all() and cv.min() >= lo and cv.max() <= hi): reason = "sigma_floor" if cv.min() < lo else "sigma_cap"
    else: reason = "accepted"
    return {**row, "reason": reason}


jobs = [(x, s) for x in ret.columns if ret[x].notna().sum() >= W + 250 for s in range(W, ret[x].dropna().shape[0], 20)]
out = pd.DataFrame(Parallel(n_jobs=a.jobs)(delayed(block)(*j) for j in jobs)); out.to_csv(f"results/egarch_rejects_{a.universe}.csv", index=False)
pd.set_option("display.width", 220)
print(out.groupby("asset").reason.value_counts().unstack(fill_value=0).assign(total=lambda d: d.sum(1)).to_string())
print("\noverall:", out.reason.value_counts().to_dict(), "| share rejected:", round((out.reason != "accepted").mean(), 3))
