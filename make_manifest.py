"""Write results/manifest.json: SHA256 of every raw data file (and of each intraday symbol directory as a whole), Python/package versions,
the key config values, and the list of result folders with their spec_log command lines. Run after the pipeline; keep with the paper."""
import hashlib, json, platform, sys, datetime as dt
from pathlib import Path
import config
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
raw = Path("data/raw"); files = {}
for f in sorted(raw.rglob("*")):
    if f.is_file() and "intraday" in f.parts and f.suffix == ".zip": continue
    if f.is_file(): files[str(f)] = dict(sha256=sha(f), bytes=f.stat().st_size)
dirs = {}
for d in sorted((raw / "intraday").glob("*USDT")):
    h = hashlib.sha256()
    for z in sorted(d.glob("*.zip")): h.update(z.name.encode()); h.update(sha(z).encode())
    dirs[d.name] = dict(files=len(list(d.glob("*.zip"))), combined_sha256=h.hexdigest())
import importlib.metadata as md
pk = {x: md.version(x) for x in ("numpy", "pandas", "scipy", "arch", "statsmodels", "scikit-learn", "joblib") if x}
cfg = {k: getattr(config, k) for k in ("WINDOW", "REFIT_EVERY", "ALPHAS", "TAILS", "EWMA_LAMBDA", "SIGMA_FLOOR_MULT", "SIGMA_CAP_MULT", "STATIONARITY_TOL", "EGARCH_ALPHA_RULE", "PORT_COST_BPS", "PORT_WINDOW", "UNIVERSES", "UNIVERSE_WMAX", "CLIP_MAD_COINS")}
runs = [json.loads(l) for l in open("results/spec_log.jsonl")]
json.dump(dict(created_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), python=sys.version, platform=platform.platform(), packages=pk, config=cfg,
               raw_files=files, intraday_symbol_dirs=dirs, n_logged_runs=len(runs)), open("results/manifest.json", "w"), indent=1, default=str)
print(len(files), "raw files,", len(dirs), "intraday dirs,", len(runs), "logged runs ->", "results/manifest.json")
