"""all20 robustness, part A: one-day FIGARCH / GARCH / GJR / HAR-RV forecasts with 500- and 1,000-day windows. Writes only to results/extra/all20/.
  python run_all20_oneday.py --jobs 10"""
import argparse, time
from all20_common import *
ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=10); ap.add_argument("--check", action="store_true", help="also refit 3 broad14 coins and compare to the saved forecasts"); a = ap.parse_args()
t0 = time.time(); ret = returns(); rows, byasset, logs, samp, recon = [], [], [], [], []
for w in (500, 1000):
    F, lg, elig = get_forecasts(w, ret, a.jobs); logs.append(lg)
    idx = {x: common_index([F[(x, m)] for m in MODS]) for x in elig}; ass = [x for x in elig if len(idx[x]) > 100]
    for x in ass: samp.append(dict(coin=x, window=w, first_oos_common=str(idx[x][0].date()), n_oos_common=len(idx[x]), first_oos_arch=str(F[(x, "FIGARCH_t")].index[F[(x, "FIGARCH_t")].sigma.notna()][0].date()),
                                   replaced_FIGARCH=float(F[(x, "FIGARCH_t")].loc[idx[x], "replaced"].mean()) if "replaced" in F[(x, "FIGARCH_t")] else np.nan))
    for al, tl in CELLS:
        L = {m: {x: loss(F[(x, m)], ret[x].dropna(), al, tl, idx[x]) for x in ass} for m in MODS}
        for x in ass:
            row = dict(coin=x, group="new" if x in NEW6 else "broad14", window=w, alpha=al, tail=tl, T=len(idx[x]), **{f"fz0_{m}": L[m][x].mean() for m in MODS})
            for oth in ("GARCH_t", "HAR_RV"):
                d = (L["FIGARCH_t"][x] - L[oth][x]).values; st, p = bt.dm_test(d, np.zeros(len(d))); row.update({f"dm_fig_vs_{oth}": st, f"p_fig_vs_{oth}": p, f"mean_diff_fig_vs_{oth}": d.mean()})
            byasset.append(row)
        for samp_name, S in (("all20", ass), ("new6", [x for x in ass if x in NEW6]), ("broad14_ref", [x for x in ass if x in B14])):
            if len(S) < 2: continue
            for oth in ("GARCH_t", "HAR_RV"):
                r_ = pooled_dm({x: L["FIGARCH_t"][x] - L[oth][x] for x in S})
                rows.append(dict(sample=samp_name, window=w, comparison=f"FIGARCH_t vs {oth}", alpha=al, tail=tl, n_coins=len(S), coins=" ".join(S), T=r_["T"], start=r_["start"],
                                 **{f"fz0_{m}": float(np.mean([L[m][x].mean() for x in S])) for m in MODS}, mean_gap=r_["mean_diff"], dm_stat=r_["dm_stat"], p_raw=r_["p"]))
tab = pd.DataFrame(rows)
for s in ("all20", "new6"):                                   # Holm / BH within a family of 16 (2 windows x 2 comparisons x 4 cells), separately for each sample
    m = tab["sample"] == s; h, b = adjust(tab.loc[m, "p_raw"]); tab.loc[m, "p_holm"] = h; tab.loc[m, "p_bh"] = b; tab.loc[m, "family_size"] = int(m.sum())
tab.to_csv(OUT / "table_all20_oneday.csv", index=False); pd.DataFrame(byasset).to_csv(OUT / "table_all20_oneday_by_coin.csv", index=False)
pd.DataFrame(samp).to_csv(OUT / "all20_oneday_samples.csv", index=False); pd.concat(logs).to_csv(OUT / "all20_figarch_refit_log_new6.csv", index=False)
# ---- reconciliation: my code on the 14 broad14 coins vs the existing tables ----
ex = pd.read_csv("results/har_dm_pooled_3iq.csv"); ex = ex[ex.horizon == 1]; w1 = pd.read_csv("results/extra/table_window1000.csv"); w1 = w1[w1.universe == "3iq"]
for al, tl in CELLS:
    mine = tab[(tab["sample"] == "broad14_ref") & (tab.alpha == al) & (tab["tail"] == tl)]
    e = ex[(ex.alpha == al) & (ex["tail"] == tl)].iloc[0]; r_ = mine[(mine.window == 500) & (mine.comparison == "FIGARCH_t vs HAR_RV")].iloc[0]
    recon.append(dict(check="500d FIGARCH-HAR vs results/har_dm_pooled_3iq.csv", alpha=al, tail=tl, T_mine=r_["T"], T_existing=e["T"], gap_mine=r_.mean_gap, gap_existing=e.mean_diff_fig_minus_har, p_mine=r_.p_raw, p_existing=e.p))
    e = w1[(w1.alpha == al) & (w1["tail"] == tl)].iloc[0]
    for oth, nm in (("GARCH_t", "GARCH_t"), ("HAR_RV", "HAR_RV")):
        r_ = mine[(mine.window == 1000) & (mine.comparison == f"FIGARCH_t vs {oth}")].iloc[0]
        recon.append(dict(check=f"1000d FIGARCH-{oth} vs results/extra/table_window1000.csv", alpha=al, tail=tl, T_mine=r_["T"], T_existing=e["T_pooled"], gap_mine=r_.mean_gap,
                          gap_existing=e[f"dm_vs_{nm}_w1000_mean_diff"], p_mine=r_.p_raw, p_existing=e[f"dm_vs_{nm}_w1000_p"]))
R = pd.DataFrame(recon); R["max_abs_gap_diff"] = (R.gap_mine - R.gap_existing).abs(); R["p_diff"] = (R.p_mine - R.p_existing).abs(); R.to_csv(OUT / "all20_reconciliation_oneday.csv", index=False)
if a.check:
    for x in ("BTC", "SOL", "UNI"):
        for m in ("FIGARCH_t", "GJR_t"):
            _, _, f, _ = fit_one(x, m, 500, ret[x].dropna()); s = saved(x, m, 500); k = f.index.intersection(s.index)
            print("refit check", x, m, "max rel diff sigma", float((f.loc[k, "sigma"] / s.loc[k, "sigma"] - 1).abs().max()))
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
print("elapsed %.0fs" % (time.time() - t0)); print(R.round(5).to_string(index=False))
