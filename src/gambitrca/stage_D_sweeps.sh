#!/bin/bash
# Stage D: baselines (Static-phi, max/count/sum constructions, Change-positive, RobustZ) and tau/alpha sweeps, with 95% CIs.
set -euo pipefail
cd "$(dirname "$0")/../.."; source env.sh
R=results/D_sweeps; mkdir -p $R
G="--taus 0 20 50 100 200 --constructions product max count sum --alphas 0 0.25 0.5 0.75 1 --seed 20261208 --n-boot 1000"
run() { [ -f "${@: -1}/summary.csv" ] && { echo "already exists: ${@: -1}"; return; }; /usr/bin/time -l python src/gambitrca/run_grid.py "$@" > "${@: -1}.log" 2> "${@: -1}.time"; }
for sel in admxgb_trace admxgb; do
  run --prep results/prep/tracerca --windows 1 2 5 15 60 $G --selections $sel --coverage complete --href 120 --min-ref 60 --output $R/tracerca33_$sel
done
run --prep results/prep/shapleyiq --case-filter evaluation --windows 1 5 10 60 $G --selections admxgb_trace --coverage any --href 30 --min-ref 5 --output $R/shapleyiq_eval
