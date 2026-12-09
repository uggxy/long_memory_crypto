# Run summary v2: core4 and broad14, window 500, causal guard + AAVE fix

> **Multi-day numbers in this file are superseded.** Every 5-day and 10-day figure below (core4 multi-day table, broad14 multi-day lines, equity-control multi-day lines, multi-day DM/MCS and Kupiec/CC counts, and the multi-day parts of the H1 verdict) came from simulations that were not seeded and changed between runs. The corrected values are in the final section, "Addendum 6". 1-day results, portfolios, diagnostics and everything else are unaffected.


Supersedes the earlier summary (kept at `prev_guard_v1/SUMMARY_v1.md`, with all pre-fix result folders under `prev_guard_v1/`).
All tests pass (`test_backtests.py`, `test_portfolio.py`, `test_models.py`). All seven re-run steps exited 0 with no tracebacks.

## What changed since v1
1. **AAVE data fix.** `config.ASSET_FIRST_VALID = {"AAVE": "2020-10-03"}`; prices before that date are set to NaN in `data.log_returns` and `data.quality_report`. The raw series jumps 0.52 to 53.15 (log return 4.63) on 2020-10-03, the LEND to AAVE token migration, not a market return. AAVE's first return is now 2020-10-04 and its max abs return is 0.41.
2. **Stationarity check equalised, in the direction of loosening GARCH/GJR.** Cause found: all GARCH/GJR rejections were converged fits sitting exactly on the boundary, alpha + beta + gamma/2 = 1.000000 (92 of 776 fits checked). `arch` itself constrains the sum to at most 1, and the strict `< 1` test rejected valid IGARCH-type solutions. FIGARCH is never covariance-stationary and has no equivalent test, so it could not be made analogous. The check is now `<= 1 + 1e-6` (`config.STATIONARITY_TOL`, env override `STATIONARITY_TOL=-1e-9` restores the old rule). The tolerance comes from `arch`'s own constraint, not from out-of-sample results.
3. **Causal guard on the multi-day path.** `forecast_multiday` now accepts a new fit only if it passes the window-only checks, otherwise reuses the last accepted parameters, and falls back to EWMA when the frozen filter over the window leaves the sigma bounds. `replaced_share` is recorded there too.
4. Unchanged: floor 0.1 and cap 3, the EGARCH `alpha <= 0` rule (chosen after seeing ETH out-of-sample diagnostics from this same sample, so disclose it as not strictly ex ante).
5. The portfolio `cache/` was cleared before the re-run, because its key ignores guard settings (old copy in the session scratchpad).

## Runs (all in `results/`)
| Tag | Command |
|:--|:--|
| `core4_w500` | `run_baseline.py --window 500 --tag core4_w500 --jobs 4` |
| `core4_w500_noalpha` | same, `EGARCH_ALPHA_RULE=0` |
| `core4_w500_multiday` | `--horizons 5 10` |
| `portfolio_core4` | `run_portfolio.py --universe core4 --freq M Q --window 500 --jobs 4` |
| `3iq_w500_3iq` | `run_baseline.py --universe broad14 --window 500 --tag 3iq_w500 --jobs 4 --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t GAS_t MS_var --horizons 1 5 10` |
| `diagnostics_3iq`, `diagnostics_core4` | `diagnostics.py --universe <u> --roll 500` (core4 not re-run: unaffected) |
| `portfolio_3iq` | `run_portfolio.py --universe broad14 --freq W M Q --window 500 --jobs 4` |

Prices were not re-downloaded in this round (same data as v1 Step B and the broad14 run).

## Effect of the fixes
- **GARCH and GJR replaced share fell from 14% and 10% to 0%** (core4, 1-day), and from 6.6% / 4.9% to 0% in broad14. FZ0 changes are small (GARCH 1% FHS -1.983 to -1.965; GJR 5% param -2.481 to -2.479). FIGARCH, EWMA and EGARCH 1-day results are unchanged.
- **Remaining asymmetry: only EGARCH** is still replaced (9.1% core4, 6.6% broad14), from the alpha rule and non-convergence. FIGARCH 0%.
- **Multi-day EGARCH blow-ups are gone.** broad14 EGARCH 5-day 1% param FZ0 went from +2.00 to -1.01; 10-day from +1.42 to -0.72. Rows with positive FZ0 fell from 19 to 3 (all EWMA 10-day: AVAX 2, SOL 1).
- **Portfolio results:** FIGARCH-scaled rows are identical to v1 (no FIGARCH block was ever replaced). GARCH-scaled rows improved (e.g. core4 Q MINVAR Sharpe 0.185 to 0.267; Q MINCVAR -0.034 to 0.103; broad14 Q MINVAR 0.820 to 0.869), which shrinks FIGARCH's earlier advantage over GARCH-scaled. Only 6 of 40 core4 and 4 of 60 broad14 portfolio rows moved by more than 0.02 Sharpe.
- **Alpha-rule sensitivity (core4, w500):** only EGARCH rows for BTC, ETH, SOL change (12 of 80). SOL EGARCH is the big one: with the rule off, 1% FHS FZ0 is -0.26 and Kupiec p = 0.0003; with it on, -1.74 and 0.30. Rule-fired blocks are listed in `prev_guard_v1/SUMMARY_v1.md`.

## core4: data and 1-day backtests
Data (`core4_w500/data_quality.csv`): BTC, ETH, SOL, XRP, 2432 obs each, 2020-04-10 to 2026-12-06, no gaps, stale prices, zero volume or non-positive prices. Returns beyond 8 MAD: BTC 2, ETH 3, SOL 4, XRP 16 (not cleaned).

Mean over the 4 assets, 1931 out-of-sample days. Kup / CC = number of assets rejected at 5%. Full per-asset rows: `core4_w500/backtest_summary.csv`.

| Model | Level | Tail | Hit | Kup | CC | FZ0 | replaced |
|:--|--:|:--|--:|--:|--:|--:|--:|
| EWMA | 1% | param | 0.0227 | 4 | 4 | -1.755 | 0 |
| EWMA | 1% | FHS | 0.0136 | 0 | 4 | -1.946 | 0 |
| EWMA | 5% | param | 0.0517 | 0 | 0 | -2.441 | 0 |
| EWMA | 5% | FHS | 0.0570 | 0 | 1 | -2.447 | 0 |
| GARCH_t | 1% | param | 0.0107 | 0 | 0 | -1.990 | 0 |
| GARCH_t | 1% | FHS | 0.0135 | 1 | 2 | -1.965 | 0 |
| GARCH_t | 5% | param | 0.0500 | 1 | 2 | -2.470 | 0 |
| GARCH_t | 5% | FHS | 0.0515 | 0 | 1 | -2.462 | 0 |
| GJR_t | 1% | param | 0.0102 | 0 | 1 | -2.005 | 0 |
| GJR_t | 1% | FHS | 0.0133 | 1 | 2 | -1.972 | 0 |
| GJR_t | 5% | param | 0.0500 | 2 | 1 | -2.479 | 0 |
| GJR_t | 5% | FHS | 0.0518 | 0 | 1 | -2.470 | 0 |
| EGARCH_t | 1% | param | 0.0101 | 0 | 0 | -1.993 | 0.091 |
| EGARCH_t | 1% | FHS | 0.0137 | 0 | 3 | -1.958 | 0.091 |
| EGARCH_t | 5% | param | 0.0498 | 0 | 0 | -2.478 | 0.091 |
| EGARCH_t | 5% | FHS | 0.0522 | 0 | 0 | -2.470 | 0.091 |
| FIGARCH_t | 1% | param | 0.0111 | 0 | 0 | -2.007 | 0 |
| FIGARCH_t | 1% | FHS | 0.0132 | 0 | 2 | -1.986 | 0 |
| FIGARCH_t | 5% | param | 0.0517 | 0 | 1 | -2.477 | 0 |
| FIGARCH_t | 5% | FHS | 0.0532 | 0 | 1 | -2.469 | 0 |

