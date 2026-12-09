# Addendum 5: HAR-RV baseline, multiple testing, weekly robustness, data flags

All design choices were fixed before the runs; the guard, thresholds and existing models were not changed. Tests: `test_backtests.py`, `test_portfolio.py`, `test_models.py` and the new `test_har.py` pass.

## 0. Things that were unexpected (read first)
1. **No flagged value on HBAR, AVAX or XRP is a data error.** All 35 verifiable flags (34 returns beyond 8 MAD and 1 stale price) match the Binance daily close (largest Yahoo-minus-Binance return gap 0.036 log points; rule: error if gap > 0.10). Nothing was masked, so the "masked" broad14 re-run would be identical to the baseline and was **not run**. Two items are unverifiable (Binance has no data): HBAR's first return (2019-09-19, -0.41) and AVAX's 69 missing days (2020-07-15 to 2020-09-21, before AVAXUSDT existed, 2020-09-22). They were kept. Detail: `results/data_flags.csv`.
2. **Multi-day (5 and 10-day) arch forecasts were not reproducible; now fixed.** arch 9 draws the 'simulation' (Student-t) innovations from the distribution's own generator and ignores the `random_state` passed to `forecast()` (the FHS 'bootstrap' path was already seeded). Before the fix, rerunning the same BTC GARCH_t 5-day forecast moved VaR(1%) by up to 0.15. Fix: `models.py` now seeds that generator (`seed + block` in `forecast_multiday`, a fixed seed in the EGARCH `horizon_vol` simulation); no model logic changed, 1-day results are untouched. Check: two independent core4 runs of all 5- and 10-day forecasts (40 files) are identical, and `test_models.py` now asserts reproducibility. The 5/10-day baselines were rerun (`results/md_fixed_a`, `md_fixed_b` (the check run), `md_fixed_3iq`), and the HAR comparison, DM tables and multiple-testing counts below use them. The equity-control 5/10-day baseline was rerun too (`md_fixed_equity_control`; mean |dFZ0| vs the old run 0.010, max 0.18). Old noise level, for the record: mean |dFZ0| between the old and the fixed runs was 0.019 (core4) and 0.008 (broad14), driven by EGARCH (0.058 / 0.020); FIGARCH and GARCH moved by about 0.01; max 0.45. **Anything in earlier summaries that rests on multi-day numbers from `core4_w500_multiday` or the h5/h10 rows of `3iq_w500_3iq` and `clip8_w500_3iq` is superseded by `md_fixed_*`.** Multi-day conclusion after the fix: FIGARCH has a lower mean FZ0 than GARCH in 3 of the 4 universe-horizon blocks (all but broad14 10-day) and than GJR in 1 of 4 (broad14 10-day), by gaps of 0.001 to 0.03; the only pooled DM wins are against EGARCH (core4 5-day and 10-day 5% param Holm 0.036 / 0.039; broad14 10-day 5% param Holm 0.047), none against GARCH, GJR, GAS or EWMA after Holm in the broad14.
3. Core4 weekly portfolios had not been run before; `robW_base_core4` is the new base.

## 1. Sample dates (step A) and broad14 label (step F)
broad14 return data start 2019-01-02 for 8 coins (BTC, ETH, XRP, ADA, LINK, XLM, LTC, BCH); 2020-05-16 is the first out-of-sample date and first rebalance at window 500. Other first out-of-sample dates: SOL 2021-08-24, AVAX 2022-02-03, SUI 2024-09-15, HBAR 2021-01-30, UNI 2022-02-01, AAVE 2022-02-16; core4 2021-08-24 (2431 returns from 2020-04-11); equity control 2013-12-31. Corrected in SUMMARY.md and README. The universe is now labelled "14 of the 20 CoinDesk 20 constituents of the CoinDesk 20 index (weights dated 12 March 2025); hindsight bias" in config, README and SUMMARY. Missing from the list: NEAR, APT, DOT, ICP, POL, FIL (not added).

