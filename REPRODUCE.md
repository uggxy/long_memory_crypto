# Reproducing the results

All samples end on 5 December 2026 (`config.SAMPLE_END`, applied when raw files are read). Python 3.14, packages pinned in `requirements.lock.txt` (`pip install -r requirements.lock.txt`). Raw-data checksums, package versions, config values and the number of logged runs are in `results/manifest.json` (rebuild with `python make_manifest.py`). Every run appends its settings to `results/spec_log.jsonl`. Prices are one Yahoo download and intraday data one Binance download: broad14/core4 on 6 December 2026, the six additional all20 coins on 14 December 2026, all cut at 5 December 2026 (dates in `data/raw/**/meta.json`). The Yahoo and Binance raw files are not redistributed; a re-download will differ slightly.

Note: the public universe name is `broad14` (use `--universe broad14`). The internal key and result folder names (`3iq_w500_3iq`, `har_w500_3iq`, ...) still use `3iq`; `--universe 3iq` is accepted as a deprecated alias.

## 0. Tests (all must pass)
    python test_backtests.py; python test_portfolio.py; python test_models.py; python test_har.py; python test_hygarch.py

## 1. Data
    python run_baseline.py --download --window 500 --tag core4_w500            # core4 prices (also runs the baseline)
    python run_baseline.py --universe broad14 --download --window 500 --tag tmp     # broad14 prices; equity_control likewise
    python fetch_intraday.py                                                    # Binance 5-minute klines, SHA256-checked, data/raw/intraday/<SYM>USDT/
    python -I build_rv.py data/raw/intraday data/raw/intraday_rv                # daily RV, missing-day report
    python check_flags.py                                                       # HBAR/AVAX/XRP flags vs Binance -> results/data_flags.csv

## 2. One-day and multi-day backtests (window 500, refit 20)
    python run_baseline.py --window 500 --tag core4_w500 --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t --horizons 1
    python run_baseline.py --universe broad14 --window 500 --tag 3iq_w500 --jobs 8 --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t GAS_t MS_var --horizons 1
    python run_baseline.py --universe equity_control --window 500 --tag eq_w500 --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t --horizons 1
    # 5 and 10-day (seeded, reproducible; these replace the old unseeded multi-day runs):
    python run_baseline.py --window 500 --tag md_fixed_a --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t --horizons 5 10                 # core4
    python run_baseline.py --universe broad14 --window 500 --tag md_fixed --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t GAS_t --horizons 5 10   # -> md_fixed_3iq
    python run_baseline.py --universe equity_control --window 500 --tag md_fixed --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t --horizons 5 10
    # HAR-RV:
    python run_baseline.py --window 500 --tag har_w500 --models HAR_RV --horizons 1 5 10
    python run_baseline.py --universe broad14 --window 500 --tag har_w500 --models HAR_RV --horizons 1 5 10
    # short-memory RV comparators (one-day only; supplementary):
    python run_baseline.py --window 500 --tag har_extra_w500 --models HAR_DW AR1_RV --horizons 1
    python run_baseline.py --universe broad14 --window 500 --tag har_extra_w500 --models HAR_DW AR1_RV --horizons 1
    python run_har_extra.py
    # EGARCH alpha-rule sensitivity: EGARCH_ALPHA_RULE=0 python run_baseline.py --window 500 --tag core4_w500_noalpha ...
    # tests and tables:
    python run_dm_fz0.py --dir core4_w500 --universe core4        (likewise for each folder above)
    python run_har_compare.py --universe core4; python run_har_compare.py --universe broad14
    python diag_egarch_rejects.py --universe core4                (and broad14, equity_control)

## 3. Diagnostics and portfolios
    python diagnostics.py --universe core4 --roll 500             (and broad14, equity_control)
    python run_portfolio.py --universe core4 --freq M Q --window 500 --tag portfolio        (broad14: --freq W M Q --jobs 4; equity_control: --freq M Q)
    python run_portfolio.py --universe core4 --freq W M Q --window 500 --models GARCH_t FIGARCH_t HAR_RV --tag har    (and --universe broad14)
    python har_port_table.py

## 4. Robustness (tags rob_* for M/Q, robW_* for W; see spec_log.jsonl for the exact arguments)
    python run_portfolio.py --universe broad14 --freq M Q --window 750 --tag rob_w750          (also 1000, --exclude 2022-05-01 2022-12-31, --drop <COIN>)
    python run_portfolio.py --universe broad14 --freq W --window 750 --tag robW_w750            (core4 base W: --tag robW_base)
    python summarize_robustness.py
    # data-flag sensitivity: CLIP_MAD_COINS=HBAR,AVAX,XRP python run_baseline.py --universe broad14 ... --tag clip8_w500 (and clip8_md, run_portfolio --tag clip8)