MCS (90%, FZ0), 16 cells: GARCH, GJR, EGARCH and FIGARCH are in the set in all 16; EWMA in 14 (excluded for BTC and ETH at 1% param).

## core4: multi-day (non-overlapping blocks, T about 190 to 386 per asset)
Mean FZ0 (lower is better), parametric / FHS tails:

| Horizon | Level | FIGARCH | GARCH | GJR | EGARCH | EWMA |
|:--|:--|:--|:--|:--|:--|:--|
| 5-day | 1% | -1.155 / -1.137 | -1.125 / -1.111 | -1.130 / -1.151 | -0.878 / -1.101 | -0.775 / -0.975 |
| 5-day | 5% | -1.667 / -1.679 | -1.656 / -1.662 | -1.661 / -1.677 | -1.454 / -1.659 | -1.623 / -1.629 |
| 10-day | 1% | -0.807 / -0.811 | -0.771 / -0.797 | -0.838 / -0.845 | -0.519 / -0.834 | -0.452 / -0.673 |
| 10-day | 5% | -1.311 / -1.318 | -1.310 / -1.325 | -1.332 / -1.344 | -1.067 / -1.334 | -1.186 / -1.254 |

Kupiec/CC rejections are rare for all models, except EWMA param (1% hit 2.2 to 2.5%; 2 to 3 assets rejected). MCS: FIGARCH is in the set in all 31 cells that returned one. EWMA is excluded in 1 cell (BTC 5-day 1% FHS), EGARCH in 1 (XRP 5-day 5% param), GARCH in 1 (XRP 10-day 1% FHS). XRP 10-day 1% param returned an empty set.

## core4 portfolio (window 500, 15 bps, `portfolio_core4/`)
| Freq | Rule | LW or sample | FIGARCH-scaled | GARCH-scaled | Ann vol (LW / FIG) | CVaR95 | Turnover (LW / FIG) |
|:--|:--|--:|--:|--:|:--|:--|:--|
| M | IVOL | 0.369 | 0.327 | 0.298 | 0.629 / 0.626 | 0.075 / 0.075 | 1.06 / 1.54 |
| M | RP | 0.375 | 0.331 | 0.302 | 0.632 / 0.628 | 0.075 / 0.075 | 1.05 / 1.54 |
| M | MINVAR | 0.428 | 0.271 | 0.204 | 0.594 / 0.583 | 0.071 / 0.071 | 1.44 / 3.45 |
| M | MINCVAR | 0.266 | 0.074 | 0.012 | 0.614 / 0.585 | 0.073 / 0.072 | 1.94 / 4.35 |
| Q | IVOL | 0.364 | 0.325 | 0.319 | 0.632 / 0.630 | 0.075 / 0.076 | 0.71 / 0.85 |
| Q | MINVAR | 0.336 | 0.182 | 0.267 | 0.597 / 0.593 | 0.072 / 0.073 | 0.94 / 1.58 |

Equal weight Sharpe: M 0.381, Q 0.396. Full table: `portfolio_core4/portfolio_results.csv`.

- **40 tests: 0 DM (squared returns) p < 0.05; 7 Sharpe-difference p < 0.05, all negative for the scaled variant versus LW/sample** (M IVOL/RP FIGARCH -0.042/-0.044, GARCH -0.071/-0.073, M MINVAR GARCH -0.224; Q IVOL/RP EWMA about -0.05).
- **FIGARCH vs GARCH-scaled:** M Sharpe +0.03 to +0.07 (p = 0.23 to 0.66), Q between -0.085 and +0.026 (p = 0.43 to 0.88). Not significant, and no consistent sign.
- **Break-even:** scaled vs LW/sample is "never better" at any cost on the grid in 23 of 24 comparisons. The one exception is MINCVAR EWMA-scaled vs sample at M (better below 35.1 bps; Sharpe difference +0.013, p = 0.92). FIGARCH "dominates" GARCH-scaled at M for IVOL, MINVAR, RP and MINCVAR, but the differences are not significant.

## broad14 universe (14 of the 20 CoinDesk 20 constituents of the CoinDesk 20 index (weights dated 12 March 2025); hindsight bias; Missing from the list: NEAR, APT, DOT, ICP, POL, FIL (not added).)
Dynamic: 8 to 14 eligible coins per rebalance, 342 weekly / 79 monthly / 26 quarterly rebalances. Return data start 2019-01-02 (8 coins); 2020-05-16 is the first out-of-sample date and first rebalance at window 500 (500 returns needed). Later first out-of-sample dates: SOL 2021-08-24, AVAX 2022-02-03, SUI 2024-09-15, HBAR 2021-01-30, UNI 2022-02-01, AAVE 2022-02-16 (core4: 2021-08-24; equity control: 2013-12-31).

Data flags (`3iq_w500_3iq/data_quality.csv`): AVAX 69 missing calendar days (history from 2020-07-13); HBAR 1 stale price and the largest abs log return (0.71); AAVE now starts 2020-10-03 (4 zero-volume days remain); extreme returns beyond 8 MAD: XRP 21, BCH 12, HBAR 11, XLM 10 (not cleaned). SUI has 1314 obs (from 2023-05-03).

**Backtests (mean FZ0 over 14 assets; parametric tail, then FHS):**

| Model | 1-day 5% | 1-day 1% | Replaced |
|:--|:--|:--|--:|
| EWMA | -2.286 / -2.289 | -1.656 / -1.780 | 0 |
| GARCH_t | -2.310 / -2.300 | -1.839 / -1.807 | 0 |
| GJR_t | -2.307 / -2.297 | -1.832 / -1.788 | 0 |
| EGARCH_t | -2.302 / -2.294 | -1.822 / -1.783 | 0.066 |
| **FIGARCH_t** | **-2.315 / -2.308** | **-1.847 / -1.824** | 0 |
| GAS_t | -2.306 / -2.298 | -1.833 / -1.799 | 0 |
| MS_var | -2.281 / -2.282 | -1.800 / -1.781 | 0 |

- 1-day: FIGARCH has the lowest mean FZ0 in all four cells (margins 0.005 to 0.02). Kupiec rejects 0 to 7% of assets for FIGARCH; 21% for GARCH and GJR at 5% param. EWMA param at 1% is rejected for 86% of assets.
- 5-day and 10-day: FIGARCH is among the best but not consistently first (5-day 1% param: GJR -1.099, GAS -1.098, FIGARCH -1.088; 5-day 5% FHS: FIGARCH -1.564 vs GJR -1.555; 10-day: GARCH, FIGARCH, GJR, GAS within 0.01).
- MCS: 1-day, 56 cells: FIGARCH, GARCH, GJR, EGARCH, GAS in all 56; EWMA 54; MS_var 55. 5-day, 56 cells: EWMA 55, FIGARCH 55, GARCH 52, GAS 52, GJR 51, EGARCH 50. 10-day, 52 cells with a set: GJR and GAS 50, EWMA/GARCH/FIGARCH 48, EGARCH 47; 2 cells returned no set.
- 3 rows with positive FZ0 remain (EWMA 10-day, AVAX 2, SOL 1).

**Long memory (`diagnostics_3iq/`):** GPH d on |r| 0.05 (SUI) to 0.64 (AVAX). After break adjustment: BTC 0.10, XRP 0.02, SOL 0.04, ADA 0.12, UNI 0.10 (mostly break-driven); ETH 0.21, LINK 0.26, AVAX 0.33, HBAR 0.31, LTC 0.24, BCH 0.22 (a substantial share survives). **AAVE changed from d = 0.29 (no breaks) to 0.585 (se 0.094; one break, 2022-07-29; break-adjusted 0.361)** once the bad first price was removed; v1's AAVE diagnostics were distorted.

**Portfolios (`portfolio_3iq/`, 15 bps; Sharpe, LW or sample / FIGARCH-scaled / GARCH-scaled):**