## 2. HAR-RV baseline (step B)
**Data.** Binance spot 5-minute klines (data.binance.vision, SHA256-verified; USDT pairs, **USDT is not USD**: RV is a volatility proxy for the Yahoo USD-quoted close-to-close returns, which remain the evaluated series). RV = sum of squared 5-minute log returns per UTC day, NaN if < 274 of 288 intervals. Missing days: 0.08% (SUI) to 0.6% (LINK) of calendar days per coin, all partial days, none with no data (`data/raw/intraday_rv/missing_days.csv`, `data/raw/intraday/meta.json`). Pairs are listed on Binance from 2019-01 (BTC, ETH, XRP, ADA, LTC, XLM), 2019-01-16 LINK, 2019-09-29 HBAR, 2019-11-28 BCH, 2020-08-11 SOL, 2020-09-17 UNI, 2020-09-22 AVAX, 2020-10-15 AAVE, 2023-05-03 SUI.
**Model.** Log-HAR (daily, 5-day, 22-day mean lags of log RV), OLS on the rolling 500-day window refit every 20 days, sigma = sqrt(exp(pred + 0.5 s2)); direct regressions for the mean log RV over the next 5 and 10 days; Student-t (ML nu) and FHS tails on returns standardised by the in-window fitted sigma; mean 0; same window-only sigma clip. Forecast for day t uses RV up to t-1 (tested: corrupting RV from day D on leaves earlier forecasts unchanged). Replaced/non-converged share 0%.
**Common sample.** Dates where HAR_RV, FIGARCH_t and GARCH_t all have forecasts. HAR_RV never shortened a sample: the common start equals each asset's usual first out-of-sample date (core4 2021-08-24 for all four; broad14 2020-05-16 for the 8 full-history coins, up to 2024-09-15 for SUI). Portfolios: the same universe and dates for LW, FIGARCH-scaled, GARCH-scaled and HAR-scaled (core4 from 2021-08-24; broad14 from 2020-05-16, 8 to 14 coins).

**Table 1. Forecast comparison, summed/averaged over assets and the four level x tail cells** (cells = asset x level x tail; Kupiec and CC rejections at 5% listed as HAR_RV / FIGARCH / GARCH; "FIGARCH lower" = cells where FIGARCH's FZ0 < HAR_RV's; lower FZ0 is better):

| universe | h | cells | fz0_HAR | fz0_FIGARCH | fz0_GARCH | kup_rej | cc_rej | fig_lower_than_har | dm_sig |
|---|---|---|---|---|---|---|---|---|---|
| core4 | 1 | 16 | -2.292 | -2.234 | -2.221 | 2 / 0 / 2 | 3 / 4 / 5 | 0/16 | 0 FIG, 2 HAR |
| core4 | 5 | 16 | -1.381 | -1.392 | -1.374 | 0 / 0 / 0 | 0 / 0 / 0 | 9/16 | 0 FIG, 0 HAR |
| core4 | 10 | 16 | -1.073 | -1.067 | -1.058 | 2 / 2 / 3 | 1 / 0 / 0 | 8/16 | 0 FIG, 1 HAR |
| 3iq | 1 | 56 | -2.113 | -2.073 | -2.064 | 2 / 1 / 4 | 2 / 8 / 7 | 3/56 | 0 FIG, 9 HAR |
| 3iq | 5 | 56 | -1.304 | -1.327 | -1.319 | 2 / 7 / 5 | 3 / 5 / 6 | 32/56 | 1 FIG, 1 HAR |
| 3iq | 10 | 56 | -1.025 | -1.060 | -1.065 | 4 / 8 / 6 | 0 / 3 / 1 | 33/56 | 0 FIG, 9 HAR |

**Table 2. Pooled DM, 1 day, FZ0** (positive = HAR_RV has the lower loss; `results/har_dm_pooled_*.csv`):

