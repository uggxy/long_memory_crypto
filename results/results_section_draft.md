# Results (draft)

*Draft for the paper's results section. All numbers are from the final runs in `results/` (window 500, refit every 20 days, causal fit guard, 15 bps costs unless stated). Table references are placeholders to renumber. Items marked [CHECK] need a decision or a number the pipeline does not yet produce.*

## 5.1 Data and the long-memory diagnostics

Three samples are used. **Core4** (BTC, ETH, SOL, XRP) has 2,431 daily returns from 11 April 2020, with the out-of-sample period starting 24 August 2021 (1,931 days). **broad14** is 14 of the 20 constituents of the CoinDesk 20 index (weights dated 12 March 2025; NEAR, APT, DOT, ICP, POL and FIL are not included), a choice with hindsight bias: eight coins have returns from 2 January 2019 and a first out-of-sample date of 16 May 2020, and the six younger coins enter once they have 500 returns (the last, SUI, on 15 September 2024). The **equity control** is eight ETFs (SPY, QQQ, IWM, EFA, EEM, TLT, GLD, DBC) with 3,752 business-day returns from January 2012 and out-of-sample returns from 31 December 2013. Prices are Yahoo daily closes. Every large flagged return in HBAR, AVAX and XRP (34 returns beyond 8 MAD, one stale price) matches the Binance daily close and was kept; two items cannot be verified because Binance has no data for those dates (HBAR's first return and AVAX's 69 missing days, which are stitched in the estimation windows).

