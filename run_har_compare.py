"""HAR_RV vs FIGARCH_t vs GARCH_t on the COMMON SAMPLE (dates where HAR_RV, FIGARCH_t and GARCH_t all have a forecast), per asset x horizon
x level x tail: FZ0, hit rate, Kupiec / Christoffersen CC p-values, DM (FIGARCH vs HAR_RV on FZ0, negative = FIGARCH better; per asset and
pooled over assets with an equal-weighted loss differential), and a 90% Model Confidence Set over ALL models on the common sample of all of them.
Outputs: results/har_compare_<universe>.csv (per asset), har_table_<universe>.csv (aggregate), har_mcs_<universe>.csv, har_dm_pooled_<universe>.csv"""
import argparse, re
from pathlib import Path
import numpy as np, pandas as pd
import config, data, backtests as bt
ap = argparse.ArgumentParser(); ap.add_argument("--universe", required=True, type=config.universe_arg, metavar=config.UNIVERSE_CHOICES, help=config.UNIVERSE_HELP); ap.add_argument("--har", default=None); a = ap.parse_args()
U = a.universe
SRC = {"core4": {1: "core4_w500", 5: "md_fixed_a", 10: "md_fixed_a"}, "3iq": {1: "3iq_w500_3iq", 5: "md_fixed_3iq", 10: "md_fixed_3iq"}}[U]   # multi-day: reproducible (seeded) reruns
HAR = Path("results") / (a.har or ("har_w500" if U == "core4" else "har_w500_3iq"))
ret = data.log_returns(data.load_prices(U), common=False, calendar=config.UNIVERSE_CALENDAR[U])
assets = [x for x in ret.columns if (HAR / f"forecast_{x}_HAR_RV_h1.csv").exists()]


def read(asset, m, h):
    d = HAR if m == "HAR_RV" else Path("results") / SRC[h]
    f = d / f"forecast_{asset}_{m}_h{h}.csv"
    if not f.exists(): return None
    f = pd.read_csv(f, index_col=0, parse_dates=True); return f[f["sigma"].notna()]


rows, mcs_rows, pooled_rows = [], [], []
for h in (1, 5, 10):
    for al in config.ALPHAS:
        for tl in config.TAILS:
            diffs = {}
            for x in assets:
                F = {m: read(x, m, h) for m in ("HAR_RV", "FIGARCH_t", "GARCH_t")}
                if any(v is None for v in F.values()): continue
                idx = F["HAR_RV"].index.intersection(F["FIGARCH_t"].index).intersection(F["GARCH_t"].index)
                if len(idx) < 50: continue
                rr = ret[x].dropna().reindex(idx) if h == 1 else F["HAR_RV"].loc[idx, "ret_h"]
                L, row = {}, dict(universe=U, asset=x, horizon=h, alpha=al, tail=tl, T=len(idx), common_start=idx[0].date())
                for m, f in F.items():
                    v, e = f.loc[idx, f"VaR_{al}_{tl}"].values, f.loc[idx, f"ES_{al}_{tl}"].values
                    hh = bt.hits(rr.values, v); L[m] = pd.Series(bt.fz0(rr.values, v, e, al), index=idx)
                    row.update({f"fz0_{m}": L[m].mean(), f"hit_{m}": hh.mean(), f"kupiec_p_{m}": bt.kupiec_uc(hh, al)[1], f"cc_p_{m}": bt.christoffersen_cc(hh, al)[1]})
                st, p = bt.dm_test(L["FIGARCH_t"].values, L["HAR_RV"].values); row.update(dm_fig_vs_har=st, dm_fig_vs_har_p=p)
                st, p = bt.dm_test(L["FIGARCH_t"].values, L["GARCH_t"].values); row.update(dm_fig_vs_garch=st, dm_fig_vs_garch_p=p)
                rows.append(row); diffs[x] = L["FIGARCH_t"] - L["HAR_RV"]
                # MCS over all models on the common sample of all available models
                allm = {m: read(x, m, h) for m in config.MODELS + ["GAS_t", "MS_var", "HAR_RV"]}; allm = {m: f for m, f in allm.items() if f is not None}
                Ls = {}
                for m, f in allm.items():
                    ix = f.index; r_ = ret[x].dropna().reindex(ix) if h == 1 else f["ret_h"]
                    Ls[m] = pd.Series(bt.fz0(r_.values, f[f"VaR_{al}_{tl}"].values, f[f"ES_{al}_{tl}"].values, al), index=ix)
                Ls = pd.DataFrame(Ls).dropna()
                if len(Ls) >= 100:
                    pv, ins = bt.mcs(Ls, alpha=0.10, B=500)
                    mcs_rows.append(dict(universe=U, asset=x, horizon=h, alpha=al, tail=tl, T=len(Ls), start=Ls.index[0].date(), n_models=Ls.shape[1], mcs_set=",".join(ins),
                                         har_in=("HAR_RV" in ins), figarch_in=("FIGARCH_t" in ins), garch_in=("GARCH_t" in ins), fz0_har=Ls["HAR_RV"].mean(), fz0_figarch=Ls["FIGARCH_t"].mean()))
            if len(diffs) >= 2:
                D = pd.DataFrame(diffs).mean(axis=1).dropna(); st, p = bt.dm_test(D.values, np.zeros(len(D)))
                pooled_rows.append(dict(universe=U, horizon=h, alpha=al, tail=tl, n_assets=len(diffs), T=len(D), start=D.index[0].date(), mean_diff_fig_minus_har=D.mean(), dm_stat=st, p=p))