| universe | level | tail | mean_FZ0_diff_FIG_minus_HAR | DM | p |
|---|---|---|---|---|---|
| core4 | 0.050 | param | 0.034 | 1.753 | 0.080 |
| core4 | 0.050 | fhs | 0.028 | 1.413 | 0.158 |
| core4 | 0.010 | param | 0.085 | 1.980 | 0.048 |
| core4 | 0.010 | fhs | 0.082 | 1.532 | 0.125 |
| 3iq | 0.050 | param | 0.029 | 2.087 | 0.037 |
| 3iq | 0.050 | fhs | 0.023 | 1.568 | 0.117 |
| 3iq | 0.010 | param | 0.060 | 2.052 | 0.040 |
| 3iq | 0.010 | fhs | 0.047 | 1.457 | 0.145 |

**MCS (90%, all models, per cell):** HAR_RV is in the set in 94-100% of cells and FIGARCH in 92-100%; at 1 day both are in all cells (`results/har_mcs_*.csv`; unchanged by the later MCS fix, which only affects six previously empty cells in the baseline folders; see SUMMARY.md Addendum 7).

**Table 3. Portfolios** (15 bps; Sharpe, annualised vol, CVaR95 for LW / FIGARCH-scaled / HAR-scaled; base = LW; MINCVAR rows (base = sample covariance) only in `results/har_portfolio_table.csv`):

| universe | freq | rule | sharpe_base | sharpe_FIG | sharpe_HAR | vol_base | vol_FIG | vol_HAR | cvar95_base | cvar95_FIG | cvar95_HAR | dSharpe_p_FIG_vs_HAR |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| core4 | M | IVOL | 0.369 | 0.327 | 0.332 | 0.629 | 0.626 | 0.622 | 0.075 | 0.075 | 0.075 | 0.800 |
| core4 | M | MINVAR | 0.428 | 0.271 | 0.343 | 0.594 | 0.583 | 0.576 | 0.071 | 0.071 | 0.070 | 0.319 |
| core4 | M | RP | 0.375 | 0.331 | 0.338 | 0.632 | 0.628 | 0.625 | 0.075 | 0.075 | 0.075 | 0.721 |
| core4 | Q | IVOL | 0.364 | 0.325 | 0.350 | 0.632 | 0.630 | 0.628 | 0.075 | 0.076 | 0.075 | 0.310 |
| core4 | Q | MINVAR | 0.336 | 0.182 | 0.314 | 0.597 | 0.593 | 0.582 | 0.072 | 0.073 | 0.071 | 0.197 |
| core4 | Q | RP | 0.369 | 0.329 | 0.356 | 0.636 | 0.633 | 0.632 | 0.076 | 0.076 | 0.076 | 0.287 |
| core4 | W | IVOL | 0.342 | 0.269 | 0.295 | 0.626 | 0.618 | 0.616 | 0.075 | 0.075 | 0.075 | 0.285 |
| core4 | W | MINVAR | 0.417 | 0.089 | 0.328 | 0.590 | 0.569 | 0.568 | 0.071 | 0.070 | 0.069 | 0.015 |
| core4 | W | RP | 0.350 | 0.274 | 0.302 | 0.629 | 0.621 | 0.618 | 0.076 | 0.075 | 0.075 | 0.260 |
| 3iq | M | IVOL | 0.772 | 0.797 | 0.759 | 0.747 | 0.750 | 0.742 | 0.091 | 0.091 | 0.091 | 0.044 |
| 3iq | M | MINVAR | 0.932 | 1.001 | 0.839 | 0.718 | 0.725 | 0.706 | 0.085 | 0.086 | 0.084 | 0.175 |
| 3iq | M | RP | 0.770 | 0.797 | 0.758 | 0.749 | 0.751 | 0.744 | 0.091 | 0.091 | 0.091 | 0.038 |
| 3iq | Q | IVOL | 0.684 | 0.732 | 0.676 | 0.752 | 0.760 | 0.747 | 0.092 | 0.092 | 0.091 | 0.022 |
| 3iq | Q | MINVAR | 0.768 | 0.998 | 0.721 | 0.727 | 0.758 | 0.710 | 0.086 | 0.087 | 0.085 | 0.047 |
| 3iq | Q | RP | 0.677 | 0.727 | 0.669 | 0.754 | 0.762 | 0.749 | 0.092 | 0.092 | 0.091 | 0.018 |
| 3iq | W | IVOL | 0.757 | 0.741 | 0.746 | 0.741 | 0.736 | 0.733 | 0.091 | 0.090 | 0.090 | 0.721 |
| 3iq | W | MINVAR | 0.899 | 0.789 | 0.835 | 0.704 | 0.690 | 0.682 | 0.084 | 0.083 | 0.082 | 0.580 |
| 3iq | W | RP | 0.761 | 0.745 | 0.750 | 0.743 | 0.738 | 0.735 | 0.091 | 0.090 | 0.090 | 0.713 |