## 5. Final accounting
    python recompute_mcs.py --dir <folder> --universe <u>         (after any baseline run, to apply the MCS last-survivor fix to mcs.csv)
    python multiple_testing.py                                    # results/multiple_testing.csv and multiple_testing_headline.csv
    python make_manifest.py

## 6. Supplementary analyses (results/extra/; run after sections 1-5; each reads the saved main-run forecasts)
Runtimes are wall-clock on 10 cores. None of these overwrites a main-run result.
    python run_extra_cumulative.py                      # cumulative FZ0 difference (FIGARCH vs GARCH, vs HAR-RV), 2022-window share, p excluding 1 May-31 Dec 2022;  < 1 min, no refit
    python run_extra_sensitivity.py                     # same with 4 and 5 December 2026 dropped;  < 1 min
    python run_extra_second_lm.py --jobs 10             # HYGARCH(1,d,1) one-day forecasts, 500-day window, DM vs GARCH/FIGARCH/HAR-RV;  ~40 s
    python run_extra_window1000.py --jobs 10            # FIGARCH/GARCH/GJR/HAR-RV with a 1,000-day window;  ~40 s
    python test_hygarch.py                              # HYGARCH nests FIGARCH (hy=1) and GARCH (hy=0), reproduces saved forecasts
Outputs: `results/extra/fig_cumulative_fz0.png` (300 dpi), `table_cumulative_fz0.csv`, `table_cumulative_fz0_sensitivity_dec2026.csv`, `table_second_long_memory*.csv`, `table_window1000.csv`, refit logs, `README_extra.txt`;
forecast folders (`*_forecasts/`) are regenerated but not committed.

### all20 robustness universe (results/extra/all20/)
all20 = broad14 + NEAR, APT, DOT, ICP, POL, FIL. Reuses the saved broad14 forecasts (500-day: `3iq_w500_3iq`, `har_w500_3iq`; 1,000-day: `results/extra/window1000_forecasts/3iq`) and the cached holding-period volatilities in `cache/` (created by `run_portfolio.py --universe broad14`); fits only the six new coins.
    python all20_fetch.py yahoo                         # Yahoo daily prices of the six new coins -> data/raw/all20/new6_*;  ~1 min
    python all20_fetch.py binance                       # Binance 5-minute archives (~130 MB) + daily RV -> data/raw/all20/;  ~2 min
    python all20_build.py                               # combined prices/RV, Yahoo-vs-Binance cross-check, sample table;  ~10 s
    python run_all20_oneday.py --jobs 10 --check        # FIGARCH/GARCH/GJR/HAR-RV, 500- and 1,000-day windows, pooled DM, Holm/BH;  ~50 s
    python run_all20_portfolio.py                       # FIGARCH-scaled vs Ledoit-Wolf (IVOL, MINVAR, RP; M and Q, 15 bps);  ~20 s
Outputs: `table_all20_oneday.csv`, `table_all20_oneday_by_coin.csv`, `table_all20_portfolio.csv`, `all20_coin_samples.csv`, `all20_reconciliation_*.csv` (the 14 coins alone reproduce the existing tables exactly), `README_all20.txt`, `run_log_all20.txt`.
POL starts on 2024-09-13 (after the MATIC-to-POL migration; Yahoo's POL series contains MATIC history before that and is not used); FIL starts on 2020-10-15 (Filecoin mainnet launch). POL has no 1,000-day out-of-sample period.

### Rebuilding the manifest
    python make_manifest.py                             # results/manifest.json: hashes of raw files, result files, package versions

## Notes
- The full pipeline was rerun end to end on the final code from the same downloaded data; every arch/EWMA/GAS/HAR forecast, portfolio result and power simulation reproduced exactly (1,209 CSV files compared, before the sample end was moved to 5 December 2026). `python compare_runs.py <new results> <old results>` repeats that check.
- MS_var's random start search is seeded with `rng=0` (statsmodels 0.15 ignores the global NumPy seed).
- Multi-day arch simulations are seeded from the block index (arch 9 ignores `random_state` for the 'simulation' method); two runs give identical files.
- `core4_w500_multiday` and the h5/h10 rows of `3iq_w500_3iq`, `eq_w500_equity_control` and `clip8_w500_3iq` predate the seeding fix and are superseded by `md_fixed_*` and `clip8_md_3iq`.
- The portfolio cache (`cache/`) keys on asset, model, window, holding period, frequency and last date, not on code: clear it after changing models or the guard.
- A full from-scratch run (excluding the data download) took about 3.2 hours on 10 cores, of which the power simulations were about 2.7 hours.
