"""Supplementary item 3: one-day forecasts with a 1,000-day rolling window (20-day refit; Student-t and FHS; alphas 5% and 1%; causal fit guard).
Models: FIGARCH_t, GARCH_t, GJR_t, HAR_RV. Evaluated on the common out-of-sample period of the four 1,000-day models, per asset; the 500-day
saved forecasts are evaluated on the SAME dates for a like-for-like comparison. Writes only to results/extra/.
  python run_extra_window1000.py --jobs 10"""
import argparse, time
import numpy as np, pandas as pd
import config
from extra_common import *
ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=10); a = ap.parse_args()
MODS = ["FIGARCH_t", "GARCH_t", "GJR_t", "HAR_RV"]
rows, dlog, asset_rows, t0 = [], [], [], time.time()
DM = []
for U in ("core4", "3iq"):
    F, LOG, ret, ass = run_all(U, MODS, 1000, a.jobs, save_dir=OUT / "window1000_forecasts")
    # d at 500 for FIGARCH (refit only to record d; the saved 500-day forecasts are not touched)
    F5, LOG5, _, _ = run_all(U, ["FIGARCH_t"], 500, a.jobs)
    for L_, w in ((LOG, 1000), (LOG5, 500)):
        acc = L_[(L_.model == "FIGARCH_t") & L_.accepted]
        dlog.append(dict(universe=U, window=w, n_refits=int((L_.model == "FIGARCH_t").sum()), accepted_share=float(acc.shape[0] / max((L_.model == "FIGARCH_t").sum(), 1)),
                         d_mean=acc.d.mean(), d_sd_pooled=acc.d.std(), d_p05=acc.d.quantile(.05), d_p95=acc.d.quantile(.95),
                         d_sd_within_asset_mean=acc.groupby("asset").d.std().mean(), d_mean_asset_min=acc.groupby("asset").d.mean().min(), d_mean_asset_max=acc.groupby("asset").d.mean().max()))
    LOG.to_csv(OUT / f"window1000_refit_log_{U}.csv", index=False)
    idx = {x: common_index([F[(x, m)] for m in MODS]) for x in ass}
    ass = [x for x in ass if len(idx[x]) > 100]
    for x in ass: asset_rows.append(dict(universe=U, asset=x, first_oos_1000=idx[x][0].date(), n_days=len(idx[x])))
    for al, tl in CELLS:
        L = {w: {m: {x: loss(F[(x, m)] if w == 1000 else read_saved(U, x, m), ret[x].dropna(), al, tl).reindex(idx[x]).dropna() for x in ass} for m in MODS} for w in (1000, 500)}
        row = dict(universe=U, alpha=al, tail=tl, n_assets=len(ass))
        pooled = {}
        for w in (1000, 500):
            for m in MODS: row[f"fz0_{m}_w{w}"] = float(np.mean([L[w][m][x].mean() for x in ass]))
            for oth in ("GARCH_t", "HAR_RV"):
                r_ = pooled_dm(L[w]["FIGARCH_t"], L[w][oth]); pooled[(w, oth)] = r_
                row.update({f"dm_vs_{oth}_w{w}_{k}": v for k, v in r_.items() if k != "start"})
        row["start_pooled"] = pooled[(1000, "GARCH_t")]["start"]; row["T_pooled"] = pooled[(1000, "GARCH_t")]["T"]
        for w in (1000, 500):
            rep = {m: float(np.mean([ (F[(x, m)] if w == 1000 else read_saved(U, x, m)).loc[idx[x], "replaced"].mean() for x in ass])) for m in MODS}
            row.update({f"replaced_{m}_w{w}": v for m, v in rep.items()})
        rows.append(row)
tab = pd.DataFrame(rows)
# Holm / BH over the 16 pooled tests at the 1,000-day window (2 universes x 4 cells x {vs GARCH, vs HAR-RV})
fam = []
for i, r in tab.iterrows():
    for oth in ("GARCH_t", "HAR_RV"): fam.append(dict(i=i, oth=oth, p=r[f"dm_vs_{oth}_w1000_p"]))
fam = adjust(pd.DataFrame(fam))
for oth in ("GARCH_t", "HAR_RV"):
    s = fam[fam.oth == oth].set_index("i")
    tab[f"dm_vs_{oth}_w1000_p_holm"] = s.p_holm; tab[f"dm_vs_{oth}_w1000_p_bh"] = s.p_bh
tab["family_size"] = len(fam)
dd = pd.DataFrame(dlog)
tab = tab.merge(dd.pivot(index="universe", columns="window").pipe(lambda d: d.set_axis([f"figarch_{c[0]}_w{c[1]}" for c in d.columns], axis=1)).reset_index(), on="universe")
tab.to_csv(OUT / "table_window1000.csv", index=False); pd.DataFrame(asset_rows).to_csv(OUT / "window1000_asset_samples.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
print("elapsed %.0fs" % (time.time() - t0)); print(dd.round(3).to_string(index=False))
print(tab[["universe", "alpha", "tail", "n_assets", "start_pooled", "T_pooled"] + [f"fz0_{m}_w1000" for m in MODS]].round(4).to_string(index=False))
print(tab[["universe", "alpha", "tail", "dm_vs_GARCH_t_w1000_mean_diff", "dm_vs_GARCH_t_w1000_p", "dm_vs_GARCH_t_w1000_p_holm", "dm_vs_GARCH_t_w1000_p_bh", "dm_vs_HAR_RV_w1000_mean_diff", "dm_vs_HAR_RV_w1000_p", "dm_vs_HAR_RV_w1000_p_holm", "dm_vs_HAR_RV_w1000_p_bh"]].round(4).to_string(index=False))
