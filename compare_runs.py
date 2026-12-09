"""Compare two results trees (new vs previous run): every CSV present in both, numeric columns compared with a tolerance, non-numeric exactly.
  python compare_runs.py results results_prev_run [--tol 1e-9]"""
import sys, argparse
from pathlib import Path
import numpy as np, pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("new"); ap.add_argument("old"); ap.add_argument("--tol", type=float, default=1e-9); a = ap.parse_args()
new, old = Path(a.new), Path(a.old); res = []
for f in sorted(new.rglob("*.csv")):
    rel = f.relative_to(new); g = old / rel
    if "prev_guard_v1" in rel.parts: continue
    if not g.exists(): res.append((str(rel), "only_in_new", "")); continue
    try: x, y = pd.read_csv(f), pd.read_csv(g)
    except Exception as e: res.append((str(rel), "unreadable", str(e)[:40])); continue
    if rel.parts[0] in ("3iq_w500_3iq", "eq_w500_equity_control", "clip8_w500_3iq") or rel.name == "backtest_summary.csv" or rel.name == "mcs.csv" or rel.name.startswith("dm_fz0"):
        for d in (x, y):
            pass
        if "horizon" in x and "horizon" in y and rel.parts[0] in ("3iq_w500_3iq", "eq_w500_equity_control", "clip8_w500_3iq"):
            x, y = x[x.horizon == 1].reset_index(drop=True), y[y.horizon == 1].reset_index(drop=True)   # old folders also held pre-fix multi-day rows
    if x.shape != y.shape or list(x.columns) != list(y.columns): res.append((str(rel), "shape/cols differ", f"{x.shape} vs {y.shape}")); continue
    nx = x.select_dtypes(include=[np.number]).columns; mx = 0.0
    if len(nx): mx = float(np.nanmax(np.abs(x[nx].values.astype(float) - y[nx].values.astype(float)))) if len(x) else 0.0
    ox = [c for c in x.columns if c not in nx]; sdiff = int((x[ox].astype(str) != y[ox].astype(str)).sum().sum()) if ox else 0
    nandiff = int((x[nx].isna().values != y[nx].isna().values).sum()) if len(nx) else 0
    res.append((str(rel), "identical" if (mx <= a.tol and sdiff == 0 and nandiff == 0) else "DIFFERENT", f"maxabs={mx:.3g} strdiff={sdiff} nandiff={nandiff}"))
df = pd.DataFrame(res, columns=["file", "status", "detail"]); df.to_csv("/private/tmp/claude-501/s/878008495989/scratchpad/compare_runs.csv", index=False)
print(df.status.value_counts().to_string()); d = df[df.status != "identical"]
pd.set_option("display.width", 220); pd.set_option("display.max_colwidth", 70); pd.set_option("display.max_rows", 200)
print(d.to_string(index=False) if len(d) else "all compared files identical")
