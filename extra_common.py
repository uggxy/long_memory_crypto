"""Shared helpers for the supplementary analyses (results/extra/). Reuses the main-run code: models.forecast / hygarch.forecast_logged
(same fit guard), backtests.fz0 / dm_test / kupiec_uc / christoffersen_cc, and statsmodels multipletests as in run_har_extra.py."""
from pathlib import Path
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from statsmodels.stats.multitest import multipletests
import config, data, models, hygarch as H, backtests as bt

np.random.seed(0)
OUT = Path("results/extra"); OUT.mkdir(parents=True, exist_ok=True)
CELLS = [(a, t) for a in config.ALPHAS for t in config.TAILS]
BASE = {"core4": dict(arch="core4_w500", har="har_w500"), "3iq": dict(arch="3iq_w500_3iq", har="har_w500_3iq")}


def returns(U): return data.log_returns(data.load_prices(U), common=False, calendar=config.UNIVERSE_CALENDAR[U])


def assets_of(U, ret, window):
    har = Path("results") / BASE[U]["har"]
    return [x for x in ret.columns if (har / f"forecast_{x}_HAR_RV_h1.csv").exists() and ret[x].notna().sum() >= window + 250]


def run_one(U, asset, model, window, ret_s):
    """One asset x model rolling forecast. Returns (asset, model, frame, parameter log)."""
    if model == "HAR_RV":
        return asset, model, models.forecast(ret_s, "HAR_RV", window=window, refit_every=config.REFIT_EVERY, rv=data.load_rv(asset)), []
    if model == "HYGARCH_t":
        f, log = H.forecast_logged(ret_s, H.build_hy, H.stationary_hy, window=window)
    else:
        b, s = H.build_spec(model); f, log = H.forecast_logged(ret_s, b, s, window=window)
    return asset, model, f, log


def run_all(U, model_list, window, jobs, save_dir=None):
    ret = returns(U); ass = assets_of(U, ret, window)
    out = Parallel(n_jobs=jobs, verbose=0)(delayed(run_one)(U, x, m, window, ret[x].dropna()) for x in ass for m in model_list)
    F, LOG = {}, []
    for x, m, f, log in out:
        F[(x, m)] = f
        for r in log: LOG.append(dict(universe=U, asset=x, model=m, window=window, **r))
        if save_dir is not None:
            d = Path(save_dir) / U; d.mkdir(parents=True, exist_ok=True); f.to_csv(d / f"forecast_{x}_{m}_h1.csv")
    return F, pd.DataFrame(LOG), ret, ass


def read_saved(U, asset, model):
    d = Path("results") / (BASE[U]["har"] if model == "HAR_RV" else BASE[U]["arch"])
    return pd.read_csv(d / f"forecast_{asset}_{model}_h1.csv", index_col=0, parse_dates=True)


def loss(f, r, al, tl):
    ok = f["sigma"].notna() & r.reindex(f.index).notna(); idx = f.index[ok]
    return pd.Series(bt.fz0(r.reindex(idx).values, f.loc[idx, f"VaR_{al}_{tl}"].values, f.loc[idx, f"ES_{al}_{tl}"].values, al), index=idx)


def common_index(frames):
    idx = None
    for f in frames:
        i = f.index[f["sigma"].notna()]; idx = i if idx is None else idx.intersection(i)
    return idx


def pooled_dm(L_ref, L_oth):
    """Equal-weighted average over assets of the per-date loss differential (ref - other), then one DM test (as run_dm_fz0.py)."""
    D = pd.DataFrame({x: L_ref[x] - L_oth[x] for x in L_ref}).mean(axis=1).dropna()
    st, p = bt.dm_test(D.values, np.zeros(len(D)))
    return dict(T=len(D), start=D.index[0].date(), mean_diff=D.mean(), dm_stat=st, p=p)


def adjust(df, pcol="p", prefix=""):
    df = df.copy(); p = df[pcol].values
    df[prefix + "p_holm"] = multipletests(p, method="holm")[1]; df[prefix + "p_bh"] = multipletests(p, method="fdr_bh")[1]
    df["family_size"] = len(df); return df


def asset_stats(f, r, idx, al, tl):
    v, e = f.loc[idx, f"VaR_{al}_{tl}"].values, f.loc[idx, f"ES_{al}_{tl}"].values; rr = r.reindex(idx).values
    h = bt.hits(rr, v)
    return dict(fz0=bt.fz0(rr, v, e, al).mean(), hit=h.mean(), kupiec_p=bt.kupiec_uc(h, al)[1], cc_p=bt.christoffersen_cc(h, al)[1])
