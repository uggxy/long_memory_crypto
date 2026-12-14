#!/bin/bash
set -e
cd "$(dirname "$0")"
export PYTHONWARNINGS=ignore
echo '== baseline runs'
echo '-- core4_w500 core4'; .venv/bin/python run_baseline.py --universe core4 --window 500 --refit 20 --tag core4_w500 --jobs 10 --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t --horizons 1
echo '-- core4_w500_noalpha core4'; EGARCH_ALPHA_RULE=0 .venv/bin/python run_baseline.py --universe core4 --window 500 --refit 20 --tag core4_w500_noalpha --jobs 10 --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t --horizons 1
echo '-- md_fixed_a core4'; .venv/bin/python run_baseline.py --universe core4 --window 500 --refit 20 --tag md_fixed_a --jobs 10 --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t --horizons 5 10
echo '-- md_fixed 3iq'; .venv/bin/python run_baseline.py --universe broad14 --window 500 --refit 20 --tag md_fixed --jobs 10 --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t GAS_t --horizons 5 10
echo '-- har_w500 core4'; .venv/bin/python run_baseline.py --universe core4 --window 500 --refit 20 --tag har_w500 --jobs 10 --models HAR_RV --horizons 1 5 10
echo '-- har_w500 3iq'; .venv/bin/python run_baseline.py --universe broad14 --window 500 --refit 20 --tag har_w500 --jobs 10 --models HAR_RV --horizons 1 5 10
echo '-- clip8_md 3iq'; CLIP_MAD_COINS=HBAR,AVAX,XRP .venv/bin/python run_baseline.py --universe broad14 --window 500 --refit 20 --tag clip8_md --jobs 10 --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t GAS_t --horizons 5 10
echo '-- 3iq_w500 3iq'; .venv/bin/python run_baseline.py --universe broad14 --window 500 --refit 20 --tag 3iq_w500 --jobs 10 --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t GAS_t MS_var --horizons 1
echo '-- clip8_w500 3iq'; CLIP_MAD_COINS=HBAR,AVAX,XRP .venv/bin/python run_baseline.py --universe broad14 --window 500 --refit 20 --tag clip8_w500 --jobs 10 --models EWMA GARCH_t GJR_t EGARCH_t FIGARCH_t GAS_t MS_var --horizons 1
echo '-- har_extra_w500 core4'; .venv/bin/python run_baseline.py --universe core4 --window 500 --refit 20 --tag har_extra_w500 --jobs 10 --models HAR_DW AR1_RV --horizons 1
echo '-- har_extra_w500 3iq'; .venv/bin/python run_baseline.py --universe broad14 --window 500 --refit 20 --tag har_extra_w500 --jobs 10 --models HAR_DW AR1_RV --horizons 1
.venv/bin/python recompute_mcs.py --dir core4_w500 --universe core4
.venv/bin/python recompute_mcs.py --dir core4_w500_noalpha --universe core4
.venv/bin/python recompute_mcs.py --dir md_fixed_a --universe core4
.venv/bin/python recompute_mcs.py --dir 3iq_w500_3iq --universe broad14
.venv/bin/python recompute_mcs.py --dir clip8_w500_3iq --universe broad14
.venv/bin/python recompute_mcs.py --dir clip8_md_3iq --universe broad14
.venv/bin/python recompute_mcs.py --dir md_fixed_3iq --universe broad14
.venv/bin/python run_dm_fz0.py --dir core4_w500 --universe core4 > /dev/null
.venv/bin/python run_dm_fz0.py --dir md_fixed_a --universe core4 > /dev/null
.venv/bin/python run_dm_fz0.py --dir 3iq_w500_3iq --universe broad14 > /dev/null
.venv/bin/python run_dm_fz0.py --dir clip8_w500_3iq --universe broad14 > /dev/null
.venv/bin/python run_dm_fz0.py --dir clip8_md_3iq --universe broad14 > /dev/null
.venv/bin/python run_dm_fz0.py --dir md_fixed_3iq --universe broad14 > /dev/null
.venv/bin/python run_har_compare.py --universe core4 > /dev/null
.venv/bin/python run_har_compare.py --universe broad14 > /dev/null
.venv/bin/python run_har_extra.py > /dev/null
.venv/bin/python diag_egarch_rejects.py --universe core4 --jobs 10 > /dev/null
.venv/bin/python diag_egarch_rejects.py --universe broad14 --jobs 10 > /dev/null
.venv/bin/python diagnostics.py --universe core4 --roll 500 > /dev/null
.venv/bin/python diagnostics.py --universe broad14 --roll 500 > /dev/null
.venv/bin/python check_flags.py > /dev/null
echo '== portfolio runs'
echo '-- portfolio core4'; .venv/bin/python run_portfolio.py --universe core4 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.5 --tag portfolio --jobs 6 > /dev/null
echo '-- portfolio 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag portfolio --jobs 6 > /dev/null
echo '-- har core4'; .venv/bin/python run_portfolio.py --universe core4 --freq W M Q --models GARCH_t FIGARCH_t HAR_RV --window 500 --pwindow 365 --cost 15 --wmax 0.5 --tag har --jobs 6 > /dev/null
echo '-- har 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W M Q --models GARCH_t FIGARCH_t HAR_RV --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag har --jobs 6 > /dev/null
echo '-- clip8 3iq'; CLIP_MAD_COINS=HBAR,AVAX,XRP .venv/bin/python run_portfolio.py --universe broad14 --freq W M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag clip8 --jobs 6 > /dev/null
echo '-- rob_w750 core4'; .venv/bin/python run_portfolio.py --universe core4 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 750 --pwindow 365 --cost 15 --wmax 0.5 --tag rob_w750 --jobs 6 > /dev/null
echo '-- rob_w1000 core4'; .venv/bin/python run_portfolio.py --universe core4 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 1000 --pwindow 365 --cost 15 --wmax 0.5 --tag rob_w1000 --jobs 6 > /dev/null
echo '-- rob_excl2022 core4'; .venv/bin/python run_portfolio.py --universe core4 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.5 --tag rob_excl2022 --jobs 6 --exclude 2022-05-01 2022-12-31 > /dev/null
echo '-- robW_w750 core4'; .venv/bin/python run_portfolio.py --universe core4 --freq W --models EWMA GARCH_t FIGARCH_t --window 750 --pwindow 365 --cost 15 --wmax 0.5 --tag robW_w750 --jobs 6 > /dev/null
echo '-- robW_w1000 core4'; .venv/bin/python run_portfolio.py --universe core4 --freq W --models EWMA GARCH_t FIGARCH_t --window 1000 --pwindow 365 --cost 15 --wmax 0.5 --tag robW_w1000 --jobs 6 > /dev/null
echo '-- robW_excl2022 core4'; .venv/bin/python run_portfolio.py --universe core4 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.5 --tag robW_excl2022 --jobs 6 --exclude 2022-05-01 2022-12-31 > /dev/null
echo '-- rob_w750 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 750 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_w750 --jobs 6 > /dev/null
echo '-- rob_w1000 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 1000 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_w1000 --jobs 6 > /dev/null
echo '-- rob_excl2022 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_excl2022 --jobs 6 --exclude 2022-05-01 2022-12-31 > /dev/null
echo '-- robW_w750 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 750 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_w750 --jobs 6 > /dev/null
echo '-- robW_w1000 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 1000 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_w1000 --jobs 6 > /dev/null
echo '-- robW_excl2022 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_excl2022 --jobs 6 --exclude 2022-05-01 2022-12-31 > /dev/null
echo '-- robW_base core4'; .venv/bin/python run_portfolio.py --universe core4 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.5 --tag robW_base --jobs 6 > /dev/null
echo '-- rob_drop_BTC 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_BTC --jobs 6 --drop BTC > /dev/null
echo '-- robW_drop_BTC 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_BTC --jobs 6 --drop BTC > /dev/null
echo '-- rob_drop_ETH 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_ETH --jobs 6 --drop ETH > /dev/null
echo '-- robW_drop_ETH 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_ETH --jobs 6 --drop ETH > /dev/null
echo '-- rob_drop_XRP 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_XRP --jobs 6 --drop XRP > /dev/null
echo '-- robW_drop_XRP 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_XRP --jobs 6 --drop XRP > /dev/null
echo '-- rob_drop_SOL 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_SOL --jobs 6 --drop SOL > /dev/null
echo '-- robW_drop_SOL 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_SOL --jobs 6 --drop SOL > /dev/null
echo '-- rob_drop_ADA 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_ADA --jobs 6 --drop ADA > /dev/null
echo '-- robW_drop_ADA 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_ADA --jobs 6 --drop ADA > /dev/null
echo '-- rob_drop_LINK 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_LINK --jobs 6 --drop LINK > /dev/null
echo '-- robW_drop_LINK 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_LINK --jobs 6 --drop LINK > /dev/null
echo '-- rob_drop_AVAX 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_AVAX --jobs 6 --drop AVAX > /dev/null
echo '-- robW_drop_AVAX 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_AVAX --jobs 6 --drop AVAX > /dev/null
echo '-- rob_drop_XLM 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_XLM --jobs 6 --drop XLM > /dev/null
echo '-- robW_drop_XLM 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_XLM --jobs 6 --drop XLM > /dev/null
echo '-- rob_drop_SUI 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_SUI --jobs 6 --drop SUI > /dev/null
echo '-- robW_drop_SUI 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_SUI --jobs 6 --drop SUI > /dev/null
echo '-- rob_drop_HBAR 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_HBAR --jobs 6 --drop HBAR > /dev/null
echo '-- robW_drop_HBAR 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_HBAR --jobs 6 --drop HBAR > /dev/null
echo '-- rob_drop_LTC 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_LTC --jobs 6 --drop LTC > /dev/null
echo '-- robW_drop_LTC 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_LTC --jobs 6 --drop LTC > /dev/null
echo '-- rob_drop_BCH 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_BCH --jobs 6 --drop BCH > /dev/null
echo '-- robW_drop_BCH 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_BCH --jobs 6 --drop BCH > /dev/null
echo '-- rob_drop_UNI 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_UNI --jobs 6 --drop UNI > /dev/null
echo '-- robW_drop_UNI 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_UNI --jobs 6 --drop UNI > /dev/null
echo '-- rob_drop_AAVE 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq M Q --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag rob_drop_AAVE --jobs 6 --drop AAVE > /dev/null
echo '-- robW_drop_AAVE 3iq'; .venv/bin/python run_portfolio.py --universe broad14 --freq W --models EWMA GARCH_t FIGARCH_t --window 500 --pwindow 365 --cost 15 --wmax 0.25 --tag robW_drop_AAVE --jobs 6 --drop AAVE > /dev/null
.venv/bin/python har_port_table.py > /dev/null
.venv/bin/python summarize_robustness.py > /dev/null
.venv/bin/python multiple_testing.py > /dev/null
echo '== main pipeline done'