R = pd.DataFrame(rows); R.to_csv(f"results/har_compare_{U}.csv", index=False)
M = pd.DataFrame(mcs_rows); M.to_csv(f"results/har_mcs_{U}.csv", index=False)
P = pd.DataFrame(pooled_rows); P.to_csv(f"results/har_dm_pooled_{U}.csv", index=False)
g = R.groupby(["horizon", "alpha", "tail"])
T = g.agg(n_assets=("asset", "count"), T_min=("T", "min"), start_latest=("common_start", "max"),
          fz0_HAR=("fz0_HAR_RV", "mean"), fz0_FIGARCH=("fz0_FIGARCH_t", "mean"), fz0_GARCH=("fz0_GARCH_t", "mean"),
          kup_rej_HAR=("kupiec_p_HAR_RV", lambda s: int((s < .05).sum())), kup_rej_FIG=("kupiec_p_FIGARCH_t", lambda s: int((s < .05).sum())), kup_rej_GARCH=("kupiec_p_GARCH_t", lambda s: int((s < .05).sum())),
          cc_rej_HAR=("cc_p_HAR_RV", lambda s: int((s < .05).sum())), cc_rej_FIG=("cc_p_FIGARCH_t", lambda s: int((s < .05).sum())), cc_rej_GARCH=("cc_p_GARCH_t", lambda s: int((s < .05).sum())),
          fig_beats_har=("dm_fig_vs_har", lambda s: int((s < 0).sum())), dm_sig_fig_better=("dm_fig_vs_har_p", lambda s: 0)).reset_index()
T["dm_sig_fig_better"] = [int(((R.horizon == r.horizon) & (R.alpha == r.alpha) & (R["tail"] == r.tail) & (R.dm_fig_vs_har_p < .05) & (R.dm_fig_vs_har < 0)).sum()) for r in T.itertuples()]
T["dm_sig_har_better"] = [int(((R.horizon == r.horizon) & (R.alpha == r.alpha) & (R["tail"] == r.tail) & (R.dm_fig_vs_har_p < .05) & (R.dm_fig_vs_har > 0)).sum()) for r in T.itertuples()]
T = T.merge(P[["horizon", "alpha", "tail", "dm_stat", "p"]].rename(columns={"dm_stat": "pooled_dm_fig_vs_har", "p": "pooled_p"}), on=["horizon", "alpha", "tail"], how="left")
T.insert(0, "universe", U); T.to_csv(f"results/har_table_{U}.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 50)
print(T.round(4).to_string(index=False))
print("\nMCS (HAR_RV / FIGARCH_t / GARCH_t in the 90% set), share of cells:", M.groupby("horizon")[["har_in", "figarch_in", "garch_in"]].mean().round(2).to_dict("index"), "cells:", len(M))