| Freq | Rule | LW | FIGARCH | GARCH | Vol (LW / FIG) | CVaR95 (LW / FIG) | Max DD (LW / FIG) | Turnover (LW / FIG) |
|:--|:--|--:|--:|--:|:--|:--|:--|:--|
| W | IVOL | 0.757 | 0.741 | 0.760 | 0.741 / 0.736 | 0.091 / 0.090 | -0.823 / -0.819 | 2.86 / 5.73 |
| W | MINVAR | 0.899 | 0.789 | 0.889 | 0.704 / 0.690 | 0.084 / 0.083 | -0.794 / -0.792 | 4.48 / 21.98 |
| M | IVOL | 0.772 | 0.797 | 0.783 | 0.747 / 0.750 | 0.091 / 0.091 | -0.824 / -0.817 | 1.56 / 2.19 |
| M | MINVAR | 0.932 | 1.001 | 0.897 | 0.718 / 0.725 | 0.085 / 0.086 | -0.791 / -0.747 | 2.73 / 6.61 |
| Q | IVOL | 0.680 | 0.729 | 0.694 | 0.752 / 0.760 | 0.092 / 0.092 | -0.850 / -0.846 | 0.96 / 1.26 |
| Q | MINVAR | 0.768 | 0.998 | 0.869 | 0.727 / 0.758 | 0.086 / 0.087 | -0.795 / -0.808 | 1.76 / 3.24 |

Equal weight Sharpe: W 0.742, M 0.744, Q 0.660.

- 60 tests: 15 DM p < 0.05 and 4 Sharpe p < 0.05 (about 3 of each expected by chance). The 4 Sharpe results are all at Q: FIGARCH vs LW for IVOL (+0.049, p = 0.016), RP (+0.051, p = 0.0145), MINVAR (+0.23, p = 0.0485), and FIGARCH vs EWMA-scaled MINVAR (+0.29, p = 0.022). **FIGARCH vs GARCH-scaled is no longer significant anywhere** (Q IVOL p = 0.090, was 0.035 in v1).
- Break-even (scaled vs baseline): W 6 finite (5.4 to 48.2 bps) / 14 never; M 13 dominate / 1 finite (16.2 bps) / 6 never; Q 17 dominate / 3 never.

## H1: does FIGARCH give better-calibrated VaR/ES than GARCH-type models?
**Verdict: not demonstrated.** FIGARCH is at least as good as the GARCH family and has the lowest mean 1-day FZ0 in broad14 (all four cells) and in 2 of 4 core4 cells (1% param by 0.001, and 1% FHS). It has the fewest Kupiec/CC rejections. But the 90% MCS keeps GARCH, GJR, EGARCH and FIGARCH together in essentially every 1-day and 5-day cell, GJR is as good or better at 5% in core4 and at 10 days, and the pipeline has no pairwise DM test on FZ0. With the comparison now like for like for GARCH/GJR/FIGARCH (all about 0% replaced), the earlier FIGARCH edge over GARCH is smaller. Weak spots: EGARCH still has 7 to 9% replaced blocks; the multi-day tests have few observations; the diagnostics suggest the long memory is largely driven by variance breaks (core4 XRP and SOL keep only 4 to 12% of d after break adjustment).

## H2: lower realised tail risk at similar returns, net of costs, with break-even cost
**core4: no.** CVaR95 is identical across covariance choices within a rule (0.075 for IVOL/RP, 0.071 to 0.073 for MINVAR). FIGARCH-scaled vol is 0.2 to 1.1 points lower (2.9 for MINCVAR) but not significantly, and returns drop 2.7 to 12 points, so Sharpe falls. Break-even: "never" (23 of 24 comparisons; exception 35 bps, Sharpe difference not significant).

**broad14: Sharpe is higher at monthly and quarterly rebalancing, but not because tail risk is lower.** FIGARCH-scaled gains come from higher returns; CVaR95 and realised vol are the same or slightly higher at M and Q (vol +0.2 to +3.1 points), and weekly Sharpe is lower. FIGARCH "dominates" LW (better at every cost on the grid) for monthly IVOL, MINVAR, RP and for 17 of 20 quarterly comparisons, but only 3 of 12 FIGARCH-vs-LW Sharpe tests are significant, and all at quarterly frequency. Turnover is 1.4 to 5 times higher. So H2 as stated (lower tail risk at similar returns) is not supported in either universe. A weaker claim, higher Sharpe at low rebalancing frequency in the larger universe, has some support and needs the robustness checks (windows, costs, crisis exclusion, drop-one-coin).

## Odd things and open issues
1. **EGARCH remains the only model with substantial replaced blocks** (core4 9.1%, broad14 6.6%); GARCH/GJR/FIGARCH/EWMA/GAS/MS are at 0%. `nonconverged_share` still equals `replaced_share`.
2. **MCS returned an empty set** in 6 cells: resolved, it was a bug (Addendum 7). broad14 multi-day MCS has 52 (not 56) cells at 10 days because 4 cells have fewer than 100 common observations.
3. **EWMA multi-day still has 3 positive-FZ0 rows** in broad14 (AVAX 2, SOL 1, 10-day), and a UNI EGARCH 5-day origin showed a simulated sigma of 3.2 in the smoke test; the multi-day guard clips the filter, not the simulated paths.
4. **Data:** AVAX 69 missing days; HBAR 1 stale price; 21 XRP returns beyond 8 MAD in broad14; none cleaned. AAVE's bad prints are masked but the 4 zero-volume days remain.
5. **Prices come from one download** (core4 2432 obs, broad14 to 2026-12-06). Keep `data/raw/` and `meta.json` with the paper.
6. **The broad14 coin list is 14 of 20 and not verified;** today's constituents are a hindsight choice, so portfolio comparisons mix a changing universe of 8 to 14 coins.
7. **Not run yet:** pairwise DM on FZ0; the README robustness grid (windows 750 and 1000, costs 10 and 50 bps, crisis exclusion, drop-one-coin); the equity control universe; the power simulation.
8. **Multiple testing:** about 100 portfolio tests were run across the two universes; the few significant ones are about what chance would give, apart from the consistently negative core4 differences.

---

# Addendum: pairwise DM on FZ0 and portfolio robustness

New scripts: `run_dm_fz0.py` (outputs `dm_fz0.csv`, `dm_fz0_pooled.csv` in each baseline folder) and `summarize_robustness.py` (output `robustness_summary.csv`). Robustness portfolio runs are in `rob_*_core4` and `rob_*_3iq` folders (20 runs, all exited 0). Nothing in the guard, thresholds or data changed.

## Pairwise DM on FZ0: FIGARCH_t against each other model
Newey-West HAC DM (negative = FIGARCH better). "Pooled" averages the per-asset loss differential across assets at each date, then runs one test. Holm adjustment is within each horizon x level x tail family.

- **core4 1-day (4 assets):** 16 pooled tests, none Holm-significant (smallest raw p = 0.014, vs EWMA at 1% param, Holm 0.056). Of 64 per-asset tests, 3 have p < 0.05 (all favour FIGARCH), 0 after Holm.
- **core4 multi-day:** 32 pooled tests, none Holm-significant against GARCH or GJR (raw p 0.19 to 0.93); FIGARCH beats EGARCH in 4 cells at raw p 0.013 to 0.039 (Holm 0.05 to 0.15). Per-asset: 9 of 128 at p < 0.05 (6 favour FIGARCH, 3 the other model); 1 after Holm.
- **broad14 1-day (14 assets, 2396 days):** FIGARCH has lower mean FZ0 than every model in all 8 level x tail cells (pooled gaps 0.006 to 0.18; against GARCH 0.006 to 0.020). Statistically:
  - 1% FHS: FIGARCH beats EGARCH, GARCH, GJR, MS_var (pooled p = 0.008, 0.0075, 0.011, 0.011; Holm 0.045 for each). Not significant against EWMA (Holm 0.14) or GAS (Holm 0.14).
  - 5% FHS: raw p = 0.045 (EGARCH), 0.024 (GARCH), 0.034 (GJR); Holm 0.12 to 0.14, not significant.
  - Parametric tail: only MS_var is Holm-significant at 5% (p = 0.0001; Holm 0.0006); at 1% param, EWMA and MS_var are borderline (Holm 0.097 and 0.084).
  - So the evidence for a FIGARCH edge in 1-day risk forecasts is real but modest: significant only for the FHS tail at 1%, against the GARCH family, in the 14-coin sample, with FZ0 differences of 0.02 to 0.03.
