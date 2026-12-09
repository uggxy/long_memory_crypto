"""Supplementary: short-memory realised-variance comparators (HAR_DW, AR1_RV) against FIGARCH_t and HAR_RV, ONE-DAY forecasts only.

Common sample = dates where FIGARCH_t, GARCH_t, HAR_RV, HAR_DW and AR1_RV all have a forecast (this equals the HAR_RV common sample used in
run_har_compare.py; the script asserts that T matches har_compare_<universe>.csv). Loss = FZ0. Pooled Diebold-Mariano: equal-weighted loss
differential across assets, Newey-West (backtests.dm_test); differential = FZ0(comparator) - FZ0(reference), negative = comparator better.
Supplementary family (separate from multiple_testing.csv): per universe, the 4 level x tail cells x {HAR_DW, AR1_RV} x {FIGARCH_t, HAR_RV}
= 16 two-sided tests; Holm and Benjamini-Hochberg within the universe (primary), and across both universes (32 tests, sensitivity).

Usage: python run_har_extra.py
Writes (new files only): results/har_extra_cells.csv, har_extra_fz0.csv, har_extra_beats.csv, har_extra_dm_pooled.csv, har_extra_replaced.csv
"""
from pathlib import Path
import numpy as np, pandas as pd
from statsmodels.stats.multitest import multipletests
import config, data, backtests as bt

R = Path("results")
DIRS = {"core4": dict(base="core4_w500", har="har_w500", extra="har_extra_w500"),
        "3iq": dict(base="3iq_w500_3iq", har="har_w500_3iq", extra="har_extra_w500_3iq")}
SRC = {"FIGARCH_t": "base", "GARCH_t": "base", "HAR_RV": "har", "HAR_DW": "extra", "AR1_RV": "extra"}
MODELS = ["FIGARCH_t", "HAR_RV", "HAR_DW", "AR1_RV"]
NEW = ["HAR_DW", "AR1_RV"]


def read(U, asset, m):
    f = R / DIRS[U][SRC[m]] / f"forecast_{asset}_{m}_h1.csv"
    if not f.exists(): return None
    f = pd.read_csv(f, index_col=0, parse_dates=True); return f[f["sigma"].notna()]


cells, pooled, repl = [], [], []
for U in DIRS:
    ret = data.log_returns(data.load_prices(U), common=False, calendar=config.UNIVERSE_CALENDAR[U])
    ref = pd.read_csv(R / f"har_compare_{U}.csv"); assets = sorted(ref.asset.unique())
    for al in config.ALPHAS:
        for tl in config.TAILS:
            diffs = {}
            for x in assets:
                F = {m: read(U, x, m) for m in set(MODELS) | {"GARCH_t"}}
                assert all(v is not None for v in F.values()), (U, x)
                idx = F["FIGARCH_t"].index
                for f in F.values(): idx = idx.intersection(f.index)
                T_ref = int(ref[(ref.asset == x) & (ref.horizon == 1) & (ref.alpha == al) & (ref["tail"] == tl)]["T"].iloc[0])
                assert len(idx) == T_ref, f"common sample differs from HAR_RV's for {U} {x}: {len(idx)} vs {T_ref}"
                rr = ret[x].dropna().reindex(idx); row = dict(universe=U, asset=x, alpha=al, tail=tl, T=len(idx), common_start=idx[0].date()); L = {}
                for m in MODELS:
                    v, e = F[m].loc[idx, f"VaR_{al}_{tl}"].values, F[m].loc[idx, f"ES_{al}_{tl}"].values
                    L[m] = pd.Series(bt.fz0(rr.values, v, e, al), index=idx); hh = bt.hits(rr.values, v)
                    row.update({f"fz0_{m}": L[m].mean(), f"hit_{m}": hh.mean(), f"kupiec_p_{m}": bt.kupiec_uc(hh, al)[1], f"cc_p_{m}": bt.christoffersen_cc(hh, al)[1]})
                cells.append(row); diffs[x] = L
            for m in NEW:
                for refm in ("FIGARCH_t", "HAR_RV"):
                    D = pd.DataFrame({x: L[m] - L[refm] for x, L in diffs.items()}).mean(axis=1).dropna()
                    st, p = bt.dm_test(D.values, np.zeros(len(D)))
                    pooled.append(dict(universe=U, alpha=al, tail=tl, comparator=m, reference=refm, n_assets=len(diffs), T=len(D), mean_diff=D.mean(), dm_stat=st, p=p))
    for m in NEW:
        for x in assets:
            f = read(U, x, m); repl.append(dict(universe=U, asset=x, model=m, n=len(f), replaced_share=float(f["replaced"].mean()), nonconverged_share=float(1 - f["converged"].mean())))

