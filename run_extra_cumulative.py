"""Supplementary item 1: cumulative one-day FZ0 loss differences (FIGARCH_t minus GARCH_t, FIGARCH_t minus HAR_RV), pooled equal-weighted
across assets per day, on the COMMON sample of the three models (same as run_har_compare.py). Nothing is refit: daily FZ0 losses are
recomputed from the saved forecast_*.csv (VaR, ES) and returns. Negative and falling = FIGARCH better. Writes only to results/extra/.
  python run_extra_cumulative.py"""
import re
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import config, data, backtests as bt

OUT = Path("results/extra"); OUT.mkdir(parents=True, exist_ok=True)
SRC = {"core4": ("core4_w500", "har_w500"), "3iq": ("3iq_w500_3iq", "har_w500_3iq")}
CELLS = [(0.05, "param"), (0.01, "fhs")]
WIN = (pd.Timestamp("2022-05-01"), pd.Timestamp("2022-12-31"))


def daily(U):
    base, har = (Path("results") / s for s in SRC[U])
    ret = data.log_returns(data.load_prices(U), common=False, calendar=config.UNIVERSE_CALENDAR[U])
    assets = [x for x in ret.columns if (har / f"forecast_{x}_HAR_RV_h1.csv").exists()]
    D = {}   # (alpha, tail, comp) -> DataFrame date x asset
    for x in assets:
        F = {}
        for m, d in (("FIGARCH_t", base), ("GARCH_t", base), ("HAR_RV", har)):
            f = pd.read_csv(d / f"forecast_{x}_{m}_h1.csv", index_col=0, parse_dates=True); F[m] = f[f["sigma"].notna()]
        idx = F["HAR_RV"].index.intersection(F["FIGARCH_t"].index).intersection(F["GARCH_t"].index)
        if len(idx) < 50: continue
        r = ret[x].dropna().reindex(idx)
        for al, tl in CELLS:
            L = {m: pd.Series(bt.fz0(r.values, f.loc[idx, f"VaR_{al}_{tl}"].values, f.loc[idx, f"ES_{al}_{tl}"].values, al), index=idx) for m, f in F.items()}
            for comp, other in (("GARCH", "GARCH_t"), ("HAR_RV", "HAR_RV")):
                D.setdefault((al, tl, comp), {})[x] = L["FIGARCH_t"] - L[other]
    return {k: pd.DataFrame(v).mean(axis=1).dropna() for k, v in D.items()}, assets


res, rows, series = {}, [], {}
for U in SRC:
    P, assets = daily(U); res[U] = P
    for (al, tl, comp), s in P.items():
        inw = (s.index >= WIN[0]) & (s.index <= WIN[1]); tot, win = s.sum(), s[inw].sum()
        st, p = bt.dm_test(s.values, np.zeros(len(s)))
        ex = s[~inw]; st2, p2 = bt.dm_test(ex.values, np.zeros(len(ex)))
        rows.append(dict(universe=U, n_assets=len(assets), comparison=f"FIGARCH_t minus {comp}", alpha=al, tail=tl, T=len(s), start=s.index[0].date(), end=s.index[-1].date(),
                         days_in_window=int(inw.sum()), mean_diff=s.mean(), cum_total=tot, cum_in_window=win, cum_outside_window=ex.sum(),
                         share_of_total_in_window=(win / tot if tot != 0 else np.nan), dm_stat_full=st, dm_p_full=p, mean_diff_excl_window=ex.mean(),
                         dm_stat_excl_window=st2, dm_p_excl_window=p2))
tab = pd.DataFrame(rows); tab.to_csv(OUT / "table_cumulative_fz0.csv", index=False)

fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex="col", sharey="row")
COL = {(0.05, "param"): "#257de0", (0.01, "fhs"): "#f47230"}; LAB = {(0.05, "param"): "5% parametric (Student-t)", (0.01, "fhs"): "1% FHS"}
for j, U in enumerate(SRC):
    for i, comp in enumerate(("GARCH", "HAR_RV")):
        ax = axes[i, j]
        for cell in CELLS:
            s = res[U][(cell[0], cell[1], comp)]; ax.plot(s.index, s.cumsum(), color=COL[cell], lw=1.8, label=LAB[cell])
        ax.axvspan(*WIN, color="grey", alpha=0.18, lw=0); ax.axhline(0, color="black", lw=0.8)
        ax.set_title(f"{'Core4' if U == 'core4' else 'broad14 (14 coins)'}: FIGARCH minus {'GARCH' if comp == 'GARCH' else 'HAR-RV'}", fontsize=11, loc="left")
        if j == 0: ax.set_ylabel("Cumulative FZ0 difference\n(below zero = FIGARCH better)", fontsize=9)
        for sp in ("top", "right"): ax.spines[sp].set_visible(False)
axes[0, 0].legend(frameon=False, fontsize=9, loc="best")
fig.text(0.01, 0.005, "Shaded: 1 May to 31 Dec 2022 (Terra/Luna, FTX). One-day forecasts; equal-weighted average over assets each day; common sample of the three models.", fontsize=8, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(OUT / "fig_cumulative_fz0.png", dpi=300, bbox_inches="tight"); fig.savefig(OUT / "fig_cumulative_fz0.jpg", dpi=300, bbox_inches="tight", pil_kwargs={"quality": 92})
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(tab[["universe", "comparison", "alpha", "tail", "T", "mean_diff", "cum_total", "cum_in_window", "share_of_total_in_window", "dm_p_full", "dm_p_excl_window"]].round(4).to_string(index=False))