- **broad14 5 and 10-day:** no pooled test against GARCH, GJR or GAS is Holm-significant (smallest raw p = 0.024, against GAS at 5-day 1% FHS, Holm 0.12; against GARCH and GJR raw p is 0.21 to 0.99); FIGARCH vs EGARCH at 5-day 5% param raw p = 0.011 (Holm 0.056). Per-asset in broad14: 92 of 896 tests at p < 0.05 (66 favour FIGARCH, 26 the other model); 13 after Holm.

**H1 updated:** supported weakly for broad14 at 1 day (1% FHS, Holm 0.045), not supported for core4 or at multi-day horizons. State it as a small improvement in the extreme tail of the filtered-historical distribution in a larger sample, not as general superiority.

## Portfolio robustness (Sharpe of FIGARCH-scaled minus Ledoit-Wolf; sample for MINCVAR), M and Q, 15 bps
| Config | core4 M IVOL / MINVAR / RP | core4 Q IVOL / MINVAR / RP | broad14 M IVOL / MINVAR / RP | broad14 Q IVOL / MINVAR / RP |
|:--|:--|:--|:--|:--|
| base (vol window 500) | -0.042 / -0.157 / -0.044 | -0.039 / -0.154 / -0.041 | +0.025 / +0.069 / +0.027 | +0.049 / +0.230 / +0.051 |
| vol window 750 | +0.014 / +0.111 / +0.014 | +0.050 / +0.136 / +0.052 | +0.021 / +0.126 / +0.023 | +0.013 / +0.119 / +0.013 |
| vol window 1000 | -0.125 / -0.371 / -0.128 | -0.124 / -0.313 / -0.130 | -0.028 / -0.093 / -0.028 | -0.040 / -0.267 / -0.041 |
| exclude 2022-05 to 2022-12 | -0.047 / -0.203 / -0.049 | -0.034 / -0.148 / -0.036 | +0.025 / +0.038 / +0.026 | +0.049 / +0.236 / +0.051 |

**The sign depends on the vol-model window.** In both universes FIGARCH-scaled is above LW at window 750, below it at window 1000, and the base window 500 gives a negative sign in core4 and a positive one in broad14. All 6 core4 cells at 750 are positive, all 6 at 1000 negative; in broad14, 6 of 6 at 750 positive, 6 of 6 at 1000 negative. The 2022 exclusion barely changes either universe. So neither the core4 "scaled covariances lose" result nor the broad14 "FIGARCH-scaled gains" result is robust to the window choice. The window-500 broad14 gain should not be presented as a stable finding. Only 3 of 12 base-case FIGARCH-vs-LW Sharpe tests were significant to begin with.

**Drop-one-coin (broad14 only; core4 cannot lose a coin and keep 4):** FIGARCH minus LW is positive in every one of the 14 drops, M and Q, for IVOL, MINVAR and RP (M IVOL +0.018 to +0.032; M MINVAR +0.017 to +0.131; Q IVOL +0.035 to +0.067; Q MINVAR +0.070 to +0.271). FIGARCH minus GARCH-scaled across drops: +0.004 to +0.186, median +0.034. So the base-window result in broad14 does not depend on a single coin (including AAVE), but the window dependence above still applies.

**Costs (from the cost curves, base window):** FIGARCH-minus-baseline Sharpe has the same sign at every cost from 0 to 100 bps in all rules and frequencies (core4 negative at every cost; broad14 monthly and quarterly positive except MINCVAR at M, weekly negative). Costs shrink the broad14 gains modestly (Q MINVAR +0.233 at 0 bps, +0.215 at 100 bps; M MINVAR +0.078 to +0.023) and deepen the weekly and MINCVAR losses. 10 and 50 bps are inside the grid: e.g. broad14 Q MINVAR +0.231 and +0.224.

**Tail risk, broad14 (all robustness cells, IVOL/MINVAR/RP, M and Q, n = 102):** FIGARCH-scaled CVaR95 is higher than the baseline in 63 cells, lower in 6, and equal to three decimals in the rest; realised vol is lower in only 2. So the broad14 Sharpe gains (where they exist) come with equal or slightly worse tail risk, which does not support "lower realised tail risk" (H2).

**H2 updated:** not supported in either universe; the weaker Sharpe-only claim for broad14 is window-dependent (positive at 500 and 750, negative at 1000) and comes with no tail-risk improvement.

## Still not done
- Equity control universe (`equity_control`) and the power simulation (`simulation_power.py`), both in the README.
- Weekly (W) rebalancing in the robustness runs (only M and Q were run for window, exclusion and drop-one).
- Cleaning HBAR/AVAX/XRP data flags, verifying the broad14 coin list, and the open MCS empty-set cells.

---

# Addendum 2: equity control universe and power simulation

Runs (all exited 0): `run_baseline.py --universe equity_control --download --window 500 --tag eq_w500 --jobs 4 --horizons 1 5 10` (`eq_w500_equity_control/`), `run_dm_fz0.py --dir eq_w500_equity_control --universe equity_control`, `diagnostics.py --universe equity_control --roll 500` (`diagnostics_equity_control/`), `run_portfolio.py --universe equity_control --freq M Q --window 500 --jobs 4` (`portfolio_equity_control/`), and `simulation_power.py --reps 20 --d 0 0.2 0.4 0.6 --T 1800 --jobs 4 --tag power` (`power/power_curve.csv`). Same guard and thresholds as the crypto runs; equity calendar is business days, annualisation 252, max weight 0.40.

## Equity control: data (SPY, QQQ, IWM, EFA, EEM, TLT, GLD, DBC; 3753 obs each, 2012-01-03 to 2026-12-04)
- "141 missing calendar days" per ETF is the business-day calendar vs exchange holidays, not real gaps. Stale prices (return = 0): SPY 11, QQQ 11, IWM 6, EFA 26, EEM 29, TLT 18, GLD 11, DBC 75 (unchanged closes, DBC the most). No non-positive prices or zero-volume days. Returns beyond 8 MAD: 2 to 10 per ETF (no cleaning).

## Equity control: VaR/ES backtests (mean over 8 ETFs; 1-day T = 3252, 5-day 650, 10-day 325)
- **1-day FZ0:** GJR best at 5% (-3.731 FHS, -3.714 param); GARCH best at 1% FHS (-3.299); FIGARCH is close behind (-3.294) and ties GJR at 1% param (-3.274 vs -3.273). Differences between the four GARCH-family models are 0.005 to 0.03.
- **Calibration:** parametric (Student-t) tails fail for all models (Kupiec rejects 6 to 8 of 8 ETFs at 5% and 1%, hit rates 5.9 to 6.4% at 5% and 1.6 to 2.2% at 1%). Filtered historical simulation is much better (0 to 3 rejections). FIGARCH param at 1%: 1.58% hit, 6 of 8 rejected.
- **MCS (1-day, 32 cells):** GARCH 32, GJR 32, EGARCH 31, FIGARCH 30, EWMA 19. 5-day: FIGARCH 32, GJR 32, EWMA 31, EGARCH 31, GARCH 30. 10-day (31 cells with a set): FIGARCH 31, EWMA 31, GARCH 31, GJR 31, EGARCH 29.
- **Guard:** EGARCH is replaced 26% of the time (alpha rule and non-convergence), GJR 0.08%, the others 0. Equity EGARCH fits are clearly the weakest here; treat its rows as unreliable.
- **No rows with positive FZ0** in any horizon.
- **Pairwise DM (FIGARCH vs each, pooled over 8 ETFs, 48 tests):** FIGARCH beats EWMA at 1 day in 4 of 4 cells (Holm 0.039, 0.010, < 0.0001, 0.13) and at 5-day 1% FHS (Holm 0.008). Against GARCH, GJR and EGARCH the only Holm-significant result is 5-day 1% param vs GARCH (p = 0.012, Holm 0.047). 8 of 48 pooled tests have p < 0.05, 5 after Holm. Per-asset: 46 of 384 at p < 0.05 (32 favour FIGARCH), 8 after Holm. **So the equity control shows no FIGARCH advantage over the GARCH family, and the 1-day broad14 edge does not replicate in equities.**

