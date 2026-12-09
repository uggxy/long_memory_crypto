"""Pairwise Diebold-Mariano tests on the FZ0 (joint VaR/ES) loss: FIGARCH_t against every other model, from the
forecast_*.csv files written by run_baseline.py. Negative statistic = FIGARCH has the lower loss.

  python run_dm_fz0.py --dir core4_w500 --universe core4
  python run_dm_fz0.py --dir 3iq_w500_3iq --universe broad14

Outputs (in results/<dir>/): dm_fz0.csv (per asset), dm_fz0_pooled.csv (equal-weighted average of the per-asset loss
differentials at each date, then one DM test), both with Holm-adjusted p-values within each (horizon, level, tail) family.
Per-asset tests use the dates where both models have a forecast. Forecasts are from the files as written (the causal fit
guard has already been applied); nothing is refit here.
"""
import argparse, re
from pathlib import Path
import numpy as np, pandas as pd
import config, data, backtests as bt

ap = argparse.ArgumentParser()
ap.add_argument("--dir", required=True, help="folder under results/")
ap.add_argument("--universe", default="core4", type=config.universe_arg, metavar=config.UNIVERSE_CHOICES, help=config.UNIVERSE_HELP)
ap.add_argument("--ref", default="FIGARCH_t")
a = ap.parse_args()
d = Path("results") / a.dir
cal = config.UNIVERSE_CALENDAR[a.universe]
ret = data.log_returns(data.load_prices(a.universe), common=False, calendar=cal)

pat = re.compile(r"forecast_(?P<asset>[A-Za-z0-9]+)_(?P<model>.+)_h(?P<h>\d+)\.csv")
files = {}
for f in d.glob("forecast_*_h*.csv"):
    m = pat.match(f.name)
    if m: files[(m["asset"], m["model"], int(m["h"]))] = f


def loss(asset, model, h, al, tl):
    f = pd.read_csv(files[(asset, model, h)], index_col=0, parse_dates=True)
    r = ret[asset].dropna().reindex(f.index) if h == 1 else f["ret_h"]
    ok = f["sigma"].notna() & r.notna()
    return pd.Series(bt.fz0(r[ok].values, f.loc[ok, f"VaR_{al}_{tl}"].values, f.loc[ok, f"ES_{al}_{tl}"].values, al), index=f.index[ok])


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); n = len(p); adj = np.empty(n); run = 0.0
    for rank, i in enumerate(o):
        run = max(run, (n - rank) * p[i]); adj[i] = min(run, 1.0)
    return adj


rows, pooled = [], []
assets = sorted({k[0] for k in files}); models_ = sorted({k[1] for k in files}); hs = sorted({k[2] for k in files})
for h in hs:
    for al in config.ALPHAS:
        for tl in config.TAILS:
            L = {(x, m): loss(x, m, h, al, tl) for x in assets for m in models_ if (x, m, h) in files}
            for m in models_:
                if m == a.ref: continue
                diffs = {}
                for x in assets:
                    if (x, a.ref) not in L or (x, m) not in L: continue
                    j = pd.concat([L[(x, a.ref)], L[(x, m)]], axis=1, join="inner").dropna()
                    if len(j) < 50: continue
                    st, p = bt.dm_test(j.iloc[:, 0].values, j.iloc[:, 1].values)
                    rows.append(dict(horizon=h, alpha=al, tail=tl, asset=x, vs=m, T=len(j), mean_loss_ref=j.iloc[:, 0].mean(),
                                     mean_loss_vs=j.iloc[:, 1].mean(), dm_stat=st, p=p)); diffs[x] = j.iloc[:, 0] - j.iloc[:, 1]
                if len(diffs) >= 2:
                    D = pd.DataFrame(diffs).mean(axis=1).dropna()           # equal-weighted across available assets per date
                    st, p = bt.dm_test(D.values, np.zeros(len(D)))
                    pooled.append(dict(horizon=h, alpha=al, tail=tl, vs=m, n_assets=len(diffs), T=len(D), mean_diff=D.mean(), dm_stat=st, p=p))
res = pd.DataFrame(rows); pol = pd.DataFrame(pooled)
fam = ["horizon", "alpha", "tail"]
res["p_holm"] = res.groupby(fam)["p"].transform(lambda s: holm(s.values))
pol["p_holm"] = pol.groupby(fam)["p"].transform(lambda s: holm(s.values))
res.to_csv(d / "dm_fz0.csv", index=False); pol.to_csv(d / "dm_fz0_pooled.csv", index=False)
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 500)
print(f"{a.ref} vs others, FZ0 (negative stat = {a.ref} better). Pooled across assets:")
print(pol.round(4).to_string(index=False))
sig = res[res.p < 0.05]
print(f"\nPer-asset tests: {len(res)}; p<0.05: {len(sig)} ({(sig.dm_stat < 0).sum()} favour {a.ref}, {(sig.dm_stat > 0).sum()} favour the other); "
      f"Holm p<0.05: {(res.p_holm < 0.05).sum()}")
