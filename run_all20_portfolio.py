"""all20 robustness, part B: FIGARCH-scaled vs Ledoit-Wolf risk-based portfolios (IVOL, MINVAR, RP; monthly and quarterly rebalancing; 15 bps; cap 0.25; window 500; pwindow 365).
Same code path as run_portfolio.py (portfolio.py, backtests.py, models.horizon_vol). broad14 coins reuse the cached holding-period volatilities in cache/ (read only, index checked);
the six new coins are fitted and cached under results/extra/all20/cache/. Also runs the 14 coins alone as a reproduction check against results/portfolio_3iq. Writes only to results/extra/all20/."""
import time
from pathlib import Path
from all20_common import *
import portfolio as pf
t0 = time.time(); ANN = 365; WMAX = config.UNIVERSE_WMAX["all20"]; W, PW, COST = 500, config.PORT_WINDOW, config.PORT_COST_BPS
CACHE = OUT / "cache"; CACHE.mkdir(exist_ok=True); ret_all = returns()
RULES = ("IVOL", "MINVAR", "RP"); COVS = ("LW", "FIGARCH_t_scaled")


def hvol(ret, asset, ps, h, freq):
    end = ret.index[-1].date(); want = ret.index[ps]
    old = Path("cache") / f"REAL_3iq_{asset}_FIGARCH_t_w{W}_h{h}_{freq}_{end}.csv"
    if asset in B14 and old.exists():
        s = pd.read_csv(old, index_col=0, parse_dates=True).iloc[:, 0]
        if s.index.equals(want): return s, "reused"
    key = CACHE / f"REAL_all20_{asset}_FIGARCH_t_w{W}_h{h}_{freq}_{end}.csv"
    if key.exists(): return pd.read_csv(key, index_col=0, parse_dates=True).iloc[:, 0], "cached_new"
    s = models.horizon_vol(ret[asset], "FIGARCH_t", ps, window=W, horizon=h); s.to_csv(key); return s, "fitted"


def run(ret, label):
    assets = list(ret.columns); N = len(assets); Rv = ret.values; need = max(W, PW); srows, trows, info = [], [], []
    for freq in ("M", "Q"):
        pos_all = pf.rebal_positions(ret.index, freq, need); elig = {p: pf.eligible(Rv, p, need) for p in pos_all}
        pos = [p for p in pos_all if elig[p].sum() >= config.MIN_ASSETS]; h = int(round(np.median(np.diff(pos))))
        vols = pd.DataFrame(index=ret.index[pos], columns=assets, dtype=float); src = {}
        for x in assets:
            ia = assets.index(x); ps = [p for p in pos if elig[p][ia]]
            if not ps: continue
            s, how = hvol(ret, x, ps, h, freq); vols.loc[s.index, x] = s.values; src[how] = src.get(how, 0) + 1
        Wt = {(r_, v): np.zeros((len(pos), N)) for r_ in RULES for v in COVS}
        for j, p in enumerate(pos):
            ix = np.where(elig[p])[0]; k = len(ix); wmax = max(WMAX, 1 / k + 0.02); S = pf.cov_variants(Rv[p + 1 - PW: p + 1][:, ix], {"FIGARCH_t": vols.iloc[j].values[ix]})
            for r_ in RULES:
                for v in COVS: Wt[(r_, v)][j, ix] = pf.RULES[r_](S[v], wmax)
        n_reb_yr = 365 / h; rets = {}; turns = {}
        for k_, Wm in Wt.items():
            r, turn = pf.run_backtest(ret, pos, Wm, COST); rets[k_], turns[k_] = r, turn; mt = pf.metrics(r, turn, n_reb_yr, ann=ANN)
            srows.append(dict(universe=label, freq=freq, hold_days=h, rule=k_[0], cov=k_[1], n_days=len(r), start=str(r.index[0].date()), n_rebalances=len(pos), **mt,
                              avg_w_new6=float(sum(Wm[:, assets.index(c)].mean() for c in NEW6 if c in assets))))
        for r_ in RULES:
            r1, r2 = rets[(r_, "FIGARCH_t_scaled")], rets[(r_, "LW")]; dmS, dmP = bt.dm_test(r1.values ** 2, r2.values ** 2); dS, lo, hi, pS = bt.sharpe_diff_bootstrap(r1.values, r2.values, ANN)
            trows.append(dict(universe=label, freq=freq, rule=r_, d_ann_vol=r1.std() * ANN ** .5 - r2.std() * ANN ** .5, dm_sqret_stat=dmS, dm_sqret_p=dmP, d_sharpe=dS, d_sharpe_lo=lo, d_sharpe_hi=hi, d_sharpe_p=pS))
        info.append(dict(universe=label, freq=freq, hold_days=h, n_rebalances=len(pos), first_rebalance=str(ret.index[pos[0]].date()), eligible_min=int(min(elig[p].sum() for p in pos)),
                         eligible_max=int(max(elig[p].sum() for p in pos)), vol_sources=str(src)))
    return pd.DataFrame(srows), pd.DataFrame(trows), pd.DataFrame(info)