## Equity control: long-memory diagnostics
GPH d on |r| 0.23 to 0.44. After break adjustment: SPY 0.27 (86% kept), QQQ 0.23 (69%), IWM 0.16 (39%), EFA 0.28 and EEM 0.23 (no breaks found), TLT 0.18 (44%), GLD 0.06 (13%), DBC -0.03. Mixed: broad equity ETFs keep long memory after break adjustment, GLD and DBC do not.

## Equity control: portfolios (monthly 156 rebalances from 2013-12-31, quarterly 52; 15 bps)
| Freq | Rule | EW | LW / sample | EWMA-scaled | GARCH-scaled | FIGARCH-scaled | Ann vol (LW / FIG) | CVaR95 | Turnover (LW / FIG) |
|:--|:--|--:|--:|--:|--:|--:|:--|:--|:--|
| M | IVOL | 0.593 | 0.604 | 0.557 | 0.582 | 0.596 | 0.115 / 0.111 | 0.017 / 0.017 | 0.38 / 1.14 |
| M | RP | | 0.594 | 0.524 | 0.557 | 0.572 | 0.097 / 0.094 | 0.014 / 0.014 | 0.43 / 1.10 |
| M | MINVAR | | 0.558 | 0.392 | 0.471 | 0.450 | 0.088 / 0.086 | 0.013 / 0.013 | 0.94 / 3.58 |
| M | MINCVAR | | 0.508 | 0.289 | 0.398 | 0.370 | 0.091 / 0.088 | 0.013 / 0.013 | 1.74 / 3.65 |
| Q | IVOL | 0.609 | 0.617 | 0.530 | 0.577 | 0.585 | 0.115 / 0.113 | 0.017 / 0.017 | 0.25 / 0.44 |
| Q | MINVAR | | 0.581 | 0.367 | 0.544 | 0.490 | 0.088 / 0.088 | 0.013 / 0.013 | 0.64 / 1.43 |

- **Scaled covariances do lower realised volatility in equities** (by 0.2 to 0.5 points; DM on squared returns p < 0.01 in many cells; 15 of 40 tests p < 0.05), unlike crypto, but CVaR95 is unchanged and Sharpe is lower than the static LW/sample baseline in all 24 scaled-vs-static comparisons (3 scaled variants x 4 rules x M and Q); 10 of 40 Sharpe tests have p < 0.05, mostly negative. The only positive significant Sharpe differences are FIGARCH vs EWMA-scaled at Q (+0.055 IVOL, +0.074 RP, +0.15 MINCVAR; p = 0.036 to 0.041).
- **FIGARCH vs GARCH-scaled:** better Sharpe at M IVOL and RP (+0.014, +0.015) and Q IVOL/RP (+0.008, +0.003); worse for MINVAR and MINCVAR; none of those differences is significant.
- **Break-even:** 27 of 40 comparisons "never"; 12 "dominate"; one finite (M IVOL FIGARCH vs LW, better below 4.6 bps, Sharpe difference -0.007 at 15 bps).
- **H2 in equities:** realised volatility is lower (a "yes" for the vol half of the claim) but tail risk (CVaR95) and returns are not improved and net Sharpe is lower. Not supported.

## Power simulation (`simulation_power.py`, 20 replications per cell, T = 1800, 6 assets, min-variance, monthly rebalancing, 500-day window)
Share of replications where FIGARCH-scaled has lower realised vol, and rejection rate of the DM test (5%, squared returns) in favour of FIGARCH. d = 0 rows are the size check.

| True d | FIGARCH vs LW: lower vol / reject | FIGARCH vs GARCH: lower vol / reject | FIGARCH vs EWMA: lower vol / reject |
|:--|:--|:--|:--|
| 0.0 | 0.40 / 0.05 | 0.85 / 0.10 | 1.00 / 1.00 |
| 0.2 | 0.80 / 0.25 | 0.75 / 0.15 | 0.85 / 0.35 |
| 0.4 | 1.00 / 0.80 | 0.65 / 0.25 | 0.50 / 0.00 |
| 0.6 | 1.00 / 0.90 | 0.60 / 0.15 | 0.35 / 0.10 |

Mean realised-vol differences are tiny: FIGARCH minus GARCH between -0.002 and -0.001 (annualised vol points) at every d. "FIGARCH worse" rejections are 0 to 10%.

- **FIGARCH vs the static LW covariance has power:** 80% at d = 0.4 and 90% at d = 0.6 (size 5% at d = 0). Any dynamic volatility model beats a static one once volatility is persistent, which is not evidence of long memory.
- **FIGARCH vs GARCH has almost no power at this sample length, even when long memory is true:** rejection is 15 to 25% for d = 0.2 to 0.6, the mean vol difference is about 0.001, and size at d = 0 is 10%. So an empirical failure to find a FIGARCH-over-GARCH portfolio gain cannot be read as evidence against long memory at T = 1800 (about 4.9 years daily, comparable to the crypto samples).
- **EWMA comparison:** EWMA is much worse than FIGARCH at d = 0 (100% rejection) and the gap narrows as d rises (0% rejection at d = 0.4). I did not investigate why; a plausible but untested reason is that EWMA's flat forecast and slowly decaying weights fit the more persistent DGPs better.
- Caveats: 20 replications give rejection rates with a standard error of 5 to 11 points; a single DGP (FIGARCH(1,d,1) with phi = 0.2, beta = phi + d, one-factor correlation 0.5, t(6) shocks, ARCH weights rescaled to sum below 0.97, so effective memory is weaker than the nominal d); one rule and one holding period; no larger T was run.

## Updated verdicts
- **H1:** weakly supported only for 1-day tail forecasts in the 14-coin crypto sample (1% FHS, Holm 0.045); not in core4, not at multi-day horizons, and **not replicated in the equity control** (8 ETFs, 3252 days), where FIGARCH is indistinguishable from GARCH and GJR. The power study says a null FIGARCH-vs-GARCH result at portfolio level is expected at this sample length even if long memory exists.
- **H2:** not supported in any of the three universes. Crypto: no tail-risk reduction; the broad14 Sharpe gain flips sign with the vol window. Equities: lower realised vol but unchanged CVaR95 and lower Sharpe.

## Still open
- Weekly (W) rebalancing in robustness runs; larger T and more replications in the power study (e.g. `--T 1800 3600 --reps 100`; slow).
- Data flags (HBAR, AVAX, XRP), broad14 list verification, MCS empty-set cells, EGARCH replaced share (equity 26%).

---

# Addendum 3: larger power study (`power_big/power_curve.csv`)

`simulation_power.py --reps 100 --d 0 0.2 0.4 0.6 --T 1800 3600 --jobs 8 --tag power_big` (exit 0, no tracebacks, about 2 hours). Same DGP and settings as the 20-replication run (6 assets, FIGARCH(1,d,1) with phi = 0.2 and beta = phi + d, one common factor with correlation 0.5, t(6) shocks, min-variance, monthly, 500-day vol window, 15 bps). Rejection rates have a standard error of about 1 to 5 points (100 replications). Share = fraction of replications where FIGARCH-scaled has lower realised volatility; Reject = 5% DM test (squared returns) in favour of FIGARCH.

| T | True d | vs LW: share / reject | vs GARCH: share / reject | vs EWMA: share / reject (EWMA better) |
|:--|:--|:--|:--|:--|
| 1800 | 0.0 | 0.42 / 0.03 | 0.80 / **0.17** | 1.00 / 0.99 (0.00) |
| 1800 | 0.2 | 0.82 / 0.24 | 0.80 / 0.12 | 0.92 / 0.38 (0.00) |
| 1800 | 0.4 | 1.00 / 0.81 | 0.71 / 0.21 | 0.58 / 0.07 (0.04) |
| 1800 | 0.6 | 1.00 / 0.93 | 0.76 / 0.29 | 0.29 / 0.02 (0.15) |
| 3600 | 0.0 | 0.51 / 0.03 | 0.88 / **0.24** | 1.00 / 1.00 (0.00) |
| 3600 | 0.2 | 0.88 / 0.46 | 0.85 / 0.23 | 0.98 / 0.63 (0.00) |
| 3600 | 0.4 | 1.00 / 0.98 | 0.87 / 0.22 | 0.52 / 0.08 (0.04) |
| 3600 | 0.6 | 1.00 / 0.99 | 0.91 / 0.36 | 0.24 / 0.01 (0.24) |