**Reading.** HAR_RV matches or beats FIGARCH, so none of this supports long memory. At 1 day HAR_RV has the lower FZ0 than FIGARCH in 16 of 16 core4 cells and 53 of 56 broad14 cells (mean gap 0.04 to 0.06); pooled raw p is 0.04-0.05 for the Student-t tails and 0.12-0.16 for FHS; none survives a multiple-testing correction (section 3). At 5 and 10 days neither model wins consistently (FIGARCH has the lower FZ0 in 32-33 of 56 broad14 cells and 8-9 of 16 core4 cells; no pooled test below p = 0.10). Calibration is similar (Kupiec/CC rejections are few and spread across models). In portfolios (IVOL/MINVAR/RP, 9 cells per universe), HAR-scaled covariances have lower volatility than FIGARCH-scaled in all 18 cells and a higher Sharpe than FIGARCH in all 9 core4 cells, but neither beats the static LW baseline in core4 (HAR above LW in 0 of 9, FIGARCH in 0 of 9). In broad14, FIGARCH-scaled has the higher Sharpe than HAR-scaled in 6 of 9 cells (all monthly/quarterly; raw p < 0.05 in 5 of 9 cells, none Holm-significant), HAR-scaled is below LW in all 9, and HAR-scaled has the lowest volatility and CVaR95 (e.g. Q MINCVAR vol 0.721 vs 0.761 FIGARCH). So FIGARCH's only advantage over HAR_RV is the broad14 monthly/quarterly Sharpe, which is the result that is window-dependent (section 4) and does not survive correction.

## 3. Multiple testing (step C)
Every p-value in the study counts as one test (one row of a results file). **Total: 10096 tests, of which 6436 in the primary families and 3660 in the robustness grids.** (An earlier count of 9,296 left out the bootstrap volatility tests of the monthly/quarterly robustness grids, whose older result files predate that test.) (Power simulations and MCS are not counted; they are not tests of the data.) Holm and Benjamini-Hochberg are applied within each family and universe (`results/multiple_testing.csv`):

