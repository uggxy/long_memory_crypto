# PAPER BUNDLE: "Does Long Memory Pay? Volatility Forecasts and Risk-Based Crypto Portfolios"

**Instructions for the assistant reading this.** Use this file to write the paper's introduction, literature review, discussion and conclusion, and to polish the results and methods. Rules: (1) use only the numbers in Parts 3 and 4; do not invent or round differently. (2) Do not invent citations. Part 5 lists sources the methods rely on; cite only those, and mark each `[verify]`. (3) The finding is a negative result; write it as one, without overselling. (4) Figures are attached separately as fig1 to fig5 (PNG/PDF); captions are in Part 2.

## Part 1. Brief
- **Question.** Do models with long memory in volatility (FIGARCH) pay off, for (H1) VaR/ES forecasting and (H2) risk-based crypto portfolios?
- **H1.** FIGARCH gives better-calibrated VaR/ES than GARCH-type models. **Verdict: not supported.**
- **H2.** FIGARCH-scaled risk-based portfolios have lower realised tail risk at similar returns, net of costs. **Verdict: not supported.**
- **Headline findings.**
  1. Long memory in absolute returns is largely carried by variance breaks (core4 raw d 0.34 to 0.44; XRP keeps 4% and SOL 12% after break adjustment).
  2. At one day FIGARCH has the lowest mean FZ0 among the arch-family models in core4 (-2.234, against GJR -2.231, EGARCH -2.225, GARCH -2.221) and in broad14 (-2.073, against GARCH -2.064, GJR -2.056, EGARCH -2.050; lower is better), but the one nominally significant result (broad14, 1% FHS) does not survive multiple-testing correction (Holm p = 0.47 in the full family).
  3. HAR-RV on 5-minute realised variance has lower one-day FZ0 than FIGARCH in 16 of 16 core4 and 53 of 56 broad14 cells, not significant after correction. It uses intraday data the GARCH-type models do not.
  4. Portfolios: CVaR95 is unchanged or slightly worse at monthly and quarterly rebalancing; the broad14 Sharpe gain flips sign with the volatility window and with rebalancing frequency; no Sharpe difference survives correction.
  5. Power: the portfolio test can tell FIGARCH from a static covariance but has little power against GARCH (12% to 36%).
  6. Short-memory realised-variance comparators (HAR_DW: daily and 5-day lags; AR1_RV: one daily lag) do as well as the full HAR-RV, and lower than FIGARCH in point estimate (broad14 mean FZ0 -2.1145, -2.1122 and -2.1125 against -2.0733), but not significantly after correction. So the advantage of HAR-RV over FIGARCH comes from the intraday data, not from a long-memory or multi-horizon structure.
- **Design.** Three universes: core4 (BTC, ETH, SOL, XRP), broad14 (14 of the 20 constituents of the CoinDesk 20 index, weights dated 12 March 2025; hindsight bias), and an equity control (8 ETFs). Rolling 500-day window, refit every 20 days, causal fit guard. 10,096 tests in total, with Holm and Benjamini-Hochberg correction.
- **Target venue / length / tone:** [FILL IN]
- **Papers I must cite:** [FILL IN]

### Decisions still open (the assistant should write neutrally around these)
1. How strongly to word HAR-RV: it beats FIGARCH in most one-day cells, but with intraday data and without significance after correction. Do not claim FIGARCH is misspecified. The comparators HAR_DW and AR1_RV are descriptive: they match HAR-RV and are not significantly better than FIGARCH after correction.
2. EGARCH in the equity control: the guard replaced 26% of its forecasts. Keep it with the caveat in the text.
3. broad14 stays at 14 of the 20 constituents of the CoinDesk 20 index (weights dated 12 March 2025) (NEAR, APT, DOT, ICP, POL, FIL not included). State it as a limitation.

### Limitations to state
USDT is not USD in the realised-variance data; AVAX has 69 missing days that are stitched, and HBAR's first return cannot be verified; broad14 uses today's constituents of the CoinDesk 20 index (weights dated 12 March 2025); the equity control is poorly calibrated for all models; EGARCH fit instability.

