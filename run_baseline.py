"""VaR / CVaR pipeline: data -> returns -> rolling forecasts (1-day and multi-day) -> backtests -> Model Confidence Set.

  python run_baseline.py --download                              # core4, 1-day, then run
  python run_baseline.py --universe broad14 --download --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t GAS_t MS_var --horizons 1 5 10 --jobs 4
  python run_baseline.py --synthetic --assets BTC --models EWMA GARCH_t --window 800    # offline smoke test ONLY
"""
import argparse, json, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd
from joblib import Parallel, delayed
import config, data, models, backtests

ap = argparse.ArgumentParser()
ap.add_argument("--universe", default="core4", type=config.universe_arg, metavar=config.UNIVERSE_CHOICES, help=config.UNIVERSE_HELP)
ap.add_argument("--download", action="store_true")
ap.add_argument("--synthetic", action="store_true", help="fake data, for code testing only")
ap.add_argument("--models", nargs="+", default=config.MODELS)
ap.add_argument("--horizons", nargs="+", type=int, default=[1], help="forecast horizons in days (1 = daily; >1 = non-overlapping h-day returns)")
ap.add_argument("--window", type=int, default=config.WINDOW)
ap.add_argument("--refit", type=int, default=config.REFIT_EVERY)
ap.add_argument("--expanding", action="store_true")
ap.add_argument("--assets", nargs="+", default=None)
ap.add_argument("--jobs", type=int, default=1)
ap.add_argument("--nsim", type=int, default=2000)
ap.add_argument("--tag", default="baseline")
a = ap.parse_args()

cal = config.UNIVERSE_CALENDAR[a.universe]
res_dir = Path("results") / (a.tag + ("_SYNTHETIC" if a.synthetic else "") + ("" if a.universe == "core4" else f"_{a.universe}")); res_dir.mkdir(parents=True, exist_ok=True)

if a.synthetic:
    px = data.synthetic_prices(universe=a.universe, start=config.UNIVERSE_START[a.universe]); print("!! SYNTHETIC DATA: results are meaningless")
else:
    px = data.download(a.universe).loc[:config.SAMPLE_END] if a.download else data.load_prices(a.universe)
    vp = data.raw_dir(a.universe) / "volume.csv"; vol = pd.read_csv(vp, index_col=0, parse_dates=True) if vp.exists() else None
    q = data.quality_report(px, vol, cal); q.to_csv(res_dir / "data_quality.csv"); print(q.to_string())

ret = data.log_returns(px, common=False, calendar=cal)
assets = [x for x in (a.assets or list(ret.columns)) if x in ret.columns]
short = [x for x in assets if ret[x].notna().sum() < a.window + 250]
if short: print(f"skipping (history < window+250): {short}")
assets = [x for x in assets if x not in short]
print(f"\n{len(assets)} assets; calendar={cal}"); print(ret[assets].describe().T[["count", "mean", "std", "min", "max"]].round(4).to_string())


def run(asset, m, h):
    r = ret[asset].dropna()
    try:
        rv = data.load_rv(asset) if m in models.HAR_SPECS else None
        if h == 1: f = models.forecast(r, m, window=a.window, refit_every=a.refit, expanding=a.expanding, rv=rv)
        else: f = models.forecast_multiday(r, m, h, window=a.window, refit_every=a.refit, expanding=a.expanding, nsim=a.nsim, rv=rv)
    except NotImplementedError: return None
    f.to_csv(res_dir / f"forecast_{asset}_{m}_h{h}.csv")
    real = r if h == 1 else f["ret_h"]
    s = backtests.summarize(r, f, config.ALPHAS, config.TAILS)
    s.insert(0, "horizon", h); s.insert(0, "model", m); s.insert(0, "asset", asset)
    s["nonconverged_share"] = 1 - f.loc[f["sigma"].notna(), "converged"].mean()
    s["replaced_share"] = f.loc[f["sigma"].notna(), "replaced"].mean() if "replaced" in f else 0.0   # blocks rejected/replaced by the fit guard
    return asset, m, h, f, s

jobs = [(x, m, h) for h in a.horizons for x in assets for m in a.models]
print(f"{len(jobs)} model fits...", flush=True)
out = [o for o in Parallel(n_jobs=a.jobs, verbose=5)(delayed(run)(*j) for j in jobs) if o]
summ = pd.concat([o[4] for o in out], ignore_index=True); summ.to_csv(res_dir / "backtest_summary.csv", index=False)

# ---- Model Confidence Set on the FZ0 loss (joint VaR/ES score), per asset x horizon x alpha x tail ----
rows = []
for asset in assets:
    for h in a.horizons:
        fr = {o[1]: o[3] for o in out if o[0] == asset and o[2] == h}
        if len(fr) < 2: continue
        for al in config.ALPHAS:
            for tl in config.TAILS:
                L = {}
                for m, f in fr.items():
                    ok = f["sigma"].notna(); rr = (ret[asset].dropna() if h == 1 else f["ret_h"])[ok] if h > 1 else ret[asset].dropna().loc[f.index[ok]]
                    L[m] = pd.Series(backtests.fz0(rr.values, f.loc[ok, f"VaR_{al}_{tl}"].values, f.loc[ok, f"ES_{al}_{tl}"].values, al), index=f.index[ok])
                L = pd.DataFrame(L).dropna()
                if len(L) < 100 or L.shape[1] < 2: continue
                pv, inset = backtests.mcs(L, alpha=0.10, B=500)
                rows.append(dict(asset=asset, horizon=h, alpha=al, tail=tl, T=len(L), mcs_set=",".join(inset),
                                 **{f"p_{m}": p for m, p in pv.items()}, **{f"fz0_{m}": L[m].mean() for m in L}))
mcs_df = pd.DataFrame(rows); mcs_df.to_csv(res_dir / "mcs.csv", index=False)

pd.set_option("display.width", 220); pd.set_option("display.max_rows", 500)
cols = ["asset", "model", "horizon", "alpha", "tail", "T", "hit_rate", "kupiec_p", "ind_p", "cc_p", "fz0", "es_test_p"]
print("\n", summ[cols].round(4).to_string(index=False))
if len(mcs_df): print("\nMODEL CONFIDENCE SET (90%) on FZ0 loss\n", mcs_df[["asset", "horizon", "alpha", "tail", "T", "mcs_set"]].to_string(index=False))

with open("results/spec_log.jsonl", "a") as fh:
    fh.write(json.dumps(dict(time_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), script="run_baseline", tag=a.tag,
              synthetic=a.synthetic, universe=a.universe, models=a.models, assets=assets, horizons=a.horizons, window=a.window,
              refit=a.refit, expanding=a.expanding, alphas=config.ALPHAS, tails=config.TAILS)) + "\n")
