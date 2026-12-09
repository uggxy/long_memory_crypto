"""Step C: multiple-testing accounting. Per universe and family: number of tests, number with raw p<0.05, number surviving Holm and
Benjamini-Hochberg (5%) applied WITHIN the family. Also adjusted p-values for the headline tests. Writes results/multiple_testing.csv and
results/multiple_testing_headline.csv. Every p-value that was produced by a test in the study is counted (one row of a results file = one test).
Primary families use the baseline (window 500) runs and the HAR_RV runs; robustness grids are separate families (they re-test the same hypotheses)."""
import glob
from pathlib import Path
import numpy as np, pandas as pd
from statsmodels.stats.multitest import multipletests
R = Path("results")
UNI = {"core4": dict(base=["core4_w500", "md_fixed_a"], port="portfolio_core4", har_dir="har_w500", har_port="har_core4", rob=["rob_*_core4", "robW_*_core4"]),
       "3iq": dict(base=["3iq_w500_3iq", "md_fixed_3iq"], port="portfolio_3iq", har_dir="har_w500_3iq", har_port="har_3iq", rob=["rob_*_3iq", "robW_*_3iq"]),
       "equity_control": dict(base=["eq_w500_equity_control", "md_fixed_equity_control"], port="portfolio_equity_control", har_dir=None, har_port=None, rob=[])}


def rd(path):
    p = R / path
    return pd.read_csv(p) if p.exists() else pd.DataFrame()


def cat(paths, name):
    out = [rd(f"{d}/{name}").assign(src=d) for d in paths]; out = [o for o in out if len(o)]
    out = [o[o.horizon == 1] if (o.src.iloc[0] in ("3iq_w500_3iq", "eq_w500_equity_control") and "horizon" in o) else o for o in out]   # stale unseeded multi-day rows dropped
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def adj(p):
    p = np.asarray(p, float); ok = np.isfinite(p); h = np.full(len(p), np.nan); b = np.full(len(p), np.nan)
    if ok.sum(): h[ok] = multipletests(p[ok], method="holm")[1]; b[ok] = multipletests(p[ok], method="fdr_bh")[1]
    return h, b


fam_rows, store = [], {}
def add(u, fam, df, col):
    if not len(df) or col not in df: return
    d = df.copy(); d = d[np.isfinite(d[col])]; h, b = adj(d[col].values); d["p_holm"], d["p_bh"] = h, b
    store[(u, fam)] = d
    fam_rows.append(dict(universe=u, family=fam, p_column=col, n_tests=len(d), n_raw_lt05=int((d[col] < .05).sum()), n_holm_lt05=int((d.p_holm < .05).sum()),
                         n_bh_lt05=int((d.p_bh < .05).sum())))


for u, c in UNI.items():
    b = cat(c["base"], "dm_fz0.csv"); add(u, "VaR FZ0 DM, per asset (FIGARCH vs each other model)", b, "p")
    add(u, "VaR FZ0 DM, pooled over assets (FIGARCH vs each other model)", cat(c["base"], "dm_fz0_pooled.csv"), "p")
    bs = cat(c["base"] + ([c["har_dir"]] if c["har_dir"] else []), "backtest_summary.csv")
    add(u, "Kupiec UC, per cell (asset x model x horizon x level x tail), incl. HAR_RV", bs, "kupiec_p")
    add(u, "Christoffersen CC, per cell (asset x model x horizon x level x tail), incl. HAR_RV", bs, "cc_p")
    if c["har_dir"]:
        hc = rd(f"har_compare_{u}.csv"); hp = rd(f"har_dm_pooled_{u}.csv")
        add(u, "VaR FZ0 DM, FIGARCH vs HAR_RV, per asset", hc, "dm_fig_vs_har_p"); add(u, "VaR FZ0 DM, FIGARCH vs HAR_RV, pooled", hp, "p")
    pt = rd(f"{c['port']}/tests.csv")
    if c["har_port"]:
        ht = rd(f"{c['har_port']}/tests.csv")
        if len(ht): ht = ht[ht.variant.str.contains("HAR_RV") | ht.vs.str.contains("HAR_RV")]; pt = pd.concat([pt.assign(src="main"), ht.assign(src="har")], ignore_index=True)
    add(u, "Portfolio Sharpe-difference bootstrap tests", pt, "d_sharpe_p")
    add(u, "Portfolio vol tests: DM on squared returns", pt, "dm_sqret_p"); add(u, "Portfolio vol tests: block-bootstrap log vol ratio", pt, "dlogvol_p")
    rob = []
    for pat in c["rob"]: rob += [x.name for x in sorted(R.glob(pat))]
    rt = cat(rob, "tests.csv")
    if len(rt):
        add(u, "Robustness grids: Sharpe-difference tests", rt, "d_sharpe_p"); add(u, "Robustness grids: vol tests (DM on squared returns)", rt, "dm_sqret_p")
        add(u, "Robustness grids: vol tests (bootstrap)", rt, "dlogvol_p")
