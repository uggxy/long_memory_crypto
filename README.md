# Does long memory pay? VaR/CVaR and risk-based portfolios for cryptocurrencies

## Install and test
    pip install -r requirements.txt
    python test_backtests.py && python test_portfolio.py && python test_models.py

## Pipeline (run in this order)
1. **Data + VaR/CVaR backtests** (downloads on first run with --download; data cached in data/raw/<universe>/)
       python run_baseline.py --download --window 500                                  # core4: BTC ETH SOL XRP, 1-day
       python run_baseline.py --universe broad14 --download --window 500 --jobs 4 \
              --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t GAS_t MS_var --horizons 1 5 10
   Outputs in results/<tag>/: data_quality.csv, forecast_*.csv, backtest_summary.csv (Kupiec, Christoffersen,
   pinball, FZ0, ES exceedance test), mcs.csv (Model Confidence Set on FZ0).
2. **Is the long memory real?**  `python diagnostics.py --universe broad14`  (GPH d on |r|, ICSS variance breaks, d after break adjustment, rolling d)
3. **Portfolios**
       python run_portfolio.py --universe broad14 --freq W M Q --window 500 --jobs 4
       python run_portfolio.py --universe core4 --freq M Q --window 500
       python run_portfolio.py --universe equity_control --freq M Q --window 500       # control asset class
   Robustness: `--cost 10`/`--cost 50`, `--exclude 2022-05-01 2022-12-31`, `--drop SOL`, `--window 750`, `--models EWMA GARCH_t FIGARCH_t GAS_t MS_var`.
   Outputs: portfolio_results.csv, cost_curve.csv, breakeven.csv (cost at which a scaled covariance stops/starts beating its baseline), tests.csv (DM on squared returns; bootstrap CI for Sharpe differences).
4. **Power study** (slow, run overnight): `python simulation_power.py --reps 20 --d 0 0.2 0.4 0.6 --T 1800 --jobs 4`

## Universes (config.py)
`core4` (BTC ETH SOL XRP); `broad14`: 14 of the 20 CoinDesk 20 constituents (weights dated 12 March 2025); hindsight bias; the six excluded coins are NEAR, APT, DOT, ICP, POL, FIL (not added). The internal key and result filenames still use `3iq` for backward compatibility. Data start 2019-01-02 for 8 coins; first out-of-sample date at window 500 is 2020-05-16 for those, later for coins with shorter history);
`3iq_legacy` (2022 Global Cryptoasset Fund holdings); `equity_control`. Dynamic universe: a coin enters a portfolio
once it has max(window, pwindow) days of history. Using today's constituents is a survivorship/hindsight choice: state it.

## Design notes
* Forecasts at day t use data strictly before t (parameters refit every 20 days, volatility filtered daily with fixed parameters).
* VaR/ES are stored as negative return quantiles. Multi-day VaR uses NON-OVERLAPPING h-day blocks so Kupiec/Christoffersen stay valid (fewer observations, lower power).
* 'Long-memory-informed covariance' = Ledoit-Wolf correlation x holding-period volatility forecasts (EWMA / GARCH / FIGARCH / GAS-t / MS-variance).
* MS_var is a 2-regime Markov-switching variance model, NOT a full MS-GARCH. GAS_t is a Student-t score-driven (Beta-t-GARCH type) model.
* GPH on |r| is biased upward for highly persistent short-memory GARCH; compare with a simulated GARCH benchmark before claiming long memory.
* Every run is appended to results/spec_log.jsonl (specification log, guards against data-snooping criticism). `--synthetic` is for code testing only.

## Limits to state in the paper
Short, structurally changing sample; survivorship/hindsight in coin choice; Yahoo aggregate prices; simplified costs; results depend on crash episodes in the window; multi-day tests have few non-overlapping observations.

## Data sources and redistribution

- **Daily prices and volume** (Yahoo Finance, via `yfinance`): **not included** in this repository. Recreate them with
  `python run_baseline.py --universe core4 --download`, and likewise `--universe broad14` and `--universe equity_control`.
  Results depend on the download date; the `meta.json` files in `data/raw/` record the tickers, source and date used.
- **Intraday realised variance** (Binance public 5-minute spot klines, USDT pairs, from data.binance.vision): only the derived
  daily series are included (`data/raw/intraday_rv/`: realised variance, UTC close, interval counts, missing days). The raw
  5-minute bars are not included; rebuild them with `fetch_intraday.py` and `build_rv.py`. Use is subject to the Binance Vision
  terms of use (non-commercial).
- **Large result folders** (per-day forecast files for each run) are not in this repository; see `REPRODUCE.md` for the commands
  that regenerate them. [ARCHIVE LINK: add the Zenodo/Release URL here once uploaded]

## What is reproduced exactly, and what is not

- `results/manifest.json` records the SHA256 of every saved result file (1,339 files, 1,328 CSV) from the original run, the raw data
  files used, package versions, key settings and the logged commands. Most of those result files are in the archive above, not in
  this repository; the summary tables and figures here are included.
- A rerun from the same code and the same downloaded data reproduced the saved forecasts, backtests, MCS sets and DM tables
  exactly (`results/SUMMARY.md`, Addendum on the rerun: 1,209 CSV files compared).
- Prices are downloaded from Yahoo Finance and depend on the download date; a later download can differ slightly. The raw-data
  hashes in the manifest identify the files used for the paper.
- The internal key and result filenames still use `3iq` for backward compatibility.