## Part 2. Figure captions (draft; figures attached as files)
- **Figure 1. Long memory in absolute returns shrinks for most assets once variance breaks are allowed for.** XLM, SUI, EFA and EEM have no detected break and do not move; SPY keeps 86% of its d. GPH estimate of d on |r| (blue circles) and after dividing |r| by its mean within ICSS-detected variance segments (orange diamonds), for core4, broad14 (14 coins) and the equity control (8 ETFs). Bandwidth n^0.5. Assets without a connecting line have no detected break.
- **Figure 2. Mean FZ0 relative to FIGARCH at 1, 5 and 10 days.** Each marker is a model's mean FZ0 minus FIGARCH's, averaged over assets, VaR level (5%, 1%) and tail method (Student-t, FHS). Right of zero means worse than FIGARCH. HAR-RV is in core4 and broad14 only; GAS and MS-var in broad14 only. The HAR_DW and AR1_RV comparators are not in this figure; see Table 6.
- **Figure 3. HAR-RV against FIGARCH at one day.** Per asset, FZ0(FIGARCH) minus FZ0(HAR-RV); above zero means HAR-RV is better. Small circles are the four level-by-tail cells, diamonds the asset mean. HAR-RV is lower in 69 of 72 asset-cells; no pooled difference survives multiple-testing correction.
- **Figure 4. Robustness of the portfolio Sharpe difference.** FIGARCH-scaled minus Ledoit-Wolf Sharpe (mean of IVOL, MINVAR, RP) for the base case, volatility windows of 750 and 1000 days, excluding 1 May to 31 December 2022, and (broad14 only) dropping each of 14 coins in turn (bar = range, tick = median). Blue = FIGARCH better, orange = worse.
- **Figure 5. Power of the portfolio volatility test.** Share of 100 simulated replications in which FIGARCH-scaled portfolio volatility is significantly lower (5%) than LW-, GARCH- or EWMA-scaled, against the true d of a FIGARCH data-generating process, for T = 1,800 and 3,600 days. At d = 0 the process has constant variance, so beating EWMA there is expected; it is not a short-memory null.

## Part 3. RESULTS SECTION (checked against the saved outputs)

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


## Part 4. METHODS SECTION

# 3. Data and Methods (draft)

> Draft written from the code in `longmem_crypto`. Items marked **[CHECK]** are things I could not confirm from the code and you must fill in or verify. Section and table numbers are placeholders.

## 3.1 Data

**Universes.** We use three universes. *Core4* is BTC, ETH, SOL and XRP; its sample starts on 10 April 2020, the first date Yahoo Finance reports for Solana. *broad14* is 14 of the 20 constituents of the CoinDesk 20 index (weights dated 12 March 2025): BTC, ETH, XRP, SOL, ADA, LINK, AVAX, XLM, SUI, HBAR, LTC, BCH, UNI and AAVE. Six constituents (NEAR, APT, DOT, ICP, POL, FIL) are not included. Because the list is today's list, the universe is subject to hindsight (survivorship) bias in favour of coins that survived and grew. Return data start on 2 January 2019. Coins enter the portfolio only once they have enough history (below), so 8 to 14 coins are eligible at a given rebalance. An *equity control* of eight ETFs (SPY, QQQ, IWM, EFA, EEM, TLT, GLD, DBC; from 2012, business-day calendar) is used to check whether any result is specific to crypto.

**Prices and returns.** Daily closes come from Yahoo Finance (calendar days for crypto, trading days for ETFs). Returns are log returns, and portfolio returns are computed from simple returns. Two known artefacts are handled explicitly. AAVE prices before 3 October 2020 are dropped, because the 0.52 to 53.15 jump is the LEND-to-AAVE token migration and not a return. Every coin's Yahoo series is compared with Binance daily data; the rule flags an error where the two daily returns differ by more than 10 percentage points, or where Yahoo is stale on a day Binance moves more than 2%. No observation was masked on this rule (`results/data_flags.csv`). Two data caveats remain: 69 missing AVAX days are stitched, and HBAR's first return cannot be verified. As a sensitivity check, the returns of HBAR, AVAX and XRP are winsorised at the median ± 8 scaled MAD (full-sample MAD) and the broad14 analysis is rerun.

