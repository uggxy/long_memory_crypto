"""Compare every CSV under results/ (excluding the unchanged-by-design power runs) between the pre-cut backup and the new run. Prints files with changes and,
for numeric columns, the number of cells that differ at a given decimal precision. Usage: python compare_old_new.py <old results dir> <new results dir>"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
old, new = Path(sys.argv[1]), Path(sys.argv[2]); rows = []
for f in sorted(new.rglob("*.csv")):
    rel = f.relative_to(new)
    if rel.parts[0] in ("extra", "prev_guard_v1"): continue
    g = old / rel
    if not g.exists(): rows.append(dict(file=str(rel), status="new file")); continue
    try: a, b = pd.read_csv(g), pd.read_csv(f)
    except pd.errors.EmptyDataError: rows.append(dict(file=str(rel), status="same" if g.read_bytes() == f.read_bytes() else "changed (empty file)")); continue
    if a.shape != b.shape or list(a.columns) != list(b.columns): rows.append(dict(file=str(rel), status=f"shape {a.shape}->{b.shape}")); continue
    num = [c for c in a.columns if a[c].dtype.kind in "fi" and b[c].dtype.kind in "fi"]
    tx = [c for c in a.columns if c not in num]
    n_txt = int(sum((a[c].astype(str) != b[c].astype(str)).sum() for c in tx))
    d = {p: int((~np.isclose(a[num].astype(float).round(p).values, b[num].astype(float).round(p).values, rtol=0, atol=1e-12, equal_nan=True)).sum()) for p in (6, 3, 2)} if num else {6: 0, 3: 0, 2: 0}
    rows.append(dict(file=str(rel), status="same" if (d[6] == 0 and n_txt == 0) else "changed", cells=a.size, text_diff=n_txt, diff_1e6=d[6], diff_3dp=d[3], diff_2dp=d[2]))
t = pd.DataFrame(rows); t.to_csv("results/extra/old_vs_new_csv_changes.csv", index=False)
print(t.status.value_counts().to_string()); pd.set_option("display.width", 200); pd.set_option("display.max_rows", 400)
print(t[t.status != "same"].groupby(t.file.str.split("/").str[0]).size().to_string())
