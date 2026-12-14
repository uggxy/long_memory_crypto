"""Shared code for the all20 robustness universe. Everything is written to results/extra/all20/; no existing result file is read for writing.
broad14 coins reuse the saved forecasts (500-day: results/3iq_w500_3iq + results/har_w500_3iq; 1,000-day: results/extra/window1000_forecasts/3iq);
only the six new coins are fitted. Same settings as the main pipeline (rolling window, 20-day refit, Student-t + FHS, causal fit guard, alphas 5%/1%)."""
from pathlib import Path
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from statsmodels.stats.multitest import multipletests
import config, data, models, hygarch as H, backtests as bt
np.random.seed(0)
OUT = Path("results/extra/all20"); OUT.mkdir(parents=True, exist_ok=True)
NEW6 = ["NEAR", "APT", "DOT", "ICP", "POL", "FIL"]; B14 = list(config.UNIVERSES["3iq"]); ALL20 = B14 + NEW6
MODS = ["FIGARCH_t", "GARCH_t", "GJR_t", "HAR_RV"]; CELLS = [(a, t) for a in config.ALPHAS for t in config.TAILS]
RVP = "data/raw/all20/intraday_rv/rv.csv"


def returns(): return data.log_returns(data.load_prices("all20"), common=False, calendar="daily")


def rv_of(asset): return data.load_rv(asset, RVP)


def saved(asset, model, window):
    if window == 500: d = Path("results") / ("har_w500_3iq" if model == "HAR_RV" else "3iq_w500_3iq")
    else: d = Path("results/extra/window1000_forecasts/3iq")
    p = d / f"forecast_{asset}_{model}_h1.csv"
    return pd.read_csv(p, index_col=0, parse_dates=True) if p.exists() else None


def fit_one(asset, model, window, r):
    """One coin x model rolling forecast (same code path as run_extra_window1000.py). Returns (asset, model, frame, parameter log)."""
    if model == "HAR_RV": return asset, model, models.forecast(r, "HAR_RV", window=window, refit_every=config.REFIT_EVERY, rv=rv_of(asset)), []
    b, s = H.build_spec(model); f, log = H.forecast_logged(r, b, s, window=window); return asset, model, f, log


def get_forecasts(window, ret, jobs=10, recompute=()):
    """Frames for every coin that qualifies at this window. broad14 coins: saved files; new coins (and any in `recompute`): fitted and saved under OUT/forecasts/w<window>/."""
    F, logs, todo = {}, [], []
    elig = [x for x in ALL20 if ret[x].notna().sum() >= window + 250]
    for x in elig:
        for m in MODS:
            f = None if (x in NEW6 or x in recompute) else saved(x, m, window)
            if f is None: todo.append((x, m))
            else: F[(x, m)] = f
    out = Parallel(n_jobs=jobs, verbose=0)(delayed(fit_one)(x, m, window, ret[x].dropna()) for x, m in todo)
    d = OUT / "forecasts" / f"w{window}"; d.mkdir(parents=True, exist_ok=True)
    for x, m, f, log in out:
        F[(x, m)] = f; f.to_csv(d / f"forecast_{x}_{m}_h1.csv")
        for r_ in log: logs.append(dict(asset=x, model=m, window=window, **r_))
    return F, pd.DataFrame(logs), elig


def common_index(frames):
    idx = None
    for f in frames:
        i = f.index[f["sigma"].notna()]; idx = i if idx is None else idx.intersection(i)
    return idx


def loss(f, r, al, tl, idx):
    return pd.Series(bt.fz0(r.reindex(idx).values, f.loc[idx, f"VaR_{al}_{tl}"].values, f.loc[idx, f"ES_{al}_{tl}"].values, al), index=idx)


def pooled_dm(Ld):
    """Equal-weighted average over coins (available that day) of the per-date loss differential, then one DM test (as run_dm_fz0.py / run_har_compare.py)."""
    D = pd.DataFrame(Ld).mean(axis=1).dropna(); st, p = bt.dm_test(D.values, np.zeros(len(D)))
    return dict(T=len(D), start=str(D.index[0].date()), mean_diff=D.mean(), dm_stat=st, p=p)


def adjust(p):
    p = np.asarray(p, float); return multipletests(p, method="holm")[1], multipletests(p, method="fdr_bh")[1]
