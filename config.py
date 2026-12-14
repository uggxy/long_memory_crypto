"""Central configuration. Every run records a copy of these settings in results/spec_log.csv."""
TICKERS = {"BTC": "BTC-USD", "ETH": "ETH-USD", "SOL": "SOL-USD", "XRP": "XRP-USD"}
START = "2020-04-10"        # Solana's first Yahoo Finance date is the binding constraint
END = None                  # None = today
# last day used in every sample. The raw Yahoo files were downloaded at 08:02 UTC on 2026-12-06, so their 2026-12-06 row is a partial-day bar;
# Binance RV/close data end on 2026-12-05. Raw files are not edited: this cap is applied when they are read.
SAMPLE_END = "2026-12-05"
ALPHAS = (0.05, 0.01)       # tail probabilities -> 95% and 99% VaR/CVaR
WINDOW = 1000               # estimation window (days); robustness: 500, 750, expanding
REFIT_EVERY = 20            # refit parameters every N days, filter volatility daily in between
EWMA_LAMBDA = 0.94          # RiskMetrics daily
MODELS = ["EWMA", "GARCH_t", "GJR_t", "EGARCH_t", "FIGARCH_t"]
TAILS = ["param", "fhs"]    # parametric quantile of fitted dist, or filtered historical simulation
# causal fit guard for arch models: bounds on filtered sigma, computed from the ESTIMATION window only
SIGMA_FLOOR_MULT = 0.1      # sigma >= SIGMA_FLOOR_MULT * std(window returns)
SIGMA_CAP_MULT = 3          # sigma <= SIGMA_CAP_MULT * max|window returns|
import os
# reject an EGARCH fit if alpha[1] <= 0 (window-only, causal). Set env EGARCH_ALPHA_RULE=0 for the sensitivity run.
EGARCH_ALPHA_RULE = os.environ.get("EGARCH_ALPHA_RULE", "1") != "0"
# numeric tolerance on the GARCH/GJR condition alpha+beta+gamma/2 <= 1. arch itself constrains this sum to <= 1, and converged
# fits land exactly ON the boundary (1.000000), so a strict "< 1" rejected valid IGARCH-type solutions while FIGARCH (which is
# never covariance-stationary) had no equivalent test. Set env STATIONARITY_TOL=-1e-9 to restore the old strict rule.
STATIONARITY_TOL = float(os.environ.get("STATIONARITY_TOL", "1e-6"))

# ---- portfolio layer (phase 2) ----
PORT_REBAL = "MS"           # month-start rebalancing
PORT_WINDOW = 365           # window for sample / shrinkage correlation and scenario returns
PORT_HORIZON = 21           # vol forecasts are averaged over the holding month
PORT_MAX_W = 0.50           # long-only, max weight per coin
PORT_COST_BPS = 15          # one-way cost per unit of turnover; robustness: 10, 20, 0, 50
PORT_VOL_MODELS = ["EWMA", "GARCH_t", "FIGARCH_t"]   # models used to scale volatilities
PORT_CVAR_ALPHA = 0.05


