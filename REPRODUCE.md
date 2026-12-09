# Reproducing the results

Python 3.14, packages pinned in `requirements.lock.txt` (`pip install -r requirements.lock.txt`). Raw-data checksums, package versions, config values and the number of logged runs are in `results/manifest.json` (rebuild with `python make_manifest.py`). Every run appends its settings to `results/spec_log.jsonl`. Prices are one Yahoo download and intraday data one Binance download (both dated in `data/raw/**/meta.json`); keep `data/raw/` with the paper, a re-download will differ slightly.

Note: the internal key and result filenames still use `3iq` for backward compatibility.

## 0. Tests (all must pass)
    python test_backtests.py; python test_portfolio.py; python test_models.py; python test_har.py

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

## Notes
- The full pipeline was rerun end to end on the final code from the same downloaded data; every arch/EWMA/GAS/HAR forecast, portfolio result and power simulation reproduced exactly (see SUMMARY.md Addendum 8). `python compare_runs.py <new results> <old results>` repeats that check.
- MS_var's random start search is seeded with `rng=0` (statsmodels 0.15 ignores the global NumPy seed).
- Multi-day arch simulations are seeded from the block index (arch 9 ignores `random_state` for the 'simulation' method); two runs give identical files.
- `core4_w500_multiday` and the h5/h10 rows of `3iq_w500_3iq`, `eq_w500_equity_control` and `clip8_w500_3iq` predate the seeding fix and are superseded by `md_fixed_*` and `clip8_md_3iq`.
- The portfolio cache (`cache/`) keys on asset, model, window, holding period, frequency and last date, not on code: clear it after changing models or the guard.
- A full from-scratch run (excluding the data download) took about 3.2 hours on 10 cores, of which the power simulations were about 2.7 hours.