| universe | family | n_tests | n_raw_lt05 | n_holm_lt05 | n_bh_lt05 |
|---|---|---|---|---|---|
| core4 | VaR FZ0 DM, per asset (FIGARCH vs each other model) | 192 | 15 | 1 | 1 |
| core4 | VaR FZ0 DM, pooled over assets (FIGARCH vs each other model) | 48 | 5 | 0 | 0 |
| core4 | Kupiec UC, per cell (asset x model x horizon x level x tail), incl. HAR_RV | 288 | 27 | 3 | 6 |
| core4 | Christoffersen CC, per cell (asset x model x horizon x level x tail), incl. HAR_RV | 288 | 34 | 3 | 4 |
| core4 | VaR FZ0 DM, FIGARCH vs HAR_RV, per asset | 48 | 3 | 1 | 1 |
| core4 | VaR FZ0 DM, FIGARCH vs HAR_RV, pooled | 12 | 1 | 0 | 0 |
| core4 | Portfolio Sharpe-difference bootstrap tests | 64 | 12 | 0 | 0 |
| core4 | Portfolio vol tests: DM on squared returns | 64 | 6 | 2 | 2 |
| core4 | Portfolio vol tests: block-bootstrap log vol ratio | 64 | 8 | 2 | 4 |
| core4 | Robustness grids: Sharpe-difference tests | 200 | 29 | 0 | 0 |
| core4 | Robustness grids: vol tests (DM on squared returns) | 200 | 23 | 0 | 0 |
| core4 | Robustness grids: vol tests (bootstrap) | 200 | 22 | 0 | 0 |
| 3iq | VaR FZ0 DM, per asset (FIGARCH vs each other model) | 896 | 100 | 7 | 15 |
| 3iq | VaR FZ0 DM, pooled over assets (FIGARCH vs each other model) | 64 | 16 | 1 | 2 |
| 3iq | Kupiec UC, per cell (asset x model x horizon x level x tail), incl. HAR_RV | 1232 | 102 | 5 | 9 |
| 3iq | Christoffersen CC, per cell (asset x model x horizon x level x tail), incl. HAR_RV | 1232 | 102 | 5 | 5 |
| 3iq | VaR FZ0 DM, FIGARCH vs HAR_RV, per asset | 168 | 20 | 2 | 3 |
| 3iq | VaR FZ0 DM, FIGARCH vs HAR_RV, pooled | 12 | 2 | 0 | 0 |
| 3iq | Portfolio Sharpe-difference bootstrap tests | 84 | 9 | 0 | 0 |
| 3iq | Portfolio vol tests: DM on squared returns | 84 | 31 | 10 | 23 |
| 3iq | Portfolio vol tests: block-bootstrap log vol ratio | 84 | 30 | 7 | 20 |
| 3iq | Robustness grids: Sharpe-difference tests | 1020 | 48 | 0 | 0 |
| 3iq | Robustness grids: vol tests (DM on squared returns) | 1020 | 261 | 6 | 121 |
| 3iq | Robustness grids: vol tests (bootstrap) | 1020 | 262 | 39 | 89 |
| equity_control | VaR FZ0 DM, per asset (FIGARCH vs each other model) | 384 | 47 | 4 | 10 |
| equity_control | VaR FZ0 DM, pooled over assets (FIGARCH vs each other model) | 48 | 8 | 1 | 3 |
| equity_control | Kupiec UC, per cell (asset x model x horizon x level x tail), incl. HAR_RV | 480 | 199 | 60 | 152 |
| equity_control | Christoffersen CC, per cell (asset x model x horizon x level x tail), incl. HAR_RV | 480 | 178 | 49 | 129 |
| equity_control | Portfolio Sharpe-difference bootstrap tests | 40 | 10 | 0 | 0 |
| equity_control | Portfolio vol tests: DM on squared returns | 40 | 15 | 10 | 15 |
| equity_control | Portfolio vol tests: block-bootstrap log vol ratio | 40 | 16 | 7 | 15 |

**Headline results** (adjusted within their families; `results/multiple_testing_headline.csv`; min over the listed tests):

