"""all20 robustness universe: data download for the six NEW coins only (NEAR, APT, DOT, ICP, POL, FIL). Writes ONLY to data/raw/all20/.
Existing raw files (data/raw/3iq, data/raw/intraday, data/raw/intraday_rv) are never modified.
  python all20_fetch.py yahoo     # Yahoo daily Close/Volume -> data/raw/all20/new6_prices.csv, new6_volume.csv, new6_meta.json
  python all20_fetch.py binance   # Binance 5m klines -> data/raw/all20/intraday/<SYM>USDT/ (SHA256 verified), then build_rv -> data/raw/all20/intraday_rv_new6/
"""
import sys, json, hashlib, datetime as dt, urllib.request, urllib.error, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
NEW6 = {"NEAR": "NEAR-USD", "APT": "APT21794-USD", "DOT": "DOT-USD", "ICP": "ICP-USD", "POL": "POL28321-USD", "FIL": "FIL-USD"}
ROOT = Path("data/raw/all20")

def yahoo():
    import yfinance as yf
    closes, vols, info = {}, {}, {}
    for c, tk in NEW6.items():
        df = yf.download(tk, start="2019-01-01", progress=False, auto_adjust=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        closes[c], vols[c] = df["Close"], df["Volume"]; info[c] = dict(ticker=tk, first=str(df.index[0].date()), last=str(df.index[-1].date()), n=len(df))
        print(c, tk, info[c])
    px, vol = pd.DataFrame(closes), pd.DataFrame(vols)
    px.index = pd.to_datetime(px.index).tz_localize(None); vol.index = px.index
    px.to_csv(ROOT / "new6_prices.csv"); vol.to_csv(ROOT / "new6_volume.csv")
    (ROOT / "new6_meta.json").write_text(json.dumps(dict(source="Yahoo Finance via yfinance", tickers=NEW6, series=info, downloaded_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                                         yfinance_version=yf.__version__, note="last (partial) bar(s) after 2026-12-05 are dropped at read time by config.SAMPLE_END"), indent=1))

BASE = "https://data.binance.vision/data/spot"
def get(url):
    try:
        with urllib.request.urlopen(url, timeout=60) as r: return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404: return None
        raise
def fetch(job):
    sym, kind, tag = job; d = ROOT / "intraday" / sym; d.mkdir(parents=True, exist_ok=True)
    name = f"{sym}-5m-{tag}.zip"; f = d / name
    if f.exists(): return job, "cached"
    url = f"{BASE}/{kind}/klines/{sym}/5m/{name}"
    for _ in range(3):
        try:
            z = get(url)
            if z is None: return job, "missing"
            c = get(url + ".CHECKSUM")
            if c is not None and c.split()[0].decode() != hashlib.sha256(z).hexdigest(): continue
            f.write_bytes(z); return job, ("ok" if c is not None else "ok_nochecksum")
        except Exception: pass
    return job, "failed"
def binance():
    today = dt.date.today(); jobs = []; y, m = 2019, 1
    while (y, m) <= (today.year, today.month):
        cur = dt.date(y, m, 1) >= (today.replace(day=1) - dt.timedelta(days=1)).replace(day=1)
        for c in NEW6:
            s = c + "USDT"
            if not cur: jobs.append((s, "monthly", f"{y}-{m:02d}"))
            else:
                mend = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)).day
                for dd in range(1, (today.day if (y, m) == (today.year, today.month) else mend + 1)): jobs.append((s, "daily", f"{y}-{m:02d}-{dd:02d}"))
        m += 1
        if m == 13: y, m = y + 1, 1
    res = {}
    with ThreadPoolExecutor(12) as ex:
        for job, st in ex.map(fetch, jobs): res.setdefault((job[0], st), []).append(job[2])
    summ = {}
    for (s, st), v in sorted(res.items()): summ.setdefault(s, {})[st] = len(v)
    print(summ)
    (ROOT / "intraday_meta.json").write_text(json.dumps(dict(source="Binance public data (data.binance.vision), spot 5m klines, UTC", downloaded=str(today), counts=summ,
        failed={s: [t for (ss, st), tl in res.items() if ss == s and st == "failed" for t in tl] for s in summ}, note="USDT-quoted, not USD; SHA256 verified against .CHECKSUM"), indent=1))
    subprocess.run([sys.executable, "-I", "build_rv.py", str(ROOT / "intraday"), str(ROOT / "intraday_rv_new6")], check=True)
if __name__ == "__main__": {"yahoo": yahoo, "binance": binance}[sys.argv[1]]()
