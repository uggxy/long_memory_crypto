"""Supplementary item 2: a second long-memory model at one day, HYGARCH(1,d,1) with Student-t innovations (hygarch.py; R/rugarch is not
available on this machine). Same 500-day window, 20-day refit, both tails, both alphas, causal fit guard (plus non-negative ARCH(inf) weights).
Compared on the common sample of the five models with FIGARCH_t, GARCH_t, GJR_t and HAR_RV (all read from the saved main runs).
Writes only to results/extra/: table_second_long_memory.csv (per model), table_second_long_memory_dm.csv (pooled DM + Holm/BH).
  python run_extra_second_lm.py --jobs 10"""
import argparse, time
import numpy as np, pandas as pd
from extra_common import *
ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=10); a = ap.parse_args()
OTH = ["FIGARCH_t", "GARCH_t", "GJR_t", "HAR_RV"]; ALL = ["HYGARCH_t"] + OTH
rows, dm, diag, t0 = [], [], [], time.time()
for U in ("core4", "3iq"):
    F, LOG, ret, ass = run_all(U, ["HYGARCH_t"], 500, a.jobs, save_dir=OUT / "hygarch_forecasts"); LOG.to_csv(OUT / f"hygarch_refit_log_{U}.csv", index=False)
    S = {(x, m): (F[(x, m)] if m == "HYGARCH_t" else read_saved(U, x, m)) for x in ass for m in ALL}
    idx = {x: common_index([S[(x, m)] for m in ALL]) for x in ass}; ass = [x for x in ass if len(idx[x]) > 100]
    acc = LOG[LOG.accepted]
    diag.append(dict(universe=U, n_refits=len(LOG), accepted_share=len(acc) / len(LOG), hy_mean=acc.hy.mean(), hy_median=acc.hy.median(), share_hy_at_boundary_ge_0_99=(acc.hy >= 0.99).mean(),
                     share_hy_lt_0_5=(acc.hy < 0.5).mean(), d_mean=acc.d.mean(), d_sd=acc.d.std(), replaced_share_forecasts=float(np.mean([F[(x, "HYGARCH_t")].loc[idx[x], "replaced"].mean() for x in ass]))))
    for al, tl in CELLS:
        L = {m: {x: loss(S[(x, m)], ret[x].dropna(), al, tl).reindex(idx[x]).dropna() for x in ass} for m in ALL}
        for m in ALL:
            st = pd.DataFrame([asset_stats(S[(x, m)], ret[x].dropna(), idx[x], al, tl) for x in ass])
            rows.append(dict(universe=U, alpha=al, tail=tl, model=m, n_assets=len(ass), T_mean=np.mean([len(idx[x]) for x in ass]), mean_fz0=st.fz0.mean(), mean_hit_rate=st.hit.mean(),
                             n_kupiec_reject_5pct=int((st.kupiec_p < .05).sum()), n_cc_reject_5pct=int((st.cc_p < .05).sum()),
                             replaced_share=float(np.mean([S[(x, m)].loc[idx[x], "replaced"].mean() for x in ass])) if m != "HAR_RV" else float(np.mean([S[(x, m)].loc[idx[x], "replaced"].mean() for x in ass]))))
        for o in OTH:
            r_ = pooled_dm(L["HYGARCH_t"], L[o]); dm.append(dict(universe=U, alpha=al, tail=tl, comparison=f"HYGARCH_t vs {o}", n_assets=len(ass), **r_))
tab = pd.DataFrame(rows); dmt = adjust(pd.DataFrame(dm)); dd = pd.DataFrame(diag)
tab.to_csv(OUT / "table_second_long_memory.csv", index=False); dmt.to_csv(OUT / "table_second_long_memory_dm.csv", index=False); dd.to_csv(OUT / "table_second_long_memory_hygarch_diagnostics.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
print("elapsed %.0fs" % (time.time() - t0)); print(dd.round(3).to_string(index=False)); print(tab.round(4).to_string(index=False)); print(dmt.round(4).to_string(index=False))
