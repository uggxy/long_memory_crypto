"""Recompute mcs.csv for a baseline results folder from its saved forecast_*.csv files (same procedure as run_baseline.py), after the MCS
last-survivor fix. Cells whose set was already non-empty must be unchanged (checked and printed).
  python recompute_mcs.py --dir md_fixed_a --universe core4"""
import argparse, re
from pathlib import Path
import numpy as np, pandas as pd
import config, data, backtests as bt
ap = argparse.ArgumentParser(); ap.add_argument("--dir", required=True); ap.add_argument("--universe", required=True, type=config.universe_arg, metavar=config.UNIVERSE_CHOICES, help=config.UNIVERSE_HELP); a = ap.parse_args()
d = Path("results") / a.dir; ret = data.log_returns(data.load_prices(a.universe), common=False, calendar=config.UNIVERSE_CALENDAR[a.universe])
pat = re.compile(r"forecast_(?P<asset>[A-Za-z0-9]+)_(?P<model>.+)_h(?P<h>\d+)\.csv"); F = {}
for f in d.glob("forecast_*_h*.csv"):
    m = pat.match(f.name)
    if m: F[(m["asset"], m["model"], int(m["h"]))] = pd.read_csv(f, index_col=0, parse_dates=True)
rows = []
for asset in sorted({k[0] for k in F}):
    for h in sorted({k[2] for k in F}):
        fr = {k[1]: v for k, v in F.items() if k[0] == asset and k[2] == h}
        if len(fr) < 2: continue
        for al in config.ALPHAS:
            for tl in config.TAILS:
                L = {}
                for m, f in fr.items():
                    ok = f["sigma"].notna(); rr = ret[asset].dropna().loc[f.index[ok]] if h == 1 else f["ret_h"][ok]
                    L[m] = pd.Series(bt.fz0(rr.values, f.loc[ok, f"VaR_{al}_{tl}"].values, f.loc[ok, f"ES_{al}_{tl}"].values, al), index=f.index[ok])
                L = pd.DataFrame(L).dropna()
                if len(L) < 100 or L.shape[1] < 2: continue
                pv, inset = bt.mcs(L, alpha=0.10, B=500)
                rows.append(dict(asset=asset, horizon=h, alpha=al, tail=tl, T=len(L), mcs_set=",".join(inset), **{f"p_{m}": p for m, p in pv.items()}, **{f"fz0_{m}": L[m].mean() for m in L}))
new = pd.DataFrame(rows); old = pd.read_csv(d / "mcs.csv")
k = ["asset", "horizon", "alpha", "tail"]; j = old.merge(new, on=k, suffixes=("_o", "_n"))
had = j.mcs_set_o.notna() & (j.mcs_set_o.astype(str) != "")
print(f"{a.dir}: cells old {len(old)} new {len(new)} | previously empty {int((~had).sum())} | non-empty cells with changed set: {int((j[had].mcs_set_o != j[had].mcs_set_n).sum())}")
print("  now-filled cells:", j[~had][k + ["mcs_set_n"]].values.tolist())
new.to_csv(d / "mcs.csv", index=False)
