# Does long memory pay? VaR/CVaR and risk-based portfolios for cryptocurrencies

## Install and test
    pip install -r requirements.txt
    python test_backtests.py && python test_portfolio.py && python test_models.py && python test_har.py && python test_hygarch.py

Python 3.14; exact package versions in `requirements.lock.txt`.

## Sample end and data vintage
Every sample ends on **5 December 2026** (`config.SAMPLE_END`); it is applied when the raw files are read, so the raw files themselves are never edited. The Yahoo bar for 6 December was a partial day and is dropped.

| Data | Downloaded | Used through |
|---|---|---|
| broad14 / core4 Yahoo daily prices (14 coins) | 6 December 2026 | 5 December 2026 |
| broad14 Binance 5-minute data (realised variance) | 6 December 2026 | 5 December 2026 |
| six additional all20 coins (NEAR, APT, DOT, ICP, POL, FIL): Yahoo prices and Binance 5-minute data | 14 December 2026 | 5 December 2026 |

The download dates, tickers and source versions are in the `meta.json` files under `data/raw/`; a later download can differ slightly.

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

## Supplementary analyses (results/extra/ and results/extra/all20/)
These read the saved main-run forecasts (run steps 1-3 and `REPRODUCE.md` section 2 first) and write only to `results/extra/`. Full commands, runtimes and outputs are in `REPRODUCE.md`, section 6.
* Cumulative FZ0 loss difference (FIGARCH vs GARCH and vs HAR-RV), with the 1 May-31 Dec 2022 window and a 4 December 2026 sensitivity: `run_extra_cumulative.py`, `run_extra_sensitivity.py`
* Second long-memory model, HYGARCH(1,d,1): `run_extra_second_lm.py` (model in `hygarch.py`, tested by `test_hygarch.py`)
* 1,000-day estimation window: `run_extra_window1000.py`
* all20 robustness universe (broad14 + NEAR, APT, DOT, ICP, POL, FIL; one-day forecasts at 500 and 1,000 days, and portfolios): `all20_fetch.py`, `all20_build.py`, `run_all20_oneday.py`, `run_all20_portfolio.py`

## Universes (config.py)
`core4` (BTC ETH SOL XRP); `broad14`: 14 of the 20 CoinDesk 20 constituents (weights dated 12 March 2025); hindsight bias; the six remaining constituents (NEAR, APT, DOT, ICP, POL, FIL) are added only in the `all20` robustness universe. The internal key and result filenames still use `3iq` for backward compatibility. Data start 2019-01-02 for 8 coins; first out-of-sample date at window 500 is 2020-05-16 for those, later for coins with shorter history);
`all20` (robustness only): broad14 plus NEAR, APT, DOT, ICP, POL, FIL, i.e. all 20 CoinDesk 20 constituents (weights dated 12 March 2025); POL starts on 2024-09-13 (after the MATIC-to-POL migration, no stitching) and FIL on 2020-10-15 (mainnet launch);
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