F = pd.DataFrame(fam_rows); F.to_csv(R / "multiple_testing.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 90); pd.set_option("display.max_rows", 200)
print(F.to_string(index=False))
prim = F[~F.family.str.startswith("Robustness")]
print(f"\nTOTAL p-values/tests: {F.n_tests.sum()} (primary families {prim.n_tests.sum()}, robustness grids {F.n_tests.sum() - prim.n_tests.sum()})")

# ---- headline tests: adjusted p within their family ----
H = []
def hl(u, fam, mask_fn, label, col):
    d = store.get((u, fam))
    if d is None: return
    m = d[mask_fn(d)]
    for _, r in m.iterrows(): H.append(dict(universe=u, headline=label, raw_p=r[col], p_holm=r.p_holm, p_bh=r.p_bh, survives_holm=r.p_holm < .05, survives_bh=r.p_bh < .05, family=fam))
F1 = "VaR FZ0 DM, pooled over assets (FIGARCH vs each other model)"
hl("3iq", F1, lambda d: (d.src == "3iq_w500_3iq") & (d.horizon == 1) & (d.alpha == 0.01) & (d["tail"] == "fhs") & (d.vs == "GARCH_t"), "H1: broad14 1-day 1% FHS, FIGARCH vs GARCH (pooled DM, FZ0)", "p")
hl("3iq", F1, lambda d: (d.src == "3iq_w500_3iq") & (d.horizon == 1) & (d.alpha == 0.01) & (d["tail"] == "fhs") & (d.vs == "EGARCH_t"), "H1: broad14 1-day 1% FHS, FIGARCH vs EGARCH (pooled DM, FZ0)", "p")
H1 = "VaR FZ0 DM, FIGARCH vs HAR_RV, pooled"
for u in ("core4", "3iq"):
    hl(u, H1, lambda d: (d.horizon == 1), f"HAR: {u} 1-day, FIGARCH vs HAR_RV (pooled DM, FZ0; positive = HAR_RV better)", "p")
S = "Portfolio Sharpe-difference bootstrap tests"
for u in ("core4", "3iq", "equity_control"):
    hl(u, S, lambda d: (d.get("src", "") != "har") & (d.variant == "FIGARCH_t_scaled") & (d.vs == "LW") & (d.rule.isin(["IVOL", "MINVAR", "RP"])), f"H2: {u} FIGARCH-scaled vs LW, Sharpe (IVOL/MINVAR/RP)", "d_sharpe_p")
V = "Portfolio vol tests: DM on squared returns"
for u in ("core4", "3iq", "equity_control"):
    hl(u, V, lambda d: (d.get("src", "") != "har") & (d.variant == "FIGARCH_t_scaled") & (d.vs == "LW") & (d.rule.isin(["IVOL", "MINVAR", "RP"])), f"H2: {u} FIGARCH-scaled vs LW, realised vol (DM sq. returns; IVOL/MINVAR/RP)", "dm_sqret_p")
HD = pd.DataFrame(H); HD.to_csv(R / "multiple_testing_headline.csv", index=False)
if len(HD):
    g = HD.groupby(["universe", "headline"]).agg(n=("raw_p", "size"), raw_lt05=("raw_p", lambda s: int((s < .05).sum())), min_raw=("raw_p", "min"),
                                              min_holm=("p_holm", "min"), min_bh=("p_bh", "min"), holm_lt05=("survives_holm", "sum"), bh_lt05=("survives_bh", "sum")).round(4)
    print("\nHEADLINES\n", g.to_string())