Mean realised-vol difference (annualised vol points): FIGARCH minus LW from 0.000 (d = 0) to -0.017 (d = 0.6, T = 3600); minus GARCH only -0.001 to -0.002 at every d.

**What this shows**
- **FIGARCH vs static Ledoit-Wolf is well powered** (81% to 93% at d = 0.4 to 0.6 at T = 1800; 98% to 99% at T = 3600; size about 3%). A dynamic volatility model beating a static covariance is evidence of volatility clustering, not of long memory.
- **[CORRECTED in Addendum 4]** My first reading here, that the DM test was oversized because FIGARCH "beat" GARCH in 17% to 24% of replications at d = 0, was wrong. With the link beta = phi + d, d = 0 gives phi = beta, the fractional filter cancels and **every ARCH weight is zero: the d = 0 process has constant variance and no volatility clustering** (lag-1 autocorrelation of squared returns about -0.02). It is not a short-memory GARCH null, so those rejections say nothing about test size; they reflect GARCH fitting spurious dynamics to noise. The correct size check (GARCH(1,1) data-generating process) is in Addendum 4: size is within the nominal level in the FIGARCH-better direction (6% and 1%), so the FIGARCH-vs-GARCH rows above are valid power estimates, and the power is low in absolute terms (12% to 36%).
- FIGARCH is lower-vol than GARCH in 71% to 91% of replications for d >= 0.2 but the mean difference is only 0.001 to 0.002 vol points, so the effect is economically tiny even when long memory is present.
- **EWMA becomes competitive at high d:** at d = 0.6, EWMA has lower realised vol than FIGARCH in 71% to 76% of replications, and the DM test favours EWMA in 15% (T = 1800) to 24% (T = 3600). I did not investigate why.
- Caveats: one DGP and one rule and one holding period (min-variance, monthly); ARCH weights rescaled to sum to at most 0.97, so effective memory is weaker than the nominal d; the empirical crypto samples (1300 to 2900 days) fall in the T = 1800 to 3600 range but with non-stationary breaks, which this DGP lacks.

**Effect on the verdicts (corrected; see Addendum 4):** the FIGARCH-vs-GARCH portfolio test is correctly sized but has low power (12% to 36% when long memory is present, T = 1800 to 3600), so a null result in the real samples is weak evidence against long memory rather than uninformative. Statements about FIGARCH vs a static covariance, and the 1-day VaR/ES results (FZ0 tests), are not affected.


---

# Addendum 4: bootstrap test, correct size check, and correction of Addendum 3

New code: `backtests.vol_diff_bootstrap` (paired circular block bootstrap on 0.5*log(mean r1^2 / mean r2^2); block = max(10, 2*round(T^(1/3))) fixed in advance; negative = first series less volatile; unit-tested in `test_backtests.py`); `simulation_power.py --boot` and `--dgp {figarch,garch}`; `run_portfolio.py` tests now include `dlogvol`, `dlogvol_lo`, `dlogvol_hi`, `dlogvol_p`. Portfolio result tables were re-run for core4, broad14 and equity (window 500) and are numerically identical to before in every pre-existing column; only the four new columns were added. All tests pass; all runs exited 0.

## Correction of Addendum 3
Addendum 3 concluded that the DM test on squared returns was oversized (FIGARCH "beat" GARCH in 17% to 24% of replications at d = 0). **That was wrong.** At d = 0 the simulated process has constant variance, because the link beta = phi + d makes the fractional filter cancel (all ARCH weights are 0; checked: sum of weights 0.0000 at d = 0, 0.70 at d = 0.2, 0.91 at d = 0.4, 0.97 at d = 0.6). The README's statement that "d = 0 rows are the size check" holds for FIGARCH vs the static LW covariance (constant variance is LW's correct model) but not for FIGARCH vs GARCH. The bootstrap gives the same rejection rates as DM at d = 0 (17% and 25%), which is consistent with the cause being the DGP, not the test.

## Correct size check: GARCH(1,1) data-generating process (`power_garch_dgp/power_curve.csv`)
GARCH(1,1) with alpha = 0.08, beta = 0.90, same factor structure and portfolio rule, 100 replications. Short memory with real clustering: FIGARCH should not beat GARCH.

| T | Comparison | FIGARCH better: DM / bootstrap | FIGARCH worse: DM / bootstrap | Share FIGARCH lower vol | Mean vol diff |
|:--|:--|:--|:--|:--|:--|
| 1800 | vs GARCH | 0.06 / 0.03 | 0.10 / 0.09 | 0.47 | +0.001 |
| 3600 | vs GARCH | 0.01 / 0.01 | 0.08 / 0.08 | 0.34 | +0.001 |
| 1800 | vs LW | 0.91 / 0.89 | 0 / 0 | 1.00 | -0.029 |
| 3600 | vs LW | 0.98 / 0.98 | 0 / 0 | 1.00 | -0.028 |
| 1800 | vs EWMA | 0.00 / 0.00 | 0.25 / 0.23 | 0.21 | +0.005 |
| 3600 | vs EWMA | 0.00 / 0.00 | 0.33 / 0.31 | 0.11 | +0.004 |

- **Size of "FIGARCH better" vs GARCH is fine:** 6% and 1% (DM), 3% and 1% (bootstrap), at or below 5%. The test also (correctly) tends to say GARCH is better when GARCH is the truth (mean difference +0.001; 8% to 10% rejections in that direction, slightly above 5%).
- **Power then, measured against that size** (100 replications, FIGARCH DGP, from `power_big` and `power_boot_*`): FIGARCH better than GARCH in 12% (d = 0.2), 21% (0.4), 29% (0.6) at T = 1800, and 23%, 22%, 36% at T = 3600. This is clearly above the 1% to 6% size but low in absolute terms: even with true d = 0.6 and 3600 days, about two thirds of replications fail to reject.
- **The bootstrap does not improve on DM.** Rejection rates are similar everywhere (power at d = 0.6: 25% vs 29% at T = 1800 and 31% vs 36% at T = 3600; size 3% vs 6% and 1% vs 1%). It is a robustness cross-check, not a fix.
- **EWMA vs FIGARCH:** under the GARCH DGP, EWMA beats FIGARCH in 23% to 33% of replications at the 5% level (EWMA approximates the integrated-GARCH weights). At d = 0.6 under the FIGARCH DGP it also beats FIGARCH in 15% to 24%. EWMA is a strong baseline in this portfolio setup.
- **The non-DGP bootstrap check (`power_boot_1800`, `power_boot_3600`)** reproduced the earlier DM columns exactly (same seeds; maximum absolute difference 0), so the reruns are consistent with `power_big`.

## Bootstrap test on the real portfolios (FIGARCH-scaled vs GARCH-scaled; `dlogvol_p`)
No comparison is significant in any universe: core4 smallest p = 0.089 (M MINCVAR), broad14 smallest 0.109 (W MINVAR), equity smallest 0.257. FIGARCH vs the static covariance: core4 0 of 8 at p < 0.05 (DM also 0), broad14 4 of 12 (DM 4), equity 6 of 8 (DM 6). Across all tests the bootstrap and DM agree except in 0 (core4), 3 (broad14: 14 vs 15 at p < 0.05) and 1 (equity: 16 vs 15) of the 40, 60 and 40 tests. The bootstrap point estimates are small: FIGARCH-scaled vs GARCH-scaled log-vol ratio between -0.060 and +0.024 across universes (core4 monthly MINCVAR -0.060; monthly MINVAR -0.047, CI -0.12 to +0.005).