| universe | headline | n | min_raw_p | min_holm_p | min_bh_q | holm_survive | bh_survive |
|---|---|---|---|---|---|---|---|
| 3iq | H1: broad14 1-day 1% FHS, FIGARCH vs EGARCH (pooled DM, FZ0) | 1 | 0.008 | 0.497 | 0.099 | 0 | 0 |
| 3iq | H1: broad14 1-day 1% FHS, FIGARCH vs GARCH (pooled DM, FZ0) | 1 | 0.008 | 0.466 | 0.099 | 0 | 0 |
| 3iq | H2: 3iq FIGARCH-scaled vs LW, Sharpe (IVOL/MINVAR/RP) | 9 | 0.015 | 1.000 | 0.370 | 0 | 0 |
| 3iq | H2: 3iq FIGARCH-scaled vs LW, realised vol (DM sq. returns; IVOL/MINVAR/RP) | 9 | 0.002 | 0.160 | 0.013 | 0 | 4 |
| 3iq | HAR: 3iq 1-day, FIGARCH vs HAR_RV (pooled DM, FZ0; positive = HAR_RV better) | 4 | 0.037 | 0.443 | 0.234 | 0 | 0 |
| core4 | H2: core4 FIGARCH-scaled vs LW, Sharpe (IVOL/MINVAR/RP) | 6 | 0.045 | 1.000 | 0.261 | 0 | 0 |
| core4 | H2: core4 FIGARCH-scaled vs LW, realised vol (DM sq. returns; IVOL/MINVAR/RP) | 6 | 0.163 | 1.000 | 0.419 | 0 | 0 |
| core4 | HAR: core4 1-day, FIGARCH vs HAR_RV (pooled DM, FZ0; positive = HAR_RV better) | 4 | 0.048 | 0.573 | 0.473 | 0 | 0 |
| equity_control | H2: equity_control FIGARCH-scaled vs LW, Sharpe (IVOL/MINVAR/RP) | 6 | 0.069 | 1.000 | 0.192 | 0 | 0 |
| equity_control | H2: equity_control FIGARCH-scaled vs LW, realised vol (DM sq. returns; IVOL/MINVAR/RP) | 6 | 0.000 | 0.001 | 0.001 | 3 | 5 |

Reading: the broad14 1-day H1 result (FIGARCH beats GARCH/EGARCH at 1% FHS) has raw p = 0.008 and Holm p = 0.47 across the full broad14 pooled-DM family of 64 tests (0.045 when Holm was applied only within that horizon-level-tail cell, i.e. over the 6 model comparisons, as in the earlier addenda); it does **not** survive. No portfolio Sharpe difference survives in any universe. Realised-volatility reductions survive in the equity control (5 of 6 raw, 3 Holm) and, by BH only, in broad14 (4 of 9 BH, 0 Holm). HAR-versus-FIGARCH differences do not survive either.

## 4. Weekly robustness (step D)
Same grid as M and Q, at weekly rebalancing (vol window 750 and 1000; excluding 2022-05 to 2022-12; drop-one-coin for the 14 broad14 coins; core4 cannot lose a coin). Sharpe of FIGARCH-scaled minus LW (rows: configuration; `results/robustness_summary.csv`, freq = W):

| universe | config | IVOL | MINVAR | RP |
|---|---|---|---|---|
| 3iq | base w500 | -0.016 | -0.110 | -0.016 |
| 3iq | drop AAVE | -0.018 | -0.115 | -0.018 |
| 3iq | drop ADA | -0.019 | -0.113 | -0.019 |
| 3iq | drop AVAX | -0.015 | -0.117 | -0.015 |
| 3iq | drop BCH | -0.027 | -0.145 | -0.028 |
| 3iq | drop BTC | -0.012 | -0.096 | -0.012 |
| 3iq | drop ETH | -0.013 | -0.086 | -0.013 |
| 3iq | drop HBAR | -0.019 | -0.098 | -0.020 |
| 3iq | drop LINK | -0.013 | -0.067 | -0.013 |
| 3iq | drop LTC | -0.022 | -0.172 | -0.021 |
| 3iq | drop SOL | -0.015 | -0.075 | -0.014 |
| 3iq | drop SUI | -0.016 | -0.109 | -0.016 |
| 3iq | drop UNI | -0.017 | -0.086 | -0.017 |
| 3iq | drop XLM | 0.001 | -0.023 | -0.000 |
| 3iq | drop XRP | -0.015 | -0.123 | -0.016 |
| 3iq | excl 2022-05..12 | -0.019 | -0.110 | -0.019 |
| 3iq | vol window 1000 | -0.018 | -0.079 | -0.017 |
| 3iq | vol window 750 | 0.002 | -0.067 | 0.003 |
| core4 | base w500 | -0.073 | -0.328 | -0.077 |
| core4 | excl 2022-05..12 | -0.088 | -0.353 | -0.092 |
| core4 | vol window 1000 | -0.061 | -0.254 | -0.064 |
| core4 | vol window 750 | 0.041 | 0.057 | 0.043 |

