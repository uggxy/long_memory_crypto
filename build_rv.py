"""Build daily realised variance from Binance 5m klines. Self-contained (run with python -I):
  python -I build_rv.py <intraday_dir> <out_dir>
RV_t = sum of squared 5-minute log returns inside UTC day t (return = log close_t / close_{t-5min}; the first bar of a day uses the
previous day's last close when that bar exists). A day is NaN if fewer than 95% of 288 intervals (274) have a valid return.
Outputs: rv.csv (daily RV), n_intervals.csv, close_utc.csv (last 5m close of the UTC day), missing_days.csv (per coin summary).
USDT is not USD: these are USDT-pair quotes."""
import sys, zipfile, io, csv, glob, os
import numpy as np, pandas as pd
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
rv, nn, cl, rep = {}, {}, {}, []
for d in sorted(glob.glob(os.path.join(src, "*USDT"))):
    sym = os.path.basename(d)[:-4]; parts = []
    for f in sorted(glob.glob(os.path.join(d, "*.zip"))):
        with zipfile.ZipFile(f) as z:
            for n in z.namelist():
                df = pd.read_csv(io.BytesIO(z.read(n)), header=None, usecols=[0, 4])
                df = df[pd.to_numeric(df[0], errors="coerce").notna()].astype(float)
                parts.append(df)
    df = pd.concat(parts).drop_duplicates(0).sort_values(0)
    t = df[0].values
    unit = np.where(t > 1e14, 1e6, 1e3)                 # microseconds from 2025, milliseconds before
    ts = pd.to_datetime((t / unit * 1e9).astype("int64"), unit="ns")
    s = pd.Series(df[4].values, index=ts)
    s = s[~s.index.duplicated()]
    lr = np.log(s).diff()
    ok = (s.index.to_series().diff() == pd.Timedelta("5min")) & (s > 0)
    lr = lr.where(ok)
    day = s.index.normalize()
    g = pd.DataFrame({"r2": lr.values ** 2, "valid": lr.notna().values}, index=day)
    daily_rv = g["r2"].groupby(level=0).sum(min_count=1); cnt = g["valid"].groupby(level=0).sum()
    daily_rv = daily_rv.where(cnt >= 274)
    rv[sym], nn[sym] = daily_rv, cnt
    cl[sym] = s.groupby(day).last()
    cal = pd.date_range(daily_rv.index.min(), daily_rv.index.max(), freq="D")
    bad = cal[~cal.isin(daily_rv.dropna().index)]
    rep.append(dict(coin=sym, first_day=cal[0].date(), last_day=cal[-1].date(), calendar_days=len(cal), valid_days=int(daily_rv.notna().sum()),
                    missing_days=len(bad), missing_share=len(bad) / len(cal), days_no_data=int((~cal.isin(cnt.index)).sum()),
                    days_partial=int(((cnt > 0) & (cnt < 274)).sum()), missing_after_first_full_month=len(bad[bad >= cal[0] + pd.Timedelta(days=31)])))
pd.DataFrame(rv).to_csv(os.path.join(out, "rv.csv"), index_label="date"); pd.DataFrame(nn).to_csv(os.path.join(out, "n_intervals.csv"), index_label="date")
pd.DataFrame(cl).to_csv(os.path.join(out, "close_utc.csv"), index_label="date")
r = pd.DataFrame(rep); r.to_csv(os.path.join(out, "missing_days.csv"), index=False)
print(r.to_string(index=False))