C = pd.DataFrame(cells); C.to_csv(R / "har_extra_cells.csv", index=False)
P = pd.DataFrame(pooled)
for col, grp in (("p_holm", ["universe"]), ("p_bh", ["universe"])):
    P[col] = np.nan
    for _, ix in P.groupby(grp).groups.items():
        P.loc[ix, col] = multipletests(P.loc[ix, "p"], method="holm" if col == "p_holm" else "fdr_bh")[1]
P["p_holm_all"] = multipletests(P.p, method="holm")[1]; P["p_bh_all"] = multipletests(P.p, method="fdr_bh")[1]
P.to_csv(R / "har_extra_dm_pooled.csv", index=False)
pd.DataFrame(repl).to_csv(R / "har_extra_replaced.csv", index=False)

# mean FZ0 per universe x level x tail (+ overall), and beats-FIGARCH counts
rows = []
for U, g in C.groupby("universe"):
    for (al, tl), h in list(g.groupby(["alpha", "tail"])) + [(("all", "all"), g)]:
        rows.append(dict(universe=U, alpha=al, tail=tl, n_cells=len(h), **{f"fz0_{m}": h[f"fz0_{m}"].mean() for m in MODELS}))
Z = pd.DataFrame(rows); Z.to_csv(R / "har_extra_fz0.csv", index=False)
b = []
for U, g in C.groupby("universe"):
    for m in MODELS[1:]:
        b.append(dict(universe=U, model=m, n_cells=len(g), beats_FIGARCH=int((g[f"fz0_{m}"] < g["fz0_FIGARCH_t"]).sum()),
                      beats_HAR_RV=(int((g[f"fz0_{m}"] < g["fz0_HAR_RV"]).sum()) if m != "HAR_RV" else np.nan),
                      kupiec_rej=int((g[f"kupiec_p_{m}"] < .05).sum()), cc_rej=int((g[f"cc_p_{m}"] < .05).sum())))
    b.append(dict(universe=U, model="FIGARCH_t", n_cells=len(g), beats_FIGARCH=np.nan, beats_HAR_RV=int((g["fz0_FIGARCH_t"] < g["fz0_HAR_RV"]).sum()),
                  kupiec_rej=int((g["kupiec_p_FIGARCH_t"] < .05).sum()), cc_rej=int((g["cc_p_FIGARCH_t"] < .05).sum())))
B = pd.DataFrame(b); B.to_csv(R / "har_extra_beats.csv", index=False)

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print("MEAN FZ0 (common sample; lower is better)"); print(Z.round(4).to_string(index=False))
print("\nCELLS WHERE EACH MODEL HAS LOWER FZ0 (asset x level x tail cells)"); print(B.to_string(index=False))
print("\nPOOLED DM (differential = comparator - reference; negative = comparator better)")
print(P.assign(mean_diff=P.mean_diff.round(4), dm_stat=P.dm_stat.round(2), p=P.p.round(4), p_holm=P.p_holm.round(3), p_bh=P.p_bh.round(3), p_holm_all=P.p_holm_all.round(3), p_bh_all=P.p_bh_all.round(3)).drop(columns=["n_assets"]).to_string(index=False))
print("\nreplaced shares:", pd.DataFrame(repl).groupby(["universe", "model"]).replaced_share.max().round(4).to_dict())
