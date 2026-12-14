"""Sensitivity of the cumulative FZ0 results to the 2026-12-04 crash day (all 14 coins fell 12-20%, RV and returns verified complete).
Reads the same daily pooled differences as run_extra_cumulative.py. Writes results/extra/table_cumulative_fz0_sensitivity_dec2026.csv."""
import numpy as np, pandas as pd
exec(open("run_extra_cumulative.py").read().split("res, rows, series")[0])
D4, D5 = pd.Timestamp("2026-12-04"), pd.Timestamp("2026-12-05"); rows = []
for U in SRC:
    P, _ = daily(U)
    for (al, tl, comp), s in P.items():
        for lab, drop in (("all days", []), ("drop 2026-12-04", [D4]), ("drop 2026-12-05", [D5]), ("drop 2026-12-04 and 2026-12-05", [D4, D5])):
            x = s.drop([d for d in drop if d in s.index]); st, p = bt.dm_test(x.values, np.zeros(len(x)))
            rows.append(dict(universe=U, comparison=f"FIGARCH_t minus {comp}", alpha=al, tail=tl, sample=lab, T=len(x), cum_total=x.sum(), dm_p=p))
        rows.append(dict(universe=U, comparison=f"FIGARCH_t minus {comp}", alpha=al, tail=tl, sample="daily difference on 2026-12-04", T=1, cum_total=s.get(D4, np.nan), dm_p=np.nan))
t = pd.DataFrame(rows); t.to_csv(OUT / "table_cumulative_fz0_sensitivity_dec2026.csv", index=False)
print(t.pivot_table(index=["universe", "comparison", "alpha", "tail"], columns="sample", values=["cum_total", "dm_p"]).round(3).to_string())