## Updated reading
- The FIGARCH-vs-GARCH portfolio comparison is a **valid but low-power** test (12% to 36% power when long memory is present at T = 1800 to 3600). A null in the real data is weak evidence against long memory at the portfolio level, not uninformative, and not strong evidence either.
- Combined with the ex-ante power, the portfolio results (no significant FIGARCH-over-GARCH gain in crypto or equities) and the 1-day FZ0 result (a small FIGARCH edge in the 14-coin crypto sample, not in core4 or equities) remain the main findings. The robustness result (broad14 Sharpe gain flips sign with the vol window) still applies.
- Caveats: one DGP per hypothesis, one portfolio rule and holding period, 100 replications (standard errors 1 to 5 points), no structural breaks in the DGP, and effective memory weaker than nominal d because of weight rescaling.


---
## Addendum 5 (see `SUMMARY_addendum5.md`): HAR-RV, multiple testing, weekly robustness, data flags
- **HAR-RV matches or beats FIGARCH** on 1-day FZ0 (lower in 16/16 core4 and 53/56 broad14 cells; pooled raw p 0.04-0.05 for t tails; not significant after correction); no consistent winner at 5/10 days. The long-memory case is not supported against this baseline.
- **Multiple testing: 10096 tests in total** (6436 primary, 3660 robustness; the first count of 9,296 omitted the bootstrap vol tests of the M/Q robustness grids). The broad14 H1 headline (Holm 0.045 in its own grid) has Holm p = 0.47 in the full family: does not survive. No portfolio Sharpe difference survives. Equity-control vol reductions survive Holm (3 of 6); broad14 vol reductions survive BH only.
| universe | headline | n | min_raw_p | min_holm_p | min_bh_q | holm_survive | bh_survive |
|---|---|---|---|---|---|---|---|
| 3iq | H1: broad14 1-day 1% FHS, FIGARCH vs EGARCH (pooled DM, FZ0) | 1 | 0.008 | 0.497 | 0.102 | 0 | 0 |
| 3iq | H1: broad14 1-day 1% FHS, FIGARCH vs GARCH (pooled DM, FZ0) | 1 | 0.008 | 0.466 | 0.102 | 0 | 0 |
| 3iq | H2: 3iq FIGARCH-scaled vs LW, Sharpe (IVOL/MINVAR/RP) | 9 | 0.015 | 1.000 | 0.370 | 0 | 0 |
| 3iq | H2: 3iq FIGARCH-scaled vs LW, realised vol (DM sq. returns; IVOL/MINVAR/RP) | 9 | 0.002 | 0.160 | 0.013 | 0 | 4 |
| 3iq | HAR: 3iq 1-day, FIGARCH vs HAR_RV (pooled DM, FZ0; positive = HAR_RV better) | 4 | 0.037 | 0.443 | 0.234 | 0 | 0 |
| core4 | H2: core4 FIGARCH-scaled vs LW, Sharpe (IVOL/MINVAR/RP) | 6 | 0.045 | 1.000 | 0.261 | 0 | 0 |
| core4 | H2: core4 FIGARCH-scaled vs LW, realised vol (DM sq. returns; IVOL/MINVAR/RP) | 6 | 0.163 | 1.000 | 0.419 | 0 | 0 |
| core4 | HAR: core4 1-day, FIGARCH vs HAR_RV (pooled DM, FZ0; positive = HAR_RV better) | 4 | 0.048 | 0.573 | 0.473 | 0 | 0 |
| equity_control | H2: equity_control FIGARCH-scaled vs LW, Sharpe (IVOL/MINVAR/RP) | 6 | 0.069 | 1.000 | 0.192 | 0 | 0 |
| equity_control | H2: equity_control FIGARCH-scaled vs LW, realised vol (DM sq. returns; IVOL/MINVAR/RP) | 6 | 0.000 | 0.001 | 0.001 | 3 | 5 |
- **Weekly robustness:** same sign pattern as M/Q (FIGARCH > LW only at window 750); weekly FIGARCH-scaled has slightly lower vol/CVaR but lower Sharpe.
- **Data flags:** all 35 verifiable flags on HBAR/AVAX/XRP are real moves (2 items unverifiable) (match Binance); nothing masked. Clipping at 8 MAD turns the broad14 H1 Holm p from 0.045 to 0.054.
- **Corrections:** broad14 data start is 2019-01-02; 2020-05-16 is the first out-of-sample date at window 500. Label: "14 of the 20 CoinDesk 20 constituents of the CoinDesk 20 index (weights dated 12 March 2025); hindsight bias".
- **Fixed:** multi-day arch simulations were not seeded (arch 9 ignores `random_state` for 'simulation'); now seeded and verified identical across runs. Multi-day results in `core4_w500_multiday` and the h5/h10 rows of `3iq_w500_3iq` are superseded by `md_fixed_a` / `md_fixed_3iq`. After the fix FIGARCH beats only EGARCH at 5/10 days (Holm 0.036-0.047); no win over GARCH, GJR, GAS or EWMA.


---
## Addendum 6: multi-day results after the seeding fix (replaces all earlier 5/10-day numbers)
Runs: `md_fixed_a` (core4), `md_fixed_3iq`, `md_fixed_equity_control` (window 500, 5 and 10-day, non-overlapping blocks), checked by a second identical core4 run (`md_fixed_b`, 40 of 40 files identical). Mean FZ0 over assets x level x tail (lower is better; EGARCH is the least stable model):

| universe | h | EGARCH | EWMA | FIGARCH | GARCH | GJR | GAS |
|---|---|---|---|---|---|---|---|
| core4 | 5 | -1.319 | -1.250 | -1.392 | -1.374 | -1.406 | n/a |
| core4 | 10 | -0.984 | -0.891 | -1.067 | -1.058 | -1.094 | n/a |
| broad14 | 5 | -1.285 | -1.248 | -1.327 | -1.319 | -1.328 | -1.307 |
| broad14 | 10 | -0.995 | -0.950 | -1.060 | -1.065 | -1.059 | -1.069 |
| equity | 5 | -2.437 | -2.361 | -2.438 | -2.414 | -2.456 | n/a |
| equity | 10 | -2.351 | -2.270 | -2.356 | -2.336 | -2.359 | n/a |

- **Ranking:** GJR is the best or tied-best in core4 and equity, and FIGARCH, GJR, GARCH and GAS are within 0.01-0.03 of each other in broad14 at both horizons; EWMA and EGARCH are clearly worst. FIGARCH is not consistently first.
- **MCS (90%, all cells; after the MCS fix in Addendum 7):** core4 5-day 16 cells (FIGARCH 16, GJR 16, GARCH 16, EGARCH 16, EWMA 15); core4 10-day 16 (EWMA 16, FIGARCH 15, GJR 15, GARCH 14, EGARCH 14); broad14 5-day 56 (EWMA 55, FIGARCH 55, GJR 53, EGARCH 52, GAS 52, GARCH 51); broad14 10-day 52 (EWMA 50, GJR 50, GAS 50, GARCH 49, FIGARCH 48, EGARCH 47); equity 5-day 32 (GJR 32, EWMA 31, FIGARCH 31, GARCH 30, EGARCH 30), 10-day 32 (EGARCH 31, EWMA 31, FIGARCH 31, GARCH 30, GJR 30).
- **Kupiec / CC rejections at 5%:** core4 14 / 4 of 160 cells; broad14 65 / 28 of 672; equity 117 / 95 of 320 (the equity control is poorly calibrated at multi-day horizons for all models). Positive-FZ0 rows: core4 1, broad14 3, equity 0.
- **Pooled DM, FIGARCH vs each model (Holm within horizon-level-tail):** core4 5-day and 10-day 5% param vs EGARCH only (Holm 0.036, 0.039; two more at raw p 0.03 and 0.013 are not Holm-significant); broad14 10-day 5% param vs EGARCH (Holm 0.047, and 0.075 after clipping HBAR/AVAX/XRP); equity 5-day 1% FHS vs EWMA (Holm 0.008); the earlier equity 5-day 1% param win over GARCH is no longer significant (Holm 0.047 to 0.055). No Holm-significant win over GARCH, GJR or GAS anywhere.
- **H1 at multi-day horizons:** not supported. FIGARCH is roughly level with GARCH/GJR/GAS and beats EGARCH (the model with the most replaced fits) and EWMA only. The 1-day verdict (weak, not surviving multiple-testing correction) is unchanged.