Long memory is present in absolute returns but is largely carried by structural breaks (Table 1). GPH estimates of d on |r| are 0.29 to 0.64 for 13 of the 14 broad14 coins (SUI, with 1,313 returns, is 0.05 and not distinguishable from zero), 0.34 to 0.44 in core4 and 0.23 to 0.44 in the equity control (standard errors 0.08 to 0.11). After allowing for variance breaks (ICSS), the estimates fall to 0.02 to 0.36. XRP keeps 4% of its d and SOL 12% in core4; BTC and ETH keep 45% to 49%. In broad14 the break-adjusted d is at or below 0.12 for BTC, XRP, SOL, ADA, SUI and UNI and 0.21 to 0.36 for ETH, LINK, AVAX, XLM, HBAR, LTC, BCH and AAVE. The equity control behaves similarly (DBC's break-adjusted d is negative). The correct reading is that the long-memory evidence is weak and asset-specific once breaks are allowed for, which sets up the question of whether a model that builds in hyperbolic decay can pay.

**Table 1. GPH d on |r|, raw and after variance-break adjustment** (`results/diagnostics_*/memory_diagnostics.csv`)

| Universe | Asset | d (raw) | breaks | d (break-adjusted) | share kept |
|---|---|---|---|---|---|
| core4 | BTC / ETH / SOL / XRP | 0.43 / 0.41 / 0.34 / 0.44 | 1 / 2 / 3 / 2 | 0.21 / 0.18 / 0.04 / 0.02 | 49% / 45% / 12% / 4% |
| broad14 | range over 14 coins | 0.05 (SUI) to 0.64 (AVAX) | 0 to 4 | 0.02 to 0.36 | 4% (XRP) to 100% (XLM, SUI) |
| equity | range over 8 ETFs | 0.23 to 0.44 | 0 to 7 | -0.03 to 0.28 | -7% (DBC) to 100% (EFA, EEM) |

## 5.2 One-day VaR and ES

All models are estimated on a rolling 500-day window with Student-t innovations and are evaluated with two tail methods (parametric Student-t and filtered historical simulation) at the 5% and 1% levels. A causal fit guard (window-only sigma bounds, stationarity checks, fallback to the last accepted parameters, then EWMA) is applied to every arch-family model; GARCH, GJR and FIGARCH are essentially never replaced (GJR in 0.08% of equity blocks), while EGARCH is replaced in 9.1% of blocks in core4, 6.1% in broad14 and 26.1% in the equity control. The reason is weak identification: rejected EGARCH fits sit near a unit root in windows with weak volatility clustering, and raising the optimiser iteration limit to 1,000 or 5,000 rescues only 25 of the 208 non-converged blocks (2 of 21 in core4, 11 of 53 in broad14, 12 of 134 in the equity control) and none of the 239 blocks rejected for a non-positive alpha.

**Table 2. One-day backtests** (mean FZ0, lower is better; Kupiec / Christoffersen CC rejections at 5% out of the number of asset x level x tail cells)

| Model | core4 FZ0 | core4 Kup / CC (of 16) | broad14 FZ0 | broad14 Kup / CC (of 56) | Equity FZ0 | Equity Kup / CC (of 32) |
|---|---|---|---|---|---|---|
| EWMA | -2.147 | 4 / 9 | -2.003 | 12 / 17 | -3.432 | 14 / 14 |
| GARCH-t | -2.221 | 2 / 5 | -2.064 | 4 / 7 | -3.497 | 17 / 15 |
| GJR-t | -2.231 | 3 / 5 | -2.056 | 5 / 5 | -3.504 | 17 / 18 |
| EGARCH-t | -2.225 | 0 / 3 | -2.050 | 3 / 13 | -3.471 | 19 / 19 |
| **FIGARCH-t** | **-2.234** | 0 / 4 | **-2.073** | 1 / 8 | -3.499 | 15 / 17 |
| GAS-t | -- | -- | -2.059 | 2 / 12 | -- | -- |
| MS-var | -- | -- | -2.036 | 2 / 7 | -- | -- |

FIGARCH has the lowest mean FZ0 in broad14 (-2.073, against GARCH -2.064, GJR -2.056 and EGARCH -2.050, i.e. by 0.009, 0.017 and 0.023) and in core4 (by 0.003 against GJR, 0.013 against GARCH); in the equity control GJR is lowest and FIGARCH second (-3.499 against -3.504). Calibration is acceptable in the crypto samples for every arch model (a handful of rejections out of 16 to 56 cells), EWMA is clearly the worst, and the equity control is poorly calibrated for all models (about half of the cells rejected), so it is a weak control for this question. The 90% Model Confidence Set contains FIGARCH in every 1-day crypto cell (16 of 16 and 56 of 56) and in 30 of 32 equity cells, but it also contains GARCH, GJR and EGARCH in essentially every cell, so the MCS does not separate them.

Pairwise Diebold-Mariano tests on FZ0 (FIGARCH against each other model, pooled over assets) give one nominally significant crypto result: in broad14, FIGARCH beats GARCH, EGARCH, GJR and MS-var at 1% with filtered historical simulation (raw p = 0.0075 to 0.011; Holm p = 0.045 within its 6-comparison cell). It is not reproduced in core4, it is not significant under the Holm correction across the full family of 64 pooled broad14 tests (Holm p = 0.47), and it falls to Holm p = 0.054 when HBAR, AVAX and XRP returns are clipped at 8 MAD. The honest summary is a small, fragile improvement in the extreme tail, not a calibration improvement.

## 5.3 Multi-day VaR and ES

Five- and ten-day VaR/ES use non-overlapping blocks (193 to 386 blocks per core4 asset, 81 to 479 per broad14 asset) and simulated paths. Averaged over assets, GJR is the best or tied-best model in core4 and the equity control; FIGARCH, GJR, GARCH and GAS are within about 0.02 of each other in broad14; EWMA and EGARCH are worst (Table 3). FIGARCH beats only EGARCH (core4 5-day and 10-day, 5% parametric tails, Holm 0.036 and 0.039; broad14 10-day, Holm 0.047) and EWMA (equity 5-day, 1% FHS, Holm 0.008) after multiple-testing correction, and never GARCH, GJR or GAS. FIGARCH's one-day FZ0 edge over EGARCH (mean over level and tail) is about 2 to 4 times larger in blocks where EGARCH's fit was replaced than in the others (core4 -0.025 against -0.008; broad14 -0.083 against -0.019; equity control -0.042 against -0.023), although it is negative in the non-replaced blocks too. Part of that edge is therefore a fallback effect, and wins over EGARCH should not be read as evidence for long memory. The hypothesis that FIGARCH forecasts multi-day risk better is not supported.

**Table 3. Multi-day mean FZ0** (seeded reruns; `md_fixed_*`)

| Universe | h | EWMA | GARCH | GJR | EGARCH | FIGARCH | GAS |
|---|---|---|---|---|---|---|---|
| core4 | 5 | -1.250 | -1.374 | -1.406 | -1.319 | -1.392 | -- |
| core4 | 10 | -0.891 | -1.058 | -1.094 | -0.984 | -1.067 | -- |
| broad14 | 5 | -1.248 | -1.319 | -1.328 | -1.285 | -1.327 | -1.307 |
| broad14 | 10 | -0.950 | -1.065 | -1.059 | -0.995 | -1.060 | -1.069 |
| equity | 5 | -2.361 | -2.414 | -2.456 | -2.437 | -2.438 | -- |
| equity | 10 | -2.270 | -2.336 | -2.359 | -2.351 | -2.356 | -- |

## 5.4 A realised-variance benchmark: HAR-RV

Long memory is usually benchmarked against a HAR model on realised variance. Daily RV is built from Binance 5-minute USDT-pair klines (0% to 0.6% of days missing per coin; USDT is not USD, so RV is a volatility proxy for the Yahoo USD returns, which remain the evaluated series). The log-HAR (daily, 5-day and 22-day lags) is fitted by OLS on the same 500-day rolling window with Student-t and FHS tails and the same guard bounds. On the common sample (which equals each asset's normal out-of-sample period) **HAR-RV has a lower FZ0 than FIGARCH in 16 of 16 core4 cells and 53 of 56 broad14 cells at one day** (mean gap 0.04 in broad14 and 0.06 in core4; pooled DM raw p = 0.037 to 0.080 for the parametric tails and 0.12 to 0.16 for FHS), but no pooled test survives a multiple-testing correction (smallest Holm p 0.44 in broad14 and 0.57 in core4). At five and ten days neither wins consistently (FIGARCH has the lower FZ0 in 32 to 33 of 56 broad14 cells, 8 to 9 of 16 core4 cells; smallest pooled p = 0.069). Both are in the MCS in 92% to 100% of cells. Long memory therefore does not pay relative to a realised-variance benchmark that needs no long-memory parameter: HAR-RV matches or beats FIGARCH, and where FIGARCH is ahead the gaps are within noise. [CHECK: this uses intraday data the arch models do not use, so the comparison shows what intraday information adds, not that FIGARCH is misspecified.]

**Short-memory realised-variance comparators.** To see whether HAR-RV's advantage comes from its multi-horizon structure or only from the intraday data, we add two nested comparators at one day, fitted exactly like HAR-RV (same OLS, window, refit, sigma formula, tails, guard and common sample): HAR_DW (daily and 5-day lags, no 22-day term) and AR1_RV (a single daily lag). The guard never replaced a forecast for either model. Both do as well as HAR-RV (Table 6): mean FZ0 is -2.1145 (HAR_DW), -2.1122 (AR1_RV) and -2.1125 (HAR-RV) in broad14, and -2.2889, -2.2935 and -2.2917 in core4, against -2.0733 and -2.2345 for FIGARCH. HAR_DW has a lower FZ0 than FIGARCH in 56 of 56 broad14 cells and 16 of 16 core4 cells, and AR1_RV in 51 of 56 and 16 of 16. Against HAR-RV neither is consistently better (HAR_DW lower in 33 of 56 broad14 and 6 of 16 core4 cells; AR1_RV in 20 of 56 and 7 of 16), and no pooled difference from HAR-RV is significant (smallest raw p = 0.100). Against FIGARCH, three of the 16 pooled tests per universe reach a raw p below 0.05 (broad14 1% parametric: HAR_DW p = 0.031, AR1_RV p = 0.034; core4 1% parametric: HAR_DW p = 0.049), but none survives correction within this supplementary family (smallest Holm p = 0.49, smallest Benjamini-Hochberg p = 0.27; Holm and BH p-values across both universes are at least 0.98 and 0.36). A one-lag autoregression on log realised variance therefore matches the three-lag HAR-RV and beats FIGARCH in point estimate, so the gain over FIGARCH comes from the intraday information and not from long memory or a multi-horizon structure; the differences are not statistically significant.

**Table 6. One-day mean FZ0, realised-variance comparators** (common sample; lower is better; cells where the model has a lower FZ0 than FIGARCH in brackets, out of 16 core4 and 56 broad14)

| Universe | Cell | FIGARCH | HAR-RV | HAR_DW | AR1_RV |
|---|---|---|---|---|---|
| core4 | 5% param | -2.4765 | -2.5102 | -2.5045 | -2.5074 |
| core4 | 5% FHS | -2.4693 | -2.4977 | -2.4943 | -2.4963 |
| core4 | 1% param | -2.0067 | -2.0920 | -2.0922 | -2.0981 |
| core4 | 1% FHS | -1.9855 | -2.0670 | -2.0647 | -2.0720 |
| core4 | all cells | -2.2345 | -2.2917 (16) | -2.2889 (16) | -2.2935 (16) |
| broad14 | 5% param | -2.3150 | -2.3439 | -2.3424 | -2.3429 |
| broad14 | 5% FHS | -2.3078 | -2.3297 | -2.3285 | -2.3279 |
| broad14 | 1% param | -1.8468 | -1.9068 | -1.9116 | -1.9097 |
| broad14 | 1% FHS | -1.8238 | -1.8697 | -1.8755 | -1.8683 |
| broad14 | all cells | -2.0733 | -2.1125 (53) | -2.1145 (56) | -2.1122 (51) |

## 5.5 Portfolios

Risk-based portfolios (equal weight, inverse volatility, minimum variance, risk parity, minimum CVaR) are built from covariance matrices that are sample, Ledoit-Wolf (LW), or LW correlations scaled by EWMA, GARCH or FIGARCH volatility forecasts over the holding period, with a weight cap (core4 50%, broad14 25%, equity 40%), weekly, monthly and quarterly rebalancing, and a 15 bps cost.

**Table 4. Portfolios (15 bps; IVOL / MINVAR / RP; FIGARCH-scaled against LW)**

| Universe | Freq | Sharpe LW | Sharpe FIGARCH | Vol LW | Vol FIGARCH | CVaR95 LW | CVaR95 FIGARCH |
|---|---|---|---|---|---|---|---|
| core4 | M | 0.37 / 0.43 / 0.38 | 0.33 / 0.27 / 0.33 | 0.63 / 0.59 / 0.63 | 0.63 / 0.58 / 0.63 | 0.075 / 0.071 / 0.075 | 0.075 / 0.071 / 0.075 |
| core4 | Q | 0.36 / 0.34 / 0.37 | 0.33 / 0.18 / 0.33 | 0.63 / 0.60 / 0.64 | 0.63 / 0.59 / 0.63 | 0.075 / 0.072 / 0.076 | 0.076 / 0.073 / 0.076 |
| broad14 | M | 0.77 / 0.93 / 0.77 | 0.80 / 1.00 / 0.80 | 0.75 / 0.72 / 0.75 | 0.75 / 0.73 / 0.75 | 0.091 / 0.085 / 0.091 | 0.091 / 0.086 / 0.091 |
| broad14 | Q | 0.68 / 0.77 / 0.67 | 0.73 / 1.00 / 0.72 | 0.75 / 0.73 / 0.75 | 0.76 / 0.76 / 0.76 | 0.092 / 0.086 / 0.092 | 0.092 / 0.087 / 0.092 |
| broad14 | W | 0.76 / 0.90 / 0.76 | 0.74 / 0.79 / 0.75 | 0.74 / 0.70 / 0.74 | 0.74 / 0.69 / 0.74 | 0.091 / 0.084 / 0.091 | 0.090 / 0.083 / 0.090 |
| equity | M | 0.60 / 0.56 / 0.59 | 0.60 / 0.45 / 0.57 | 0.115 / 0.088 / 0.097 | 0.111 / 0.086 / 0.094 | 0.017 / 0.013 / 0.014 | 0.017 / 0.013 / 0.014 |
| equity | Q | 0.62 / 0.58 / 0.61 | 0.59 / 0.49 / 0.56 | 0.115 / 0.088 / 0.098 | 0.113 / 0.088 / 0.096 | 0.017 / 0.013 / 0.014 | 0.017 / 0.013 / 0.014 |

(Core4 weekly is in the robustness table; core4 FIGARCH-scaled is below LW at every frequency.)

**Tail risk is not lower.** FIGARCH-scaled CVaR95 is within 0.0003 of LW at monthly and quarterly rebalancing in both crypto samples (broad14: lower in 24 of 108 robustness cells, median difference +0.00003 monthly and +0.0003 quarterly; core4: lower in 11 of 24, median -0.0002 monthly and +0.0002 quarterly); the only systematic reduction is at weekly rebalancing in broad14 (CVaR95 lower in 53 of 54 robustness cells, by a median 0.0006 on a base of about 0.09), and it comes with lower returns and a lower Sharpe. The equity control shows a small and statistically clear volatility reduction (FIGARCH vol 0.3% to 4% lower than LW, from the log vol ratio; raw p < 0.02 in 5 of 6 tests, Holm-significant in 3) with a lower Sharpe in all 6 cells.

**Returns net of costs.** In core4, FIGARCH-scaled has a lower Sharpe than LW in all cells and never breaks even. In broad14 at monthly and quarterly rebalancing FIGARCH-scaled has a higher Sharpe at every cost from 0 to 100 bps (the "dominates" cells), by 0.03 (IVOL, RP, monthly) to 0.23 (MINVAR, quarterly), but the gain is driven by higher returns, not lower tail risk, and none of the nine Sharpe differences is significant after correction (raw p from 0.014 to 0.52). At weekly rebalancing the sign reverses.

**Table 5. Robustness: FIGARCH-scaled minus LW Sharpe, mean of IVOL / MINVAR / RP**

| Universe | Configuration | M | Q | W |
|---|---|---|---|---|
| core4 | base (window 500) | -0.081 | -0.078 | -0.159 |
| core4 | vol window 750 | +0.046 | +0.079 | +0.047 |
| core4 | vol window 1000 | -0.208 | -0.189 | -0.126 |
| core4 | exclude 2022-05 to 2022-12 | -0.100 | -0.073 | -0.178 |
| broad14 | base (window 500) | +0.040 | +0.110 | -0.047 |
| broad14 | vol window 750 | +0.057 | +0.048 | -0.021 |
| broad14 | vol window 1000 | -0.049 | -0.116 | -0.038 |
| broad14 | exclude 2022-05 to 2022-12 | +0.030 | +0.112 | -0.049 |
| broad14 | drop-one-coin (14 runs), range | +0.020 to +0.065 | +0.049 to +0.135 | -0.072 to -0.008 |

The sign depends on the volatility-model window (positive at 750 in core4 at every frequency and in broad14 at M and Q but not W; negative at 1000 in both universes) and on rebalancing frequency (positive in broad14 at M and Q in all 14 drop-one runs, and in all 42 coin x rule cells; negative at W in 41 of 42 cells). It does not depend on any single coin or on the 2022 episode. A result that flips sign with the estimation window and the rebalancing interval is not a stable economic effect.

## 5.6 Statistical power and multiple testing

Two checks qualify every null result above. **Power:** in simulations with a FIGARCH(1,d,1) data-generating process, the portfolio-level FIGARCH-versus-GARCH volatility test has power of 12% to 36% for d = 0.2 to 0.6 (T = 1,800 and 3,600; 100 replications per cell, so about 4 percentage points of Monte Carlo error), against 24% to 99% for FIGARCH versus the static LW baseline; under a GARCH(1,1) data-generating process it rejects in favour of FIGARCH in 6% (T = 1,800) and 1% (T = 3,600) of replications, with a block-bootstrap alternative giving the same inference. So the data can say that scaling by any volatility forecast reduces volatility relative to a static covariance, but cannot reliably say that FIGARCH is better than GARCH. **Multiple testing:** the study ran 10,096 tests in total (6,436 in the primary families, 3,660 in the robustness grids), plus a separate supplementary family of 32 pooled tests for the HAR_DW and AR1_RV comparators (none significant after correction). Holm and Benjamini-Hochberg are applied within each family and universe; after correction no portfolio Sharpe difference is significant in any universe, the broad14 one-day FIGARCH result is not significant, and no pooled FIGARCH-versus-HAR-RV difference is significant (per asset, 1 of 48 core4 and 2 of 168 broad14 tests survive Holm). Among the portfolio volatility tests, the survivors are the equity-control reductions (3 of 6 Holm) and, under Benjamini-Hochberg only, four broad14 results with opposite signs: FIGARCH-scaled volatility is lower at weekly rebalancing (IVOL and RP, p = 0.009 and 0.011) and higher at quarterly rebalancing (IVOL and RP, p = 0.002 and 0.003). The sign again depends on the rebalancing frequency.

## 5.7 Verdicts

**H1 (FIGARCH gives better-calibrated VaR/ES than GARCH-type models): not supported.** At one day, FIGARCH has the lowest mean FZ0 in the broad14 sample and one nominally significant cell that does not survive correction or data-cleaning sensitivity; it is level with GJR in core4 and behind GJR/GARCH in the equity control. At 5 and 10 days it beats only EGARCH and EWMA. HAR-RV matches or beats it at one day.

**H2 (FIGARCH-scaled risk-based portfolios have lower realised tail risk at similar returns, net of costs): not supported.** CVaR95 is unchanged or slightly worse at monthly and quarterly rebalancing, slightly lower at weekly rebalancing but with a lower Sharpe, and the broad14 Sharpe gain is window-dependent and not significant after correction. The break-even cost is "never" in core4 (all cells) and in 5 of 6 equity cells (the sixth, monthly IVOL, is better only below some cost and not significantly), and "dominates" (no break-even) in the broad14 monthly and quarterly cells where the gain is a return effect.

**Limitations to state:** broad14 is 14 of the 20 constituents of the CoinDesk 20 index (weights dated 12 March 2025) and uses today's constituents (hindsight bias); results use one price source (Yahoo) plus Binance for RV; USDT is not USD; EGARCH's fit instability and the 26% replacement rate in the equity control limit comparisons with that model; the equity control is poorly calibrated for all models.
