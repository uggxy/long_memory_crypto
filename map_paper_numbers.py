"""Map each number in the paper drafts to the saved result cells that print to it (old run) and report whether those cells' value, rounded at
the printed precision, changed in the new run. Heuristic (a number can match several cells): status 'certain' = every matching cell changed,
'possible' = some did. Usage: python map_paper_numbers.py <old results> <new results> <doc.md> <first line> <last line>"""
import re, sys, collections
from pathlib import Path
import numpy as np, pandas as pd
old, new, doc, l0, l1 = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
SKIP = {"extra", "prev_guard_v1"}
TOK = re.compile(r"[−-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|[−-]?\d+\.\d+|[−-]?\d+")
lines = doc.read_text().splitlines()
toks = []
for i in range(l0 - 1, min(l1, len(lines))):
    for m in TOK.finditer(lines[i]):
        s = m.group(0).replace("−", "-"); raw = s.replace(",", ""); pct = lines[i][m.end():m.end() + 1] == "%"
        dec = len(raw.split(".")[1]) if "." in raw else 0
        try: v = float(raw)
        except ValueError: continue
        if dec == 0 and abs(v) < 100: continue                     # small integers: too ambiguous (counts, years, levels)
        if dec == 0 and 1990 <= abs(v) <= 2030: continue           # years
        if dec <= 2 and abs(v) in (0.05, 0.01, 0.1, 0.25, 0.5, 5.0, 1.0, 10.0, 0.0, 15.0, 0.9, 0.95, 0.99): continue
        toks.append((i + 1, s, v, dec, pct, lines[i][max(0, m.start() - 50):m.end() + 25].replace("\n", " ")))
need = {(dec, round(v, dec)) for _, _, v, dec, pct, _ in toks} | {(dec, round(v / 100, dec + 2)) for _, _, v, dec, pct, _ in toks if pct}
files = []
for f in sorted(new.rglob("*.csv")):
    rel = f.relative_to(new)
    if rel.parts[0] in SKIP or f.name.startswith("forecast_") or "weights" in f.name or not (old / rel).exists(): continue
    files.append(rel)
index = collections.defaultdict(list); NEWV = {}
for rel in files:
    try: a, b = pd.read_csv(old / rel), pd.read_csv(new / rel)
    except Exception: continue
    if a.shape != b.shape or list(a.columns) != list(b.columns): continue
    for c in a.columns:
        if a[c].dtype.kind not in "fi" or b[c].dtype.kind not in "fi": continue
        av, bv = a[c].astype(float).values, b[c].astype(float).values
        for d in {k[0] for k in need}:
            ra = np.round(av, d); keys = {k[1] for k in need if k[0] == d}
            for r in np.nonzero(np.isin(ra, list(keys)))[0]:
                index[(d, float(ra[r]))].append((str(rel), int(r), c, float(av[r]), float(bv[r])))
    for dd in (2, 4):
        pass
rows = []; by_line = collections.defaultdict(list)
for k, (ln, s, v, dec, pct, ctx) in enumerate(toks):
    keys = [(dec, round(v, dec))] + ([(dec + 2, round(v / 100, dec + 2))] if pct else [])
    for key in keys:
        if index.get(key): by_line[ln].append((k, key)); break
for ln, items in by_line.items():
    fr = {k: collections.Counter((c[0], c[1]) for c in index[key]) for k, key in items}     # (file,row) candidates per token
    tot = collections.Counter(); [tot.update(set(c)) for c in fr.values()]
    for k, key in items:
        _, s, v, dec, pct, ctx = toks[k]; cells = index[key]
        co = [c for c in cells if tot[(c[0], c[1])] >= 2]; basis = "same-row co-occurrence" if co else "value only"
        cells = co or cells
        ch = [x for x in cells if round(x[4], key[0]) != round(x[3], key[0])]
        rows.append(dict(line=ln, token=s + ("%" if pct else ""), context=ctx, basis=basis, n_matching_cells=len(cells), n_changed=len(ch),
                         status="certain" if len(ch) == len(cells) else ("possible" if ch else "unchanged"),
                         examples="; ".join(f"{x[0]}[{x[1]}].{x[2]}: {x[3]:.{key[0]+2}f}->{x[4]:.{key[0]+2}f}" for x in (ch or cells)[:3])))
t = pd.DataFrame(rows); print(len(toks), "tokens checked,", len(t), "matched a cell;", t.status.value_counts().to_dict())
t.to_csv(f"results/extra/paper_number_check_{doc.stem}_{l0}_{l1}.csv", index=False)
