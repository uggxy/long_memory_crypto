import pandas as pd, numpy as np
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
out = []
for u in ("core4", "3iq"):
    p = pd.read_csv(f"results/har_{u}/portfolio_results.csv"); t = pd.read_csv(f"results/har_{u}/tests.csv")
    for (fr, rule), g in p.groupby(["freq", "rule"]):
        if rule in ("EW",): continue
        base = "sample" if rule == "MINCVAR" else "LW"; gi = g.set_index("cov")
        r = dict(universe=u, freq=fr, rule=rule)
        for nm, k in (("base", base), ("FIG", "FIGARCH_t_scaled"), ("GARCH", "GARCH_t_scaled"), ("HAR", "HAR_RV_scaled")):
            r.update({f"sharpe_{nm}": gi.loc[k].sharpe, f"vol_{nm}": gi.loc[k].ann_vol, f"cvar95_{nm}": gi.loc[k].cvar95, f"ret_{nm}": gi.loc[k].ann_ret})
        tt = t[(t.freq == fr) & (t.rule == rule)].set_index(["variant", "vs"])
        for nm, key in (("HAR_vs_base", ("HAR_RV_scaled", base)), ("FIG_vs_HAR", ("FIGARCH_t_scaled", "HAR_RV_scaled")), ("FIG_vs_base", ("FIGARCH_t_scaled", base))):
            if key in tt.index: r[f"dSharpe_p_{nm}"] = tt.loc[key].d_sharpe_p; r[f"dSharpe_{nm}"] = tt.loc[key].d_sharpe; r[f"dvol_p_{nm}"] = tt.loc[key].dm_sqret_p
        out.append(r)
D = pd.DataFrame(out); D.to_csv("results/har_portfolio_table.csv", index=False)
cols = ["universe", "freq", "rule", "sharpe_base", "sharpe_FIG", "sharpe_HAR", "vol_base", "vol_FIG", "vol_HAR", "cvar95_base", "cvar95_FIG", "cvar95_HAR", "dSharpe_FIG_vs_HAR", "dSharpe_p_FIG_vs_HAR", "dvol_p_FIG_vs_HAR"]
print(D[cols].round(3).to_string(index=False))
x = D[D.rule.isin(["IVOL", "MINVAR", "RP"])]
for u in ("core4", "3iq"):
    y = x[x.universe == u]; print(u, "cells", len(y), "| HAR Sharpe > FIG:", (y.sharpe_HAR > y.sharpe_FIG).sum(), "| HAR > base:", (y.sharpe_HAR > y.sharpe_base).sum(), "| FIG > base:", (y.sharpe_FIG > y.sharpe_base).sum(),
          "| HAR vol < FIG vol:", (y.vol_HAR < y.vol_FIG).sum(), "| HAR cvar better than FIG (less negative?)", (y.cvar95_HAR > y.cvar95_FIG).sum(), "| p<.05 FIG vs HAR sharpe:", (y.dSharpe_p_FIG_vs_HAR < .05).sum())