---
## Addendum 7: why EGARCH fits are rejected, and the empty MCS sets
**EGARCH rejections (`diag_egarch_rejects.py`, `results/egarch_rejects_*.csv`; guard unchanged).** Every 20-day refit block of EGARCH_t was refit and the first failing check recorded. Rejected blocks: core4 35 of 388 (9.0%), broad14 89 of 1471 (6.1%), equity 340 of 1304 (26.1%).

| universe | not converged (exit 9 = iteration limit, 4 = constraints) | alpha <= 0 | beta >= 1 | sigma floor/cap |
|---|---|---|---|---|
| core4 | 21 | 12 | 1 | 1 |
| broad14 | 53 | 29 | 3 | 4 |
| equity | 134 | 198 | 5 | 3 |

- **Cause: weak identification, not a coding or optimiser-limit problem.** Rejected fits sit near a unit root (median beta 0.95-0.99 against 0.89-0.96 for accepted fits) with alpha near zero or negative (median -0.05 to -0.08; a few blow-ups between -2e4 and -4e7), and the windows have weak volatility clustering: lag-1 autocorrelation of |r| has a median of 0.08-0.15 in rejected blocks against 0.15-0.18 in accepted ones, and the rejection share falls from 13-40% in the lowest clustering quartiles to 2-5% in the top quartile. Rejection is persistent (lag-1 autocorrelation across blocks 0.40-0.41 crypto, 0.60 equity) and concentrated in calm periods (equity 2013-19 and 2023-24: 25-46% of blocks; crypto 2024: 16-22%).
- **More iterations do not fix it:** raising the optimiser limit to 1000 or 5000 rescues only 11 of 53 (broad14), 2 of 21 (core4) and 12 of 134 (equity) non-converged blocks, and none of the 239 alpha <= 0 blocks. The guard is behaving as designed.
- **Effect on comparisons:** FIGARCH's FZ0 edge over EGARCH (1-day, mean over level and tail) is 2 to 4 times larger on replaced days than on the others (core4 -0.025 vs -0.008; broad14 -0.083 vs -0.019; equity -0.042 vs -0.023), but it is negative on non-replaced days as well. So part of FIGARCH's advantage over EGARCH is a fallback effect, which is another reason not to read wins over EGARCH as evidence for long memory.

**Empty MCS sets: a bug, fixed.** `backtests.mcs` gave the last surviving model the running p-value instead of 1, so when every other model was eliminated the last survivor could fall below 0.10 and the set came back empty. By the Hansen-Lunde-Nason convention the last survivor has p = 1 and is always in the set. Fixed (`backtests.py`; regression test in `test_backtests.py`), and `mcs.csv` was recomputed for all baseline folders (`recompute_mcs.py`) and the HAR comparison refreshed. Only the six formerly empty cells changed: core4 XRP 10-day 1% param, broad14 XLM and HBAR 10-day 1% param (all now {EWMA}; every other model is eliminated there, which probably means the arch Student-t tails do worse than EWMA's normal tail there; I did not check this further), and equity GLD 10-day 1% FHS (now {EGARCH}). All other cells and all in-set counts are unchanged, and no headline result is affected.


---
## Addendum 8: full rerun and reproducibility check
The whole pipeline (baselines, multi-day, HAR-RV, diagnostics, DM/MCS, portfolios, all robustness grids, clip sensitivity, data-flag check, power simulations, multiple-testing accounting) was rerun from the same downloaded data on the final code, with the previous results compared file by file (the backup folders were deleted after the comparison) (`compare_runs.py`, tolerance 1e-9).
- **Reproduced exactly (1,209 CSV files):** every arch-family (GARCH, GJR, EGARCH, FIGARCH), EWMA, GAS and HAR-RV forecast; 1-day and seeded multi-day backtests, MCS sets, DM tables; all portfolio results, tests and cost curves; diagnostics; and all five power simulations (identical to the last digit, which confirms the settings I used to rerun them).
- **One model was not reproducible: MS_var.** The statsmodels random start search was not seeded (version 0.15 takes `rng`, not the global NumPy seed that the code set). All 56 MS_var 1-day rows moved between runs (mean FZ0 by up to 0.007; MS_var broad14 FZ0 -2.0358 to -2.0359 after the fix, and pooled DM p-values against MS_var by up to 0.008). Fixed with `rng=0`, regression test added, and the broad14 baseline, clip baseline, DM, HAR comparison and multiple-testing tables regenerated; a repeat MS_var run for three assets was identical to 0.0. No headline result changed (broad14 H1: raw p 0.0075, Holm 0.045 in its cell, 0.47 in the full family; 0.054 after clipping).
- **Corrected test count:** 10096 (6436 primary, 3660 robustness). The older robustness result files (monthly/quarterly) had no bootstrap-volatility columns, so the first count was too low by 800.
- All four test files pass (`test_backtests`, `test_portfolio`, `test_models` incl. multi-day and MS_var reproducibility, `test_har`).


## Addendum 9: short-memory realised-variance comparators (HAR_DW, AR1_RV), one-day, core4 and broad14

Added `HAR_SPECS` in `models.py` (HAR_RV: daily, 5-day, 22-day; HAR_DW: daily and 5-day; AR1_RV: daily only), selected through a `cols` argument of `_har_ols` / `forecast_har` that defaults to the HAR-RV columns. Same OLS on the 500-day window refitted every 20 days, sigma = sqrt(exp(yhat + s2/2)), Student-t and FHS tails, same window-only sigma clip and common sample as HAR_RV. Multi-day use raises `NotImplementedError`. **No existing result changed:** HAR_RV forecasts regenerated for BTC and SOL are identical to the saved files, and `test_models.py`, `test_backtests.py`, `test_portfolio.py` and `test_har.py` (extended with comparator tests) pass. Runs: `results/har_extra_w500` (core4) and `results/har_extra_w500_3iq`; comparison script `run_har_extra.py` (asserts the common-sample T equals HAR_RV's per asset) writes `har_extra_{fz0,beats,cells,dm_pooled,replaced}.csv`. The guard replaced 0% of forecasts for both models.

- **Mean one-day FZ0:** broad14 FIGARCH -2.0733, HAR-RV -2.1125, HAR_DW -2.1145, AR1_RV -2.1122; core4 -2.2345, -2.2917, -2.2889, -2.2935.
- **Cells with lower FZ0 than FIGARCH:** HAR_DW 56/56 (broad14) and 16/16 (core4); AR1_RV 51/56 and 16/16 (HAR-RV 53/56 and 16/16). Against HAR-RV: HAR_DW 33/56 and 6/16; AR1_RV 20/56 and 7/16.
- **Supplementary multiple-testing family (kept separate from `multiple_testing.csv`, which is unchanged and still totals 10,096):** 32 pooled DM tests (2 universes x 4 level-by-tail cells x {HAR_DW, AR1_RV} x {FIGARCH, HAR_RV}); Holm and Benjamini-Hochberg within universe (16 tests each; sensitivity across all 32). 3 of 32 raw p < 0.05, all against FIGARCH (broad14 1% param HAR_DW 0.031, AR1_RV 0.034; core4 1% param HAR_DW 0.049); none survives (smallest within-universe Holm 0.49, BH 0.27; across 32: Holm 0.98, BH 0.36). Against HAR-RV the smallest raw p is 0.100. With this family the study ran 10,128 tests in total.
- **Reading:** a one-lag AR(1) on log realised variance matches the three-lag HAR-RV and is lower than FIGARCH in point estimate, so HAR-RV's advantage over FIGARCH comes from the intraday information, not from long memory or a multi-horizon structure. The differences are not statistically significant.
