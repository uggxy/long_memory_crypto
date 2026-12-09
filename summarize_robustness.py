"""Collects the portfolio robustness runs into results/robustness_summary.csv and prints the main comparisons.
Comparison of interest: FIGARCH_t_scaled minus the static baseline (LW; 'sample' for MINCVAR) and minus GARCH_t_scaled."""
import pandas as pd, numpy as np
from pathlib import Path
R = Path("results"); pd.set_option("display.width", 230); pd.set_option("display.max_rows", 500)
cfg = {("core4", "base w500"): "portfolio_core4", ("core4", "vol window 750"): "rob_w750_core4", ("core4", "vol window 1000"): "rob_w1000_core4",
       ("core4", "excl 2022-05..12"): "rob_excl2022_core4", ("3iq", "base w500"): "portfolio_3iq", ("3iq", "vol window 750"): "rob_w750_3iq",
       ("3iq", "vol window 1000"): "rob_w1000_3iq", ("3iq", "excl 2022-05..12"): "rob_excl2022_3iq"}
for c in "BTC ETH XRP SOL ADA LINK AVAX XLM SUI HBAR LTC BCH UNI AAVE".split(): cfg[("3iq", f"drop {c}")] = f"rob_drop_{c}_3iq"
# weekly (W) robustness grid: same configurations, separate runs (tags robW_*); base W: portfolio_3iq/W, robW_base (core4)
cfgW = {("core4", "base w500"): "robW_base_core4", ("core4", "vol window 750"): "robW_w750_core4", ("core4", "vol window 1000"): "robW_w1000_core4",
        ("core4", "excl 2022-05..12"): "robW_excl2022_core4", ("3iq", "base w500"): "portfolio_3iq", ("3iq", "vol window 750"): "robW_w750_3iq",
        ("3iq", "vol window 1000"): "robW_w1000_3iq", ("3iq", "excl 2022-05..12"): "robW_excl2022_3iq"}
for c in "BTC ETH XRP SOL ADA LINK AVAX XLM SUI HBAR LTC BCH UNI AAVE".split(): cfgW[("3iq", f"drop {c}")] = f"robW_drop_{c}_3iq"
rows = []
for (u, name), d in list(cfg.items()) + [(k, v) for k, v in cfgW.items() if k[1] != "base w500" or k[0] == "core4"]:
    f = R / d / "portfolio_results.csv"
    if not f.exists(): print("MISSING", d); continue
    p = pd.read_csv(f)
    for (fr, rule), g in p.groupby(["freq", "rule"]):
        if rule == "EW": continue
        if d.startswith("robW") or d == "portfolio_3iq" and False: pass
        base = "sample" if rule == "MINCVAR" else "LW"
        gi = g.set_index("cov")
        if "FIGARCH_t_scaled" not in gi.index or base not in gi.index: continue
        fg, b, ga = gi.loc["FIGARCH_t_scaled"], gi.loc[base], gi.loc["GARCH_t_scaled"]
        rows.append(dict(universe=u, config=name, freq=fr, rule=rule, sharpe_base=b.sharpe, sharpe_fig=fg.sharpe, d_sharpe_vs_base=fg.sharpe - b.sharpe,
                         d_sharpe_vs_garch=fg.sharpe - ga.sharpe, d_vol=fg.ann_vol - b.ann_vol, d_cvar95=fg.cvar95 - b.cvar95, d_maxdd=fg.max_dd - b.max_dd,
                         turn_ratio=fg.ann_turnover / b.ann_turnover))
df = pd.DataFrame(rows); df.to_csv(R / "robustness_summary.csv", index=False)
for u in ("core4", "3iq"):
    x = df[(df.universe == u) & (df.rule.isin(["IVOL", "MINVAR", "RP"]))]
    print(f"\n=== {u}: FIGARCH-scaled minus LW, Sharpe difference (IVOL / MINVAR / RP)")
    t = x.pivot_table(index="config", columns=["freq", "rule"], values="d_sharpe_vs_base").round(3); print(t.to_string())
    y = x[x.config != "base w500"]
    print(f"sign: FIGARCH > LW in {(y.d_sharpe_vs_base > 0).sum()} of {len(y)} robustness cells; mean {y.d_sharpe_vs_base.mean():.3f}; "
          f"CVaR95 lower in {(y.d_cvar95 < -1e-4).sum()}, higher in {(y.d_cvar95 > 1e-4).sum()}; vol lower in {(y.d_vol < 0).sum()}")
    z = x[x.config.str.startswith("drop")]
    print("drop-one range of d_sharpe by freq/rule:"); print(z.groupby(["freq", "rule"]).d_sharpe_vs_base.agg(["min", "median", "max"]).round(3).to_string())
    z2 = df[(df.universe == u) & (df.rule.isin(["IVOL", "MINVAR", "RP"])) & df.config.str.startswith("drop")]
    if len(z2): print("FIGARCH vs GARCH Sharpe diff across drops: min/median/max", round(z2.d_sharpe_vs_garch.min(), 3), round(z2.d_sharpe_vs_garch.median(), 3), round(z2.d_sharpe_vs_garch.max(), 3))
    else: print("(no drop-one runs for this universe: core4 needs >= 4 coins per rebalance)")
# cost robustness from cost curves (base w500)
print("\n=== cost robustness (base w500): Sharpe of FIGARCH-scaled minus baseline")
for u, d in (("core4", "portfolio_core4"), ("3iq", "portfolio_3iq")):
    c = pd.read_csv(R / d / "cost_curve.csv"); out = []
    for (fr, rule), g in c.groupby(["freq", "rule"]):
        if rule == "EW": continue
        base = "sample" if rule == "MINCVAR" else "LW"
        a = g[g["cov"] == "FIGARCH_t_scaled"].set_index("cost_bps").sharpe; b = g[g["cov"] == base].set_index("cost_bps").sharpe
        out.append(pd.Series((a - b), name=(fr, rule)))
    print(f"-- {u}"); print(pd.DataFrame(out).round(3)[[0, 10, 15, 50, 100]].to_string())