S20, T20, I20 = run(ret_all, "all20"); S14, T14, I14 = run(ret_all.drop(columns=NEW6), "broad14_ref")
# ---- reproduction check against the existing broad14 portfolio results ----
ex_s = pd.read_csv("results/portfolio_3iq/portfolio_results.csv"); ex_t = pd.read_csv("results/portfolio_3iq/tests.csv"); rec = []
for _, r in S14.iterrows():
    e = ex_s[(ex_s.freq == r.freq) & (ex_s.rule == r.rule) & (ex_s["cov"] == r["cov"])].iloc[0]
    rec.append(dict(freq=r.freq, rule=r.rule, cov=r["cov"], **{f"{k}_diff": abs(r[k] - e[k]) for k in ("sharpe", "ann_vol", "cvar95", "ann_turnover")}))
for _, r in T14.iterrows():
    e = ex_t[(ex_t.freq == r.freq) & (ex_t.rule == r.rule) & (ex_t.variant == "FIGARCH_t_scaled") & (ex_t.vs == "LW")].iloc[0]
    rec.append(dict(freq=r.freq, rule=r.rule, cov="test FIGARCH-LW", **{f"{k}_diff": abs(r[k] - e[k]) for k in ("d_sharpe", "d_sharpe_p", "dm_sqret_p", "dm_sqret_stat")}))
REC = pd.DataFrame(rec); REC.to_csv(OUT / "all20_reconciliation_portfolio.csv", index=False)
# ---- assemble the output table ----
def wide(S, T):
    a = S[S["cov"] == "LW"].set_index(["universe", "freq", "rule"]); b = S[S["cov"] == "FIGARCH_t_scaled"].set_index(["universe", "freq", "rule"]); t = T.set_index(["universe", "freq", "rule"])
    o = pd.DataFrame({"n_days": a.n_days, "start": a.start, "n_rebalances": a.n_rebalances, "hold_days": a.hold_days})
    for k in ("sharpe", "ann_vol", "cvar95", "ann_turnover"): o[f"{k}_LW"] = a[k]; o[f"{k}_FIGARCH_scaled"] = b[k]
    o["avg_w_new6_LW"] = a.avg_w_new6; o["avg_w_new6_FIGARCH_scaled"] = b.avg_w_new6
    return o.join(t).reset_index()
TAB = pd.concat([wide(S20, T20), wide(S14, T14)], ignore_index=True)
for col, nm in (("d_sharpe_p", "sharpe"), ("dm_sqret_p", "dm")):          # Holm / BH within 2 families of 6 tests (3 rules x 2 frequencies), all20 only
    m = TAB.universe == "all20"; h_, b_ = adjust(TAB.loc[m, col]); TAB.loc[m, f"{col}_holm"] = h_; TAB.loc[m, f"{col}_bh"] = b_
TAB["family_size"] = np.where(TAB.universe == "all20", 6, np.nan)
TAB.to_csv(OUT / "table_all20_portfolio.csv", index=False); pd.concat([I20, I14]).to_csv(OUT / "all20_portfolio_schedule.csv", index=False)
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 50)
print("elapsed %.0fs" % (time.time() - t0)); print(I20.to_string(index=False)); print("max reproduction diff:", REC.drop(columns=["freq", "rule", "cov"]).max().max())
print(TAB[["universe", "freq", "rule", "sharpe_LW", "sharpe_FIGARCH_scaled", "ann_vol_LW", "ann_vol_FIGARCH_scaled", "cvar95_LW", "cvar95_FIGARCH_scaled", "d_sharpe", "d_sharpe_p", "d_sharpe_p_holm", "d_sharpe_p_bh", "dm_sqret_p", "dm_sqret_p_holm", "dm_sqret_p_bh"]].round(4).to_string(index=False))
