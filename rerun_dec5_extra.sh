#!/bin/bash
set -e
cd "$(dirname "$0")"; export PYTHONWARNINGS=ignore
P=.venv/bin/python
$P run_extra_cumulative.py > /dev/null; echo "cum done"
$P run_extra_sensitivity.py > results/extra/_sens.log; echo "sens done"
$P run_extra_second_lm.py --jobs 10 > results/extra/_second_lm.log 2>&1; echo "hy done"
$P run_extra_window1000.py --jobs 10 > results/extra/_window1000.log 2>&1; echo "w1000 done"
$P make_figures.py > /dev/null 2>&1; echo "figs done"
$P make_manifest.py; echo "manifest done"
$P compare_old_new.py ../longmem_results_before_dec5_cut/results results > results/extra/_compare.log 2>&1; echo "compare done"
echo EXTRA_DONE