FIGARCH > LW in 3 of 9 non-base core4 cells and 3 of 51 broad14 cells (all at window 750, or XLM dropped). Window 750 is the only configuration with a positive sign, as at M and Q. Drop-one range, IVOL / MINVAR / RP: -0.027 to 0.001 / -0.172 to -0.023 / -0.028 to 0.000. **Unlike M and Q, weekly FIGARCH-scaled has slightly lower vol and CVaR95** than LW (broad14: vol lower in 50 of 51 cells, CVaR95 lower in 50 of 51, median -0.0006 on a base of about 0.09; core4: 8 and 7 of 9, median -0.0003), but a lower Sharpe, so the tail-risk reduction is small and comes with lower returns; broad14 IVOL/RP vol tests at the base window are raw p 0.009-0.011, not Holm-significant across the family.

## 5. Data-flag sensitivity (step E)
Masked-error run: identical to the baseline (no errors found; see 0.1). Sensitivity: HBAR, AVAX, XRP returns clipped at median +/- 8 scaled MAD (full-sample MAD; `CLIP_MAD_COINS=HBAR,AVAX,XRP`), broad14 baseline and portfolios re-run (`results/clip8_w500_3iq`, `results/clip8_3iq`). 1-day results (multi-day clip results, from a seeded rerun, are in the last bullet):
- 1-day FZ0 changes only for the clipped coins (unclipped coins identical, except MS_var <= 0.007) and is small: mean -0.005 (AVAX), -0.013 (HBAR), -0.054 (XRP); Kupiec rejections 29 to 29 (4 cells swap, all HBAR 1%), CC 69 to 70.
- Model ranking unchanged: FIGARCH keeps the lowest mean 1-day FZ0 (-2.073 to -2.078), MCS still contains FIGARCH and GARCH in every 1-day cell.
- **One headline changes:** the pooled DM FIGARCH-vs-GARCH, 1% FHS, 1-day: raw p 0.008 to 0.010, Holm (within the horizon-level-tail cell, 6 comparisons, as in the earlier addenda) 0.045 to 0.054, i.e. the borderline result becomes non-significant.
- Multi-day (seeded rerun `clip8_md_3iq`): unclipped assets are identical to the base run; clipped-asset mean FZ0 changes are -0.013 (AVAX), -0.014 (HBAR), -0.102 (XRP); Kupiec rejections 65 to 63, CC 28 to 28; the one Holm-significant multi-day pooled DM (FIGARCH vs EGARCH, 10-day 5% param) goes from Holm 0.047 to 0.075.
- Portfolios: FIGARCH-minus-LW Sharpe barely moves (e.g. Q IVOL 0.049 to 0.047; M MINVAR 0.070 to 0.106; W MINVAR -0.110 to -0.129); signs unchanged in all 9 cells; the vol-test p-values at M fall (IVOL 0.187 to 0.012) (my interpretation: the clipped XRP/HBAR jumps no longer dominate squared-return differences). No Sharpe test newly crosses 5% (M IVOL/RP move from 0.12/0.11 to 0.058/0.052; Q MINVAR from 0.048 to 0.072), and none would survive correction.

## 6. Open items
The HAR_RV tails use a unit-variance Student-t with no free scale (hit rates are close to nominal: 1% param 0.0095-0.0119), an in-advance choice; AVAX's 69-day gap is stitched in the estimation windows; Yahoo's last return (2026-12-06) is a partial UTC day while RV ends 2026-12-05 (harmless for forecasts, noted for the data section); the broad14 list remains 14 of 20.