**Intraday data.** The HAR-RV benchmark uses 5-minute Binance USDT-pair data to compute daily realised variance. USDT is not USD, and we do not adjust for the difference. The realised-variance series start on 1 January 2019 for BTC, ETH, ADA, LTC, XLM and XRP, and later for coins that listed later (LINK 17 Jan 2019, HBAR 30 Sep 2019, BCH 29 Nov 2019, UNI 18 Sep 2020, AVAX 23 Sep 2020, SOL 12 Aug 2020, AAVE 16 Oct 2020, SUI 4 May 2023); all end on 5 December 2026. The out-of-sample forecasts end on 6 December 2026 for crypto and 4 December 2026 for the ETFs. First out-of-sample dates are 24 August 2021 (core4), 16 May 2020 (broad14) and 31 December 2013 (equity control).

## 3.2 Is long memory real? Diagnostics

For each asset we estimate the memory parameter *d* of absolute returns with the Geweke-Porter-Hudak (GPH) log-periodogram regression, using bandwidth m = ⌊n^0.5⌋. To test whether the memory is generated by structural breaks in variance, we locate breaks with the iterated cumulative-sum-of-squares algorithm (ICSS; critical value 1.358, long-run variance correction with Bartlett lags ⌊T^(1/3)⌋, minimum segment 30 days). We then divide |r| by its mean within each segment and re-estimate *d*. The share of *d* that survives the adjustment measures how much of the memory is break-driven. Rolling *d* (500-day window) is also reported.

## 3.3 Volatility and tail-risk models

All models are estimated on a rolling window of 500 days (robustness: 750, 1000 and an expanding window) and re-estimated every 20 days; between re-estimations the conditional variance is filtered forward daily. Every forecast at date *t* uses only returns up to *t−1*. (The code default `WINDOW` is 1000; every main result uses `--window 500`.)

| Model | Specification |
|---|---|
| EWMA | RiskMetrics, λ = 0.94; Gaussian or filtered-historical tails |
| GARCH | GARCH(1,1), Student-t innovations, constant mean |
| GJR | GJR-GARCH(1,1), Student-t |
| EGARCH | EGARCH(1,1), Student-t |
| FIGARCH | FIGARCH(1,d,1), Student-t, `arch` default truncation of 1000 lags (long memory) |
| GAS | Student-t score-driven variance, f<sub>t+1</sub> = ω + β f<sub>t</sub> + α s<sub>t</sub>, variance targeting |
| MS-var | Two-regime Markov-switching variance model (statsmodels `MarkovRegression`) |
| HAR-RV | Log-HAR on 5-minute realised variance, with daily, 5-day mean and 22-day mean lags, estimated by OLS on a 500-day window refitted every 20 days. σ = √exp(ŷ + s²/2). The mean is zero. Student-t ML for ν on standardised residuals |
| HAR_DW | One-day comparator: as HAR-RV but with daily and 5-day lags only (no 22-day term) |
| AR1_RV | One-day comparator: log RV on a single daily lag (AR(1) on log realised variance) |

GARCH, GJR, EGARCH and FIGARCH are fitted with the `arch` package. EGARCH, GAS and MS-var are included as stronger short-memory or regime-switching alternatives to FIGARCH, and HAR-RV as a realised-volatility benchmark that approximates long memory with three components. HAR_DW and AR1_RV are nested short-memory versions of HAR-RV used only at one day, to separate the value of the intraday data from the value of the HAR lag structure.

**Causal fit guard.** Numerical estimation of GARCH-type models on short windows can fail or return degenerate parameters. Every `arch` fit is checked using the estimation window only. We reject a fit if (i) the filtered σ leaves the interval [0.1·std(window), 3·max|r| in the window]; (ii) the model's stationarity condition fails (α + β + γ/2 ≤ 1 + 10⁻⁶ for GARCH and GJR); or (iii) for EGARCH, α₁ ≤ 0 (no volatility response to shocks). After a rejection we use the last accepted parameter vector, and if none exists, EWMA. The `replaced` column in each forecast file records every substitution. Rejections are concentrated in low-volatility-clustering windows, where EGARCH is weakly identified (β ≈ 0.98, α ≈ 0). The EGARCH sensitivity run without the α rule is in `core4_w500_noalpha`. Over the one-day backtests, the guard replaced 9.1% of EGARCH forecasts in core4, 6.1% in broad14 and 26.1% in the equity control. It replaced 0.08% of GJR forecasts in the equity control and none for EWMA, GARCH, FIGARCH, GAS, MS-var or HAR-RV. Because the EGARCH numbers are driven by a rule we added, EGARCH comparisons should be read with that in mind.

