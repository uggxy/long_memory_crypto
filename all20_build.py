"""all20: assemble the combined raw inputs (broad14 files are COPIED, never modified) and run the data checks for the six new coins.
Writes data/raw/all20/{prices.csv,volume.csv,meta.json,intraday_rv/*} and results/extra/all20/{data_crosscheck_new6.csv,all20_coin_samples_pre.csv}."""
import json
from pathlib import Path
import numpy as np, pandas as pd
import config, data
R = Path("data/raw"); A = R / "all20"; OUT = Path("results/extra/all20"); OUT.mkdir(parents=True, exist_ok=True)
NEW6 = ["NEAR", "APT", "DOT", "ICP", "POL", "FIL"]; B14 = list(config.UNIVERSES["3iq"])
cap = lambda d: d.loc[:config.SAMPLE_END]
# ---- prices / volume: broad14 (existing file) + new six (downloaded 2026-12-14), cut at SAMPLE_END ----
p14, v14 = pd.read_csv(R / "3iq/prices.csv", index_col=0, parse_dates=True), pd.read_csv(R / "3iq/volume.csv", index_col=0, parse_dates=True)
p6, v6 = pd.read_csv(A / "new6_prices.csv", index_col=0, parse_dates=True), pd.read_csv(A / "new6_volume.csv", index_col=0, parse_dates=True)
px, vol = cap(pd.concat([p14, p6], axis=1))[B14 + NEW6], cap(pd.concat([v14, v6], axis=1))[B14 + NEW6]
px.to_csv(A / "prices.csv"); vol.to_csv(A / "volume.csv")
(A / "meta.json").write_text(json.dumps(dict(universe="all20", tickers=config.UNIVERSES["all20"], sample_end=config.SAMPLE_END,
    sources={"broad14": "data/raw/3iq/prices.csv (Yahoo, downloaded 2026-12-06)", "new6": "data/raw/all20/new6_prices.csv (Yahoo, downloaded 2026-12-14)"},
    masks=dict(FIL="prices before 2020-10-15 ignored (pre-launch)", POL="series starts 2024-09-13 (first Binance POLUSDT day, MATIC->POL migration); Yahoo history before is MATIC")), indent=1))
# ---- RV: broad14 columns copied, six new columns appended ----
(A / "intraday_rv").mkdir(exist_ok=True)
for f in ("rv", "n_intervals", "close_utc"):
    a = pd.read_csv(R / f"intraday_rv/{f}.csv", index_col=0, parse_dates=True); b = pd.read_csv(A / f"intraday_rv_new6/{f}.csv", index_col=0, parse_dates=True)
    b = b.rename(columns=lambda c: c)                      # columns already coin symbols
    cap(pd.concat([a, b[NEW6]], axis=1)).to_csv(A / f"intraday_rv/{f}.csv", index_label="date")
# ---- Yahoo vs Binance cross-check (same check as broad14: daily log return, Yahoo close vs Binance 23:55 UTC close) ----
cl = pd.read_csv(A / "intraday_rv/close_utc.csv", index_col=0, parse_dates=True); rows = []
for c in NEW6:
    y = np.log(data.mask_known_bad(px)[c].dropna()).diff().dropna(); b = np.log(cl[c].dropna()).diff().dropna()
    j = pd.concat([y, b], axis=1, join="inner").dropna(); j.columns = ["yahoo", "binance"]; d = (j.yahoo - j.binance).abs()
    rows.append(dict(coin=c, n_overlap=len(j), corr=j.corr().iloc[0, 1], mean_abs_diff_pp=100 * d.mean(), p99_abs_diff_pp=100 * d.quantile(.99), max_abs_diff_pp=100 * d.max(),
                     n_gt_2pp=int((d > 0.02).sum()), date_of_max=str(d.idxmax().date())))
cc = pd.DataFrame(rows); cc.to_csv(OUT / "data_crosscheck_new6.csv", index=False); pd.set_option("display.width", 250); print(cc.round(4).to_string(index=False))
# ---- sample table ----
ret = data.log_returns(data.load_prices("all20"), common=False, calendar="daily"); q = data.quality_report(px, vol, "daily"); rv = pd.read_csv(A / "intraday_rv/rv.csv", index_col=0, parse_dates=True)
rows = []
for c in B14 + NEW6:
    r = ret[c].dropna(); span = pd.date_range(r.index[0], r.index[-1], freq="D")
    row = dict(coin=c, group="new" if c in NEW6 else "broad14", yahoo_ticker=config.UNIVERSES["all20"][c], first_return=r.index[0].date(), last_return=r.index[-1].date(), n_returns=len(r),
               missing_days=len(span.difference(r.index)), flagged_returns_8MAD=int(q.loc[c, "returns_beyond_8MAD"]), stale_returns=int(q.loc[c, "stale_prices(r==0)"]),
               rv_valid_days=int(rv[c].dropna().loc[:config.SAMPLE_END].shape[0]), rv_first=str(rv[c].dropna().index[0].date()))
    for w in (500, 1000):
        ok = len(r) >= w + 250
        row[f"enters_w{w}"] = ok; row[f"first_oos_w{w}"] = str(r.index[w].date()) if (ok and len(r) > w) else ""
        row[f"n_oos_w{w}"] = len(r) - w if ok else 0
    rows.append(row)
S = pd.DataFrame(rows); S.to_csv(OUT / "all20_coin_samples_pre.csv", index=False); print(S[S.group == "new"].T.to_string())
