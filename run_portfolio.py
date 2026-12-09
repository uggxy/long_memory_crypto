"""Risk-based portfolios with sample / shrinkage / volatility-model-scaled covariances.
Handles a dynamic universe (coins enter once they have enough history), a rebalancing-frequency grid,
a transaction-cost grid with break-even costs, and bootstrap tests.

  python run_portfolio.py --universe broad14 --freq W M Q --window 500 --jobs 4
  python run_portfolio.py --universe equity_control --freq M Q --window 500       # control asset class
  python run_portfolio.py --synthetic --universe broad14 --freq M --models EWMA GARCH_t FIGARCH_t --tag smoke
"""
import argparse, json, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd
from joblib import Parallel, delayed
import config, data, models, portfolio as pf, backtests as bt

ap = argparse.ArgumentParser()
ap.add_argument("--universe", default="core4", type=config.universe_arg, metavar=config.UNIVERSE_CHOICES, help=config.UNIVERSE_HELP)
ap.add_argument("--synthetic", action="store_true")
ap.add_argument("--freq", nargs="+", default=["M"], choices=["W", "M", "Q"])
ap.add_argument("--models", nargs="+", default=config.PORT_VOL_MODELS, help="vol models used to scale (add GAS_t MS_var for stronger baselines)")
ap.add_argument("--window", type=int, default=config.WINDOW)
ap.add_argument("--pwindow", type=int, default=config.PORT_WINDOW)
ap.add_argument("--cost", type=float, default=config.PORT_COST_BPS)
ap.add_argument("--wmax", type=float, default=None, help="max weight per coin (default depends on universe)")
ap.add_argument("--exclude", nargs=2, metavar=("START", "END"), help="drop a date range from evaluation, e.g. 2022-05-01 2022-12-31")
ap.add_argument("--drop", nargs="*", default=[], help="drop these assets (robustness: add/drop a coin)")
ap.add_argument("--jobs", type=int, default=1)
ap.add_argument("--tag", default="portfolio")
a = ap.parse_args()

cal = config.UNIVERSE_CALENDAR[a.universe]; ANN = data.annualisation(cal); wmax0 = a.wmax or config.UNIVERSE_WMAX[a.universe]
out_root = Path("results") / (a.tag + ("_SYNTHETIC" if a.synthetic else "") + f"_{a.universe}"); out_root.mkdir(parents=True, exist_ok=True)
Path("cache").mkdir(exist_ok=True)

px = data.synthetic_prices(universe=a.universe, start=config.UNIVERSE_START[a.universe]) if a.synthetic else data.load_prices(a.universe)
ret = data.log_returns(px, common=False, calendar=cal).drop(columns=a.drop, errors="ignore")
assets = list(ret.columns); N = len(assets); Rv = ret.values
need = max(a.window, a.pwindow); first = need
print(f"universe={config.universe_label(a.universe)} ({N} assets) {ret.index[0].date()} -> {ret.index[-1].date()}  window={a.window} cal={cal}")