**Tail forecasts.** Each model gives VaR and expected shortfall (ES) at α = 5% and 1% through two tail methods. The *parametric* method uses the quantile and ES of the fitted standardised Student-t distribution (ν estimated by ML); EWMA uses the normal. The *filtered historical simulation* (FHS) method uses the empirical quantile and tail mean of the in-window standardised residuals. VaR and ES are stored as return quantiles (negative numbers).

**Multi-day horizons.** For h = 5 and 10 days we use non-overlapping h-day returns, with the forecast made at the start of each block from earlier information only. Non-overlap keeps the Kupiec and Christoffersen tests valid. For `arch` models the h-day return distribution comes from 2,000 simulated paths per block (model innovations for the parametric tail, bootstrapped standardised residuals for FHS). HAR-RV uses direct h-day regressions. Simulation generators are seeded so that results reproduce exactly.

## 3.4 Forecast evaluation

*Calibration.* For each model, asset, horizon, α and tail method we report the hit rate, the Kupiec unconditional-coverage test, the Christoffersen independence and conditional-coverage tests, and the McNeil-Frey ES exceedance test (a one-sided t-test that the standardised ES residual on VaR breaches has mean zero; at least 5 breaches are required).

*Accuracy.* The primary loss is the Fissler-Ziegel FZ0 joint (VaR, ES) score of Patton, Ziegel and Chen (2019), which is strictly consistent for the pair. The pinball loss for VaR is also reported. Lower is better.

*Pairwise tests.* The Diebold-Mariano (1995) test compares losses with a Newey-West variance (⌊T^(1/3)⌋ lags). The main hypothesis (H1) is that FIGARCH has lower FZ0 than GARCH. We also report DM tests pooled across assets.

*Model Confidence Set.* The 90% Model Confidence Set of Hansen, Lunde and Nason (2011) uses the T_max statistic, a circular block bootstrap (1,000 draws, block ⌊T^(1/3)⌋ ), and the FZ0 loss. The last surviving model receives p = 1.

*Multiple testing.* We report raw p-values and p-values adjusted by Holm (family-wise) and Benjamini-Hochberg (false discovery rate). Hypotheses are grouped into families by universe; the full count is 10,096 tests (6,436 primary and 3,660 robustness). A supplementary family of 32 pooled Diebold-Mariano tests (the one-day HAR_DW and AR1_RV comparators against FIGARCH and against HAR-RV, 4 level-by-tail cells per universe, two universes) is corrected separately, within universe (16 tests each) with a 32-test sensitivity version, and is not included in the 10,096 (10,128 tests in all). We report Holm adjustment both within a cell (asset, horizon, α, tail) and within the whole family, because the choice changes the conclusion for the headline result (Section 4).

## 3.5 Portfolio construction

**Rebalancing and eligibility.** Portfolios are rebalanced at the start of each month (baseline), quarter or week. An asset is eligible at a rebalance if it has 365 consecutive finite returns (the portfolio window) and enough history for its volatility model; at least 4 eligible assets are required. The first out-of-sample date is 16 May 2020 for broad14 (500 returns needed). Weights are set at the close of the rebalance day and drift between rebalances.

**Covariance estimators.** All estimators use the trailing 365-day window. (1) *Sample* covariance. (2) *Ledoit-Wolf* (LW) shrinkage covariance. (3) *Model-scaled*: D(σ) R<sub>LW</sub> D(σ), where R<sub>LW</sub> is the Ledoit-Wolf correlation matrix and σ is the vector of volatility forecasts averaged over the coming holding period (21 days for monthly; 7 and 91 for weekly and quarterly) from EWMA, GARCH or FIGARCH. The FIGARCH-scaled version is the *long-memory-informed* covariance. Because correlations are identical across the three scaled versions, differences between them come only from the volatility forecasts.

**Allocation rules.** All rules are long-only and fully invested, with a cap on single weights: 50% (core4), 25% (broad14), 40% (equity). Weights above the cap are redistributed proportionally to uncapped assets. The rules are equal weight (EW); inverse volatility (IVOL); minimum variance (MINVAR; SLSQP); risk parity (RP; the convex problem min ½x′Σx − (1/k)Σlog x, then normalised and capped); and minimum CVaR (MINCVAR; Rockafellar-Uryasev linear programme at 5% on the 365-day scenarios, which uses the sample scenarios and so has no covariance variant).

