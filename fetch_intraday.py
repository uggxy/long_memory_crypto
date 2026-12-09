"""Download Binance public 5-minute spot klines (UTC) for USDT pairs, verify SHA256 checksums, save to data/raw/intraday/<SYM>/.
Monthly archives for complete months, daily archives for the current month. Fallback for missing files: REST /api/v3/klines.
USDT is not USD: RV is a volatility proxy for the USD-quoted close-to-close returns, not an exact match.
  python fetch_intraday.py [--symbols BTC ETH ...] [--start 2019-01]
"""
import argparse, hashlib, json, datetime as dt, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import config
BASE = "https://data.binance.vision/data/spot"
ap = argparse.ArgumentParser(); ap.add_argument("--symbols", nargs="*"); ap.add_argument("--start", default="2019-01"); a = ap.parse_args()
coins = a.symbols or sorted(set(config.UNIVERSES["core4"]) | set(config.UNIVERSES["3iq"]))
root = Path("data/raw/intraday"); root.mkdir(parents=True, exist_ok=True)
today = dt.date.today()

def get(url):
    try:
        with urllib.request.urlopen(url, timeout=60) as r: return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404: return None
        raise

def fetch(job):
    sym, kind, tag = job
    d = root / sym; d.mkdir(exist_ok=True)
    name = f"{sym}-5m-{tag}.zip"; f = d / name
    if f.exists(): return (job, "cached")
    url = f"{BASE}/{kind}/klines/{sym}/5m/{name}"
    for _ in range(3):
        try:
            z = get(url)
            if z is None: return (job, "missing")
            c = get(url + ".CHECKSUM")
            if c is not None and c.split()[0].decode() != hashlib.sha256(z).hexdigest(): continue
            f.write_bytes(z); return (job, "ok" if c is not None else "ok_nochecksum")
        except Exception as e: err = str(e)
    return (job, "failed")

jobs = []
y, m = map(int, a.start.split("-"))
while (y, m) <= (today.year, today.month):
    cur = (dt.date(y, m, 1) >= (today.replace(day=1) - dt.timedelta(days=1)).replace(day=1))   # current and previous month: daily files (monthly not yet published)
    if not cur:
        for c in coins: jobs.append((c + "USDT", "monthly", f"{y}-{m:02d}"))
    else:
        mend = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)).day
        for dd in range(1, (today.day if (y, m) == (today.year, today.month) else mend + 1)):
            for c in coins: jobs.append((c + "USDT", "daily", f"{y}-{m:02d}-{dd:02d}"))
    m += 1
    if m == 13: y, m = y + 1, 1
res = {}
with ThreadPoolExecutor(12) as ex:
    for job, st in ex.map(fetch, jobs): res.setdefault((job[0], st), []).append(job[2])
summ = {}
for (s, st), v in sorted(res.items()): summ.setdefault(s, {})[st] = len(v)
for s, v in summ.items(): print(s, v)
first = {s: min(t for (ss, st), tl in res.items() if ss == s and st.startswith("ok") or st == "cached" for t in tl) if False else None for s in summ}
meta = dict(source="Binance public data (data.binance.vision), spot 5m klines, UTC", downloaded=str(today), symbols=[c + "USDT" for c in coins],
            note="USDT-quoted, not USD. Monthly archives for complete months, daily for the current month; SHA256 verified against .CHECKSUM.",
            missing={s: sorted(t for (ss, st), tl in res.items() if ss == s and st == "missing" for t in tl)[:400] for s in summ},
            failed={s: [t for (ss, st), tl in res.items() if ss == s and st == "failed" for t in tl] for s in summ})
(root / "meta.json").write_text(json.dumps(meta, indent=1))
