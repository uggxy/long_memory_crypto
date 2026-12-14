all20 robustness universe (results/extra/all20/)
================================================
all20 = the 14 broad14 coins (internal key "3iq") + NEAR, APT, DOT, ICP, POL, FIL, i.e. all 20 CoinDesk 20 constituents (weights dated 12 March 2025; hindsight/survivorship choice, as for broad14).
Sample ends 2026-12-05 (config.SAMPLE_END). Nothing outside results/extra/all20/ (and the new raw folder data/raw/all20/) was written or re-run; existing result files are byte-identical
(see manifest.json, compared before/after).

Code changes (additive only): config.py (all20 entries in UNIVERSES/START/CALENDAR/WMAX; ASSET_FIRST_VALID gains FIL and POL, which exist in no other universe), make_manifest.py (hashes data/raw/all20/intraday/*USDT).
Scripts: all20_fetch.py (downloads), all20_build.py (assembly + checks), all20_common.py, run_all20_oneday.py (part A), run_all20_portfolio.py (part B).

Data (data/raw/all20/)
  Yahoo daily close, downloaded 2026-12-14 (yfinance), tickers: NEAR-USD, APT21794-USD, DOT-USD, ICP-USD, POL28321-USD, FIL-USD. broad14 prices/RV are COPIED from the existing files (downloaded 2026-12-06).
  Binance Vision 5-minute spot klines for <COIN>USDT (SHA256 verified), RV built with build_rv.py (>=274 of 288 intervals per day).
  POL: Yahoo's POL series contains MATIC history before the migration. The POL series starts on 2024-09-13 (first Binance POLUSDT day; first return 2024-09-14). Nothing is stitched.
  FIL: Yahoo prices before 2020-10-15 (Filecoin mainnet / Binance listing) are pre-launch quotes and are ignored (same treatment as AAVE before 2020-10-03).
  Yahoo-vs-Binance daily return cross-check: data_crosscheck_new6.csv (99th percentile gap <= 1.35 pp, same range as broad14; largest single gaps DOT 18.6 pp and ICP 6.8 pp on 2021-06-15, not removed).

Part A: one-day forecasts (table_all20_oneday.csv, table_all20_oneday_by_coin.csv)
  Models FIGARCH_t, GARCH_t, GJR_t, HAR_RV; rolling window 500 and 1,000 days, 20-day refit, Student-t and FHS, causal fit guard, alphas 5%/1%, FZ0 loss. A coin enters a window only with >= window+250 returns.
  Each coin is evaluated on the dates where all four models have a forecast. Pooled DM: equal-weighted over the coins available each day, Newey-West floor(T^(1/3)) lags; mean_gap = FIGARCH minus other (negative = FIGARCH better).
  Samples: all20 (all coins), new6 (new coins only), broad14_ref (the 14 coins, same code; reproduces results/har_dm_pooled_3iq.csv and results/extra/table_window1000.csv exactly, see all20_reconciliation_oneday.csv).
  Holm/BH: family of 16 tests (2 windows x 2 comparisons x 4 cells), computed separately for all20 and for new6. broad14_ref rows carry no adjusted p.
  fz0_<model> columns are means over coins of the per-coin mean loss.
Part B: portfolios (table_all20_portfolio.csv)
  FIGARCH-scaled vs Ledoit-Wolf covariance, rules IVOL, MINVAR, RP; monthly and quarterly rebalancing; 15 bps one-way cost; max weight 0.25; return window 500 (fit), 365 (covariance); same eligibility rules as broad14 (500 consecutive returns, at least 4 eligible coins).
  Bootstrap Sharpe-difference p (block bootstrap, seed 0) and DM test on squared returns. Holm/BH within two families of 6 tests (3 rules x 2 frequencies): the Sharpe-difference p-values and the DM p-values, all20 only.
  broad14 holding-period volatilities are read from cache/ (index checked); the six new coins are fitted (results/extra/all20/cache/). broad14_ref reproduces results/portfolio_3iq exactly (all20_reconciliation_portfolio.csv).
Seeds: np.random.seed(0); bootstrap and MCS routines use seed 0 (default in backtests.py).