**Costs and metrics.** A proportional cost of 15 bps per unit of one-way turnover is charged on the first day after each rebalance (robustness grid: 0, 5, 10, 15, 20, 30, 50, 100 bps). We report annualised return and volatility, the Sharpe ratio (zero risk-free rate, 365-day annualisation for crypto), maximum drawdown, CVaR at 95% (reported as a positive loss), and turnover. For each variant we compute the break-even cost at which its Sharpe difference from the baseline changes sign.

**Inference on portfolios.** Sharpe-ratio differences use a paired circular block bootstrap (2,000 draws, block of 10 days) with a 95% interval and a two-sided p-value. Volatility differences are tested with a Diebold-Mariano test on squared portfolio returns and, as a cross-check, with the log ratio ½·log(mean r₁² / mean r₂²), using a paired circular block bootstrap (1,000 draws, block max(10, 2·round(T^(1/3)))). We use the bootstrap as a cross-check on the Diebold-Mariano test on squared portfolio returns, which is the primary volatility test in the multiple-testing families. The two give the same inference in the power study and agree in all but a handful of the empirical tests. The apparent over-rejection of the DM test at d = 0 in the FIGARCH simulation (17–24% for FIGARCH against GARCH) comes from the data-generating process, not from the test, as the next section explains.

## 3.6 Robustness

We repeat the portfolio analysis with (i) volatility windows of 750 and 1000 days; (ii) the period 1 May to 31 December 2022 (Terra/Luna and FTX collapses) excluded (`excl 2022-05..12`) (1 May to 31 December 2022); (iii) each of the 14 coins dropped in turn; (iv) weekly and quarterly rebalancing; (v) the cost grid; (vi) the MAD-clipped returns; and (vii) the equity control. Forecast results are repeated at 1, 5 and 10 days, with the Student-t and FHS tails.

## 3.7 Power simulation

Failing to reject can mean either no effect or no power, so we check how often our portfolio test would detect long memory if it were present. We simulate K = 6 assets for T = 1,800 and 3,600 days. Volatility follows a FIGARCH(1,d,1)-type truncated ARCH(∞) process (truncation 800 lags) with true d ∈ {0, 0.2, 0.4, 0.6}. Shocks are Student-t (6 degrees of freedom) with one common factor (ρ = 0.5), and target volatility is 3.5% a day. In each of 100 replications we run a rolling minimum-variance backtest (500-day volatility window, 365-day correlation window, monthly holding) with Ledoit-Wolf correlations and EWMA-, GARCH- and FIGARCH-scaled volatilities, then test whether FIGARCH-scaled realised volatility is lower than that of each comparator at 5%. One caveat: with the parameter link β = φ + d, d = 0 gives a constant-variance process, not a short-memory GARCH, so d = 0 is not a valid size check. For size we use a separate GARCH(1,1) data-generating process (α = 0.08, β = 0.90). Under that null FIGARCH is judged better than GARCH in 6% (T = 1,800) and 1% (T = 3,600) of replications with the DM test and in 3% and 1% with the bootstrap, so the size is at or below 5%.

## 3.8 Reproducibility

The code, a pinned dependency list (`requirements.lock.txt`), and a manifest of file hashes (`results/manifest.json`) are in the replication package; `REPRODUCE.md` gives the run order. A full rerun reproduces 1,209 output files exactly. Two sources of non-determinism in third-party libraries (the `arch` simulation generator and the statsmodels Markov-switching optimiser) are seeded in the code.


## Part 5. Sources the methods rely on (all `[verify]`; do not add others)
Fissler-Ziegel / Patton-Ziegel-Chen (2019) FZ0 score; Hansen-Lunde-Nason (2011) Model Confidence Set; Diebold-Mariano (1995); Kupiec (1995); Christoffersen (1998); McNeil-Frey (2000) ES test; Barone-Adesi et al. filtered historical simulation; Ledoit-Wolf shrinkage; Rockafellar-Uryasev CVaR optimisation; Geweke-Porter-Hudak (1983); Inclan-Tiao ICSS and its long-run-variance corrected versions; Baillie-Bollerslev-Mikkelsen (1996) FIGARCH; Nelson EGARCH; Glosten-Jagannathan-Runkle; Creal-Koopman-Lucas (2013) GAS; Hamilton regime switching; Corsi (2009) HAR-RV; Holm (1979); Benjamini-Hochberg (1995).
