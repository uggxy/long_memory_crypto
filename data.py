"""Download, clean and quality-check daily prices; compute log returns. Supports several universes."""
from __future__ import annotations
import json, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd
import config

RAW = Path(__file__).parent / "data" / "raw"


def raw_dir(universe="core4") -> Path:
    return RAW if universe == "core4" else RAW / universe     # core4 keeps the original location


def download(universe="core4", start=None, end=config.END) -> pd.DataFrame:
    """Pull daily Close and Volume from Yahoo Finance; skip (and report) tickers that fail; cache with metadata."""
    import yfinance as yf
    tickers = config.UNIVERSES[universe]; start = start or config.UNIVERSE_START[universe]
    d = raw_dir(universe); d.mkdir(parents=True, exist_ok=True)
    closes, vols, failed = {}, {}, []
    for name, tk in tickers.items():
        try:
            df = yf.download(tk, start=start, end=end, auto_adjust=False, progress=False)
            if df.empty: raise RuntimeError("empty")
            if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
            closes[name], vols[name] = df["Close"], df["Volume"]
        except Exception as e:
            failed.append(f"{name} ({tk}): {e}"); print(f"!! could not download {name} ({tk}): {e}")
    if not closes: raise RuntimeError("No data downloaded for any ticker")
    px, vol = pd.DataFrame(closes), pd.DataFrame(vols)
    px.index = pd.to_datetime(px.index).tz_localize(None); vol.index = px.index
    px.to_csv(d / "prices.csv"); vol.to_csv(d / "volume.csv")
    (d / "meta.json").write_text(json.dumps({
        "source": "Yahoo Finance via yfinance", "universe": universe, "tickers": tickers, "failed": failed,
        "start": start, "end": end, "downloaded_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "yfinance_version": getattr(yf, "__version__", "?")}, indent=2))
    return px


def load_prices(universe="core4") -> pd.DataFrame:
    p = raw_dir(universe) / "prices.csv"
    if not p.exists():
        raise FileNotFoundError(f"{p} not found. Run `python run_baseline.py --download --universe {([k for k, v in config.UNIVERSE_ALIASES.items() if v == universe] or [universe])[0]}` first (or use --synthetic).")
    return pd.read_csv(p, index_col=0, parse_dates=True).loc[:config.SAMPLE_END]


def mask_known_bad(px: pd.DataFrame) -> pd.DataFrame:
    """Set prices before config.ASSET_FIRST_VALID[asset] to NaN (documented Yahoo artefacts)."""
    px = px.copy()
    for a, d0 in config.ASSET_FIRST_VALID.items():
        if a in px: px.loc[px.index < pd.Timestamp(d0), a] = np.nan
    return px


def quality_report(px: pd.DataFrame, vol: pd.DataFrame | None = None, calendar="daily") -> pd.DataFrame:
    """Gaps, bad prints, stale prices, extreme returns. Reports; does NOT silently fix."""
    rows = {}; px = mask_known_bad(px)
    for c in px:
        s = px[c].dropna()
        full = pd.date_range(s.index.min(), s.index.max(), freq="D" if calendar == "daily" else "B")
        r = np.log(s).diff().dropna()
        mad = np.median(np.abs(r - r.median())) * 1.4826
        rows[c] = {
            "first": s.index.min().date(), "last": s.index.max().date(), "n_obs": len(s),
            "missing_calendar_days": len(full.difference(s.index)),
            "nonpositive_prices": int((s <= 0).sum()), "stale_prices(r==0)": int((r == 0).sum()),
            "zero_volume_days": int((vol[c] == 0).sum()) if vol is not None and c in vol else np.nan,
            "returns_beyond_8MAD": int((np.abs(r - r.median()) > 8 * mad).sum()),
            "max_abs_logret": float(r.abs().max()),
            "ann_vol": float(r.std() * np.sqrt(365 if calendar == "daily" else 252)),
        }
    return pd.DataFrame(rows).T


def log_returns(px: pd.DataFrame, max_ffill: int = 1, common: bool = True, calendar: str = "daily") -> pd.DataFrame:
    """Log returns. common=True restricts to the window where ALL assets have prices (original behaviour);
    common=False keeps an unbalanced panel (NaN before an asset's start) so younger coins can be used once
    they have enough history. calendar='daily' reindexes to 7 days/week (crypto); 'business' keeps the native
    trading calendar (equities)."""
    px = mask_known_bad(px.sort_index())
    if calendar == "daily":
        px = px.reindex(pd.date_range(px.index.min(), px.index.max(), freq="D")).ffill(limit=max_ffill)
    else:
        px = px.dropna(how="all").ffill(limit=max_ffill)
    if common: px = px.dropna()
    r = np.log(px).diff().iloc[1:] if not common else np.log(px).diff().dropna()
    for c in config.CLIP_MAD_COINS:                       # sensitivity only (config.CLIP_MAD_COINS empty by default)
        if c in r:
            x = r[c]; med = x.median(); mad = np.median(np.abs(x.dropna() - med)) * 1.4826
            r[c] = x.clip(med - config.CLIP_MAD_K * mad, med + config.CLIP_MAD_K * mad)
    return r


def annualisation(calendar="daily") -> int:
    return 365 if calendar == "daily" else 252


def synthetic_prices(seed=0, start=config.START, end="2026-12-01", universe="core4", calendar=None) -> pd.DataFrame:
    """OFFLINE TEST DATA ONLY (GARCH-t with a common factor; later assets start later to mimic young coins).
    Never use for results."""
    rng = np.random.default_rng(seed)
    names = list(config.UNIVERSES[universe]); calendar = calendar or config.UNIVERSE_CALENDAR[universe]
    idx = pd.date_range(start, end, freq="D" if calendar == "daily" else "B"); n = len(idx)
    fac = rng.standard_t(6, n) * np.sqrt(4 / 6); out = {}
    for i, name in enumerate(names):
        w, a, b = 2e-5, 0.10, 0.88
        s2, r = np.empty(n), np.empty(n); s2[0] = w / (1 - a - b)
        for t in range(n):
            if t: s2[t] = w + a * r[t - 1] ** 2 + b * s2[t - 1]
            r[t] = np.sqrt(s2[t]) * (0.6 * fac[t] + 0.8 * rng.standard_t(6) * np.sqrt(4 / 6))
        p = pd.Series(100 * np.exp(np.cumsum(r) + 0.3 * i), index=idx)
        late = int(n * 0.12 * (i % 4)) if universe in ("3iq", "3iq_legacy") else 0     # staggered listing dates
        p.iloc[:late] = np.nan; out[name] = p
    return pd.DataFrame(out)


def load_rv(asset, path="data/raw/intraday_rv/rv.csv"):
    """Daily realised variance (sum of squared 5-minute log returns, UTC day, Binance USDT pair) for one coin; NaN if < 95% of intervals."""
    x = pd.read_csv(path, index_col=0, parse_dates=True)
    return x[asset].dropna().loc[:config.SAMPLE_END]
