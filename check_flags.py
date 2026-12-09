"""Step E: check every flagged Yahoo value (returns beyond 8 MAD, stale prices, missing days) for HBAR, AVAX, XRP against the Binance USDT
daily close (last 5-minute close of the UTC day). Decision rule, fixed in advance:
  * return beyond 8 MAD: DATA ERROR if |yahoo log return - binance log return| > 0.10 (10 log points) on that date;
  * stale price (return == 0): DATA ERROR if the Binance |log return| that day > 0.02;
  * missing day / no Binance coverage (date before the pair was listed): UNVERIFIABLE, not masked;
  * otherwise CONFIRMED REAL (large move present in Binance too), kept.
Writes results/data_flags.csv and data/raw/price_masks.json (dates to set to NaN: the Yahoo CLOSE of the flagged date)."""
import json
import numpy as np, pandas as pd
import data
COINS = ["HBAR", "AVAX", "XRP"]; TH_RET, TH_STALE = 0.10, 0.02
px = data.mask_known_bad(data.load_prices("3iq")); bn = pd.read_csv("data/raw/intraday_rv/close_utc.csv", index_col=0, parse_dates=True)
rows, masks = [], {}
for c in COINS:
    s = px[c].dropna(); r = np.log(s).diff().dropna(); mad = np.median(np.abs(r - r.median())) * 1.4826
    b = bn[c].dropna() if c in bn else pd.Series(dtype=float); br = np.log(b).diff()
    def look(d):
        prev = d - pd.Timedelta(days=1)
        return (float(br[d]) if d in br.index and np.isfinite(br[d]) and prev in b.index else np.nan, float(b[d]) if d in b.index else np.nan)
    for d in r.index[(np.abs(r - r.median()) > 8 * mad)]:
        bret, bcl = look(d); diff = abs(r[d] - bret) if np.isfinite(bret) else np.nan
        verdict = "UNVERIFIABLE (no Binance data)" if not np.isfinite(bret) else ("DATA ERROR" if diff > TH_RET else "CONFIRMED REAL")
        rows.append(dict(coin=c, date=d.date(), flag=">8MAD", yahoo_close=s[d], binance_close=bcl, yahoo_ret=r[d], binance_ret=bret, abs_diff=diff, verdict=verdict))
        if verdict == "DATA ERROR": masks.setdefault(c, []).append(str(d.date()))
    for d in r.index[r == 0]:
        bret, bcl = look(d)
        verdict = "UNVERIFIABLE (no Binance data)" if not np.isfinite(bret) else ("DATA ERROR" if abs(bret) > TH_STALE else "CONFIRMED REAL (flat on Binance too)")
        rows.append(dict(coin=c, date=d.date(), flag="stale", yahoo_close=s[d], binance_close=bcl, yahoo_ret=0.0, binance_ret=bret, abs_diff=abs(bret) if np.isfinite(bret) else np.nan, verdict=verdict))
        if verdict == "DATA ERROR": masks.setdefault(c, []).append(str(d.date()))
    full = pd.date_range(s.index.min(), s.index.max(), freq="D"); miss = full.difference(s.index)
    if len(miss):
        inb = [d for d in miss if d in b.index]
        rows.append(dict(coin=c, date=f"{miss.min().date()}..{miss.max().date()}", flag=f"missing {len(miss)} days", yahoo_close=np.nan, binance_close=np.nan, yahoo_ret=np.nan,
                         binance_ret=np.nan, abs_diff=np.nan, verdict=f"UNVERIFIABLE: {len(inb)} of {len(miss)} missing days have Binance data (pair listed {b.index.min().date()})"))
df = pd.DataFrame(rows); df.to_csv("results/data_flags.csv", index=False); json.dump(masks, open("data/raw/price_masks.json", "w"), indent=1)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(df.round(4).to_string(index=False)); print("\nverdicts:\n", df.groupby(["coin", "verdict"]).size()); print("\nmasks:", masks)
