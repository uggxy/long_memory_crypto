"""Is the long memory real or spurious?  GPH estimates of d on |returns|, rolling d, and a break-adjusted check.

Idea (Diebold & Inoue 2001; Granger & Hyung 2004): level shifts in volatility generate apparent long memory.
We detect variance breaks with the ICSS algorithm (Inclan & Tiao 1994) using the Sanso-Arago-Carrion kernel-
corrected statistic, divide |r| by its segment mean, and re-estimate d. If d collapses, FIGARCH's edge is
suspect; if it survives, the memory is not just breaks. Caveat: breaks are detected in-sample (full sample).

  python diagnostics.py --universe core4         python diagnostics.py --synthetic
"""
import argparse
from pathlib import Path
import numpy as np, pandas as pd
import config, data

def gph(x, power=0.5):
    """Geweke-Porter-Hudak log-periodogram estimate of the memory parameter d; returns (d, se)."""
    x = np.asarray(x, float); x = x[np.isfinite(x)]; x = x - x.mean(); n = len(x); m = int(n ** power)
    lam = 2 * np.pi * np.arange(1, m + 1) / n
    I = np.abs(np.fft.fft(x)[1:m + 1]) ** 2 / (2 * np.pi * n)
    reg = np.log(4 * np.sin(lam / 2) ** 2); X = np.c_[np.ones(m), reg]
    b = np.linalg.lstsq(X, np.log(I), rcond=None)[0]
    return -b[1], np.pi / np.sqrt(24 * m)

def _lrv(e, L):
    T = len(e); g0 = e @ e / T; s = g0
    for l in range(1, L + 1): s += 2 * (1 - l / (L + 1)) * (e[l:] @ e[:-l] / T)
    return s

def icss(a, crit=1.358, min_seg=30):
    """Iterated cumulative sums of squares with a long-run-variance (kernel) correction. Returns sorted break indices."""
    a = np.asarray(a, float); breaks = set()
    def stat(seg):
        T = len(seg); e = seg ** 2 - np.mean(seg ** 2); C = np.cumsum(seg ** 2); G = (C - np.arange(1, T + 1) / T * C[-1])
        s = np.sqrt(max(_lrv(e, int(T ** (1 / 3))), 1e-30)); D = np.abs(G) / (np.sqrt(T) * s); return int(np.argmax(D)), D.max()
    def rec(lo, hi):
        if hi - lo < 2 * min_seg: return
        k, d = stat(a[lo:hi])
        if d > crit and min_seg <= k < (hi - lo - min_seg):
            breaks.add(lo + k + 1); rec(lo, lo + k + 1); rec(lo + k + 1, hi)
    rec(0, len(a)); return sorted(breaks)

def adjust(absr, brk):
    out = absr.copy(); edges = [0] + list(brk) + [len(absr)]
    for lo, hi in zip(edges[:-1], edges[1:]): out[lo:hi] = absr[lo:hi] / absr[lo:hi].mean()
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--universe", default="core4", type=config.universe_arg, metavar=config.UNIVERSE_CHOICES, help=config.UNIVERSE_HELP); ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--roll", type=int, default=500); ap.add_argument("--tag", default="diagnostics"); a = ap.parse_args()
    cal = config.UNIVERSE_CALENDAR[a.universe]
    px = data.synthetic_prices(universe=a.universe, start=config.UNIVERSE_START[a.universe]) if a.synthetic else data.load_prices(a.universe)
    ret = data.log_returns(px, common=False, calendar=cal)
    out = Path("results") / (a.tag + ("_SYNTHETIC" if a.synthetic else "") + f"_{a.universe}"); out.mkdir(parents=True, exist_ok=True)
    rows, rolls = [], {}
    for c in ret.columns:
        r = ret[c].dropna()
        if len(r) < 600: continue
        ab = np.abs(r.values); d, se = gph(ab); brk = icss(r.values - r.values.mean()); da, sea = gph(adjust(ab, brk))
        rows.append(dict(asset=c, n=len(r), d_abs=d, se=se, n_breaks=len(brk), d_abs_break_adjusted=da, share_of_d_kept=da / d if d > 0 else np.nan,
                         break_dates=",".join(str(r.index[b].date()) for b in brk[:8])))
        rolls[c] = pd.Series([gph(ab[i - a.roll:i])[0] for i in range(a.roll, len(ab), 30)], index=r.index[a.roll::30][:len(range(a.roll, len(ab), 30))])
    df = pd.DataFrame(rows); df.to_csv(out / "memory_diagnostics.csv", index=False); pd.DataFrame(rolls).to_csv(out / "rolling_d.csv")
    pd.set_option("display.width", 200); print(df.round(3).to_string(index=False))
    print("\nReading: d in (0, 0.5) = stationary long memory. If 'share_of_d_kept' is small, apparent long memory is largely due to variance breaks.")