# ---- universes ----
# core4 = original design. broad14 (internal key "3iq", kept for backward compatibility) = 14 of the 20 CoinDesk 20 constituents (weights dated 12 March 2025); hindsight bias.
# Missing from the list: NEAR, APT, DOT, ICP, POL, FIL (not added). Yahoo tickers for SUI and UNI carry numeric suffixes;
# download() skips and reports any ticker Yahoo rejects, so fix the symbol here if one fails.
# WARNING: using today's constituents is a hindsight (survivorship) choice, state this in the paper.
UNIVERSES = {
    "core4": {"BTC": "BTC-USD", "ETH": "ETH-USD", "SOL": "SOL-USD", "XRP": "XRP-USD"},
    "3iq": {"BTC": "BTC-USD", "ETH": "ETH-USD", "XRP": "XRP-USD", "SOL": "SOL-USD", "ADA": "ADA-USD",
            "LINK": "LINK-USD", "AVAX": "AVAX-USD", "XLM": "XLM-USD", "SUI": "SUI20947-USD", "HBAR": "HBAR-USD",
            "LTC": "LTC-USD", "BCH": "BCH-USD", "UNI": "UNI7083-USD", "AAVE": "AAVE-USD"},
    # all20 (robustness, results/extra/all20 only): broad14 + the six remaining CoinDesk 20 constituents (weights dated 12 March 2025)
    "all20": {"BTC": "BTC-USD", "ETH": "ETH-USD", "XRP": "XRP-USD", "SOL": "SOL-USD", "ADA": "ADA-USD",
              "LINK": "LINK-USD", "AVAX": "AVAX-USD", "XLM": "XLM-USD", "SUI": "SUI20947-USD", "HBAR": "HBAR-USD",
              "LTC": "LTC-USD", "BCH": "BCH-USD", "UNI": "UNI7083-USD", "AAVE": "AAVE-USD",
              "NEAR": "NEAR-USD", "APT": "APT21794-USD", "DOT": "DOT-USD", "ICP": "ICP-USD", "POL": "POL28321-USD", "FIL": "FIL-USD"},
    "3iq_legacy": {"BTC": "BTC-USD", "ETH": "ETH-USD", "LTC": "LTC-USD", "ADA": "ADA-USD", "LINK": "LINK-USD",
                   "AVAX": "AVAX-USD", "XLM": "XLM-USD", "DOT": "DOT-USD", "SOL": "SOL-USD", "XTZ": "XTZ-USD",
                   "ALGO": "ALGO-USD"},   # 2022 3iQ Global Cryptoasset Fund holdings (MATIC, FTT omitted: renamed / collapsed)
    "equity_control": {"SPY": "SPY", "QQQ": "QQQ", "IWM": "IWM", "EFA": "EFA", "EEM": "EEM", "TLT": "TLT",
                       "GLD": "GLD", "DBC": "DBC"},
}
UNIVERSE_ALIASES = {"broad14": "3iq"}                      # public name -> internal key (results/cache/CSV still use "3iq")
UNIVERSE_LABELS = {"3iq": "broad14 (14 coins)"}             # display label; other universes display their key
UNIVERSE_CHOICES = "{core4,broad14,3iq_legacy,equity_control}"
UNIVERSE_HELP = "universe: core4, broad14 (14 of the 20 CoinDesk 20 constituents), 3iq_legacy, equity_control; '3iq' is a deprecated alias of broad14"


def resolve_universe(name):
    """Map a public universe name or deprecated alias to the internal key. 'broad14' and '3iq' -> '3iq'."""
    key = UNIVERSE_ALIASES.get(name, name)
    if key not in UNIVERSES:
        raise ValueError(f"unknown universe {name!r}; choose from {UNIVERSE_CHOICES} ('3iq' is a deprecated alias of broad14)")
    return key


def universe_arg(name):
    """argparse `type=` for --universe: returns the internal key."""
    import argparse
    try:
        return resolve_universe(name)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e))


def universe_label(key):
    return UNIVERSE_LABELS.get(key, key)


UNIVERSE_START = {"core4": "2020-04-10", "3iq": "2019-01-01", "3iq_legacy": "2019-01-01", "equity_control": "2012-01-01", "all20": "2019-01-01"}
UNIVERSE_CALENDAR = {"core4": "daily", "3iq": "daily", "3iq_legacy": "daily", "equity_control": "business", "all20": "daily"}
UNIVERSE_WMAX = {"core4": 0.50, "3iq": 0.25, "3iq_legacy": 0.30, "equity_control": 0.40, "all20": 0.25}
MIN_ASSETS = 4              # minimum number of eligible coins at a rebalance date
COST_GRID_BPS = [0, 5, 10, 15, 20, 30, 50, 100]
EXTRA_MODELS = ["GAS_t", "MS_var"]   # stronger baselines added in phase 3

# known-bad early prices (Yahoo artefacts). Prices BEFORE the given date are set to NaN for that asset, so the asset starts
# after the artefact. AAVE: 0.52 -> 53.15 (x100) on 2020-10-03 is the LEND->AAVE token migration, not a market return.
# all20 additions: FIL, Yahoo history before the Filecoin mainnet / Binance listing (2020-10-15) is pre-launch data (3.0 in Jan 2019, 16-20 in Sept 2020);
# POL, Yahoo's POL28321-USD series is MATIC history before the MATIC->POL migration, so POL starts on 2024-09-13 (first Binance POLUSDT day), no stitching.
ASSET_FIRST_VALID = {"AAVE": "2020-10-03", "FIL": "2020-10-15", "POL": "2024-09-13"}

# Sensitivity switch (default off): clip these coins' daily returns at median +/- 8 scaled MAD (full-sample MAD), e.g. CLIP_MAD_COINS=HBAR,AVAX,XRP
CLIP_MAD_COINS = [x for x in os.environ.get("CLIP_MAD_COINS", "").split(",") if x]
CLIP_MAD_K = 8.0