summary_rows, ccurve_rows, be_rows, test_rows = [], [], [], []
for freq in a.freq:
    out = out_root / freq; out.mkdir(exist_ok=True)
    pos_all = pf.rebal_positions(ret.index, freq, first)
    elig = {p: pf.eligible(Rv, p, need) for p in pos_all}
    pos = [p for p in pos_all if elig[p].sum() >= config.MIN_ASSETS]
    if len(pos) < 6: print(f"[{freq}] too few rebalances ({len(pos)}), skipping"); continue
    h = int(round(np.median(np.diff(pos)))) ; print(f"\n=== freq {freq}: {len(pos)} rebalances from {ret.index[pos[0]].date()}, holding ~{h} days, "
                                                   f"eligible assets {min(elig[p].sum() for p in pos)}-{max(elig[p].sum() for p in pos)}")

    # ---- holding-period vol forecasts (cached) ----
    def one(asset, m):
        ia = assets.index(asset); ps = [p for p in pos if elig[p][ia]]
        key = Path("cache") / f"{'SYN' if a.synthetic else 'REAL'}_{a.universe}_{asset}_{m}_w{a.window}_h{h}_{freq}_{ret.index[-1].date()}{'_clip8mad' if asset in config.CLIP_MAD_COINS else ''}.csv"
        if key.exists(): return asset, m, pd.read_csv(key, index_col=0, parse_dates=True).iloc[:, 0]
        s = models.horizon_vol(ret[asset], m, ps, window=a.window, horizon=h, rv=data.load_rv(asset) if m == "HAR_RV" else None); s.to_csv(key); return asset, m, s
    jobs = [(x, m) for m in a.models for x in assets]
    res = Parallel(n_jobs=a.jobs, verbose=0)(delayed(one)(x, m) for x, m in jobs)
    vols = {m: pd.DataFrame(index=ret.index[pos], columns=assets, dtype=float) for m in a.models}
    for x, m, s in res: vols[m].loc[s.index, x] = s.values
    if "HAR_RV" in a.models:      # common sample: an asset is eligible at a date only if its HAR vol exists; all variants then share that universe/date set
        hv = vols["HAR_RV"]
        for j, p in enumerate(pos): elig[p] = elig[p] & np.isfinite(hv.iloc[j].values)
        keep = [j for j, p in enumerate(pos) if elig[p].sum() >= config.MIN_ASSETS]
        pos = [pos[j] for j in keep]; vols = {m: v.iloc[keep] for m, v in vols.items()}
        print(f"[{freq}] HAR common sample: {len(pos)} rebalances from {ret.index[pos[0]].date()}, eligible assets {min(elig[p].sum() for p in pos)}-{max(elig[p].sum() for p in pos)}")
    for m in a.models: vols[m].to_csv(out / f"horizon_vol_{m}.csv")

    # ---- weights ----
    variants = ["sample", "LW"] + [f"{m}_scaled" for m in a.models]
    keys = [("EW", "-")] + [(r_, v) for r_ in ("IVOL", "MINVAR", "RP") for v in variants] + \
           [("MINCVAR", v) for v in ["sample"] + [f"{m}_scaled" for m in a.models]]
    W = {k: np.zeros((len(pos), N)) for k in keys}
    for j, p in enumerate(pos):
        ix = np.where(elig[p])[0]; k_ = len(ix); wmax = max(wmax0, 1 / k_ + 0.02)
        Rwin = Rv[p + 1 - a.pwindow: p + 1][:, ix]
        S = pf.cov_variants(Rwin, {m: vols[m].iloc[j].values[ix] for m in a.models})
        W[("EW", "-")][j, ix] = pf.w_ew(k_, wmax)
        for rule, fn in pf.RULES.items():
            if rule == "EW": continue
            for v in variants: W[(rule, v)][j, ix] = fn(S[v], wmax)
        sd = Rwin.std(0); W[("MINCVAR", "sample")][j, ix] = pf.w_mincvar(Rwin, wmax, config.PORT_CVAR_ALPHA)
        for m in a.models:
            W[("MINCVAR", f"{m}_scaled")][j, ix] = pf.w_mincvar(Rwin * (vols[m].iloc[j].values[ix] / sd), wmax, config.PORT_CVAR_ALPHA)
    n_reb_yr = (365 if cal == "daily" else 252) / h

    # ---- backtests over the cost grid ----
    rets, turns = {}, {}
    grid = sorted(set(config.COST_GRID_BPS + [a.cost]))
    sharpe_c = {}
    for k, Wm in W.items():
        sharpe_c[k] = []
        for c in grid:
            r, turn = pf.run_backtest(ret, pos, Wm, c)
            if a.exclude: r = r[(r.index < a.exclude[0]) | (r.index > a.exclude[1])]
            mt = pf.metrics(r, turn, n_reb_yr, ann=ANN); sharpe_c[k].append(mt["sharpe"])
            ccurve_rows.append(dict(freq=freq, rule=k[0], cov=k[1], cost_bps=c, **{x: mt[x] for x in ("ann_ret", "ann_vol", "sharpe", "cvar95")}))
            if c == a.cost: rets[k], turns[k] = r, turn
        mt = pf.metrics(rets[k], turns[k], n_reb_yr, ann=ANN)
        row = dict(freq=freq, hold_days=h, rule=k[0], cov=k[1], **mt)
        row.update({f"w_{x}": v for x, v in zip(assets, Wm.mean(0))}); summary_rows.append(row)

    # ---- break-even costs and tests ----
    for rule in ("IVOL", "MINVAR", "RP", "MINCVAR"):
        base = "LW" if rule != "MINCVAR" else "sample"
        pairs = [(f"{m}_scaled", base) for m in a.models]
        if "FIGARCH_t" in a.models:
            pairs += [("FIGARCH_t_scaled", f"{m}_scaled") for m in a.models if m != "FIGARCH_t"]
        for v, b in pairs:
            lab, bps = pf.breakeven(grid, sharpe_c[(rule, v)], sharpe_c[(rule, b)])
            r1, r2 = rets[(rule, v)], rets[(rule, b)]
            dmS, dmP = bt.dm_test(r1.values ** 2, r2.values ** 2)
            dS, lo, hi, pS = bt.sharpe_diff_bootstrap(r1.values, r2.values, ANN)
            dV, vlo, vhi, pV = bt.vol_diff_bootstrap(r1.values, r2.values)
            be_rows.append(dict(freq=freq, rule=rule, variant=v, vs=b, breakeven=lab, breakeven_bps=bps))
            test_rows.append(dict(freq=freq, rule=rule, variant=v, vs=b, d_ann_vol=r1.std() * ANN ** .5 - r2.std() * ANN ** .5,
                                  dm_sqret_stat=dmS, dm_sqret_p=dmP, d_sharpe=dS, d_sharpe_lo=lo, d_sharpe_hi=hi, d_sharpe_p=pS,
                                  dlogvol=dV, dlogvol_lo=vlo, dlogvol_hi=vhi, dlogvol_p=pV))

res_df = pd.DataFrame(summary_rows); res_df.to_csv(out_root / "portfolio_results.csv", index=False)
pd.DataFrame(ccurve_rows).to_csv(out_root / "cost_curve.csv", index=False)
pd.DataFrame(be_rows).to_csv(out_root / "breakeven.csv", index=False)
tst = pd.DataFrame(test_rows); tst.to_csv(out_root / "tests.csv", index=False)
pd.set_option("display.width", 230); pd.set_option("display.max_rows", 500)
print("\n", res_df[["freq", "rule", "cov", "ann_ret", "ann_vol", "sharpe", "max_dd", "cvar95", "ann_turnover"]].round(3).to_string(index=False))
print("\nBREAK-EVEN COSTS\n", pd.DataFrame(be_rows).round(1).to_string(index=False))
print("\nTESTS\n", tst.round(4).to_string(index=False))
with open("results/spec_log.jsonl", "a") as fh:
    fh.write(json.dumps(dict(time_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), script="run_portfolio", tag=a.tag,
              synthetic=a.synthetic, universe=a.universe, freq=a.freq, models=a.models, window=a.window, pwindow=a.pwindow,
              cost_bps=a.cost, wmax=wmax0, exclude=a.exclude, drop=a.drop, n_assets=N)) + "\n")
