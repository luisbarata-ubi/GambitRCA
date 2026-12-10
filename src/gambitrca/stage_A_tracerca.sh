#!/bin/bash
# Stage A: Table 2 on TraceRCA (Δ, P and baselines), paper configuration, ADMXGB as the detector.
set -euo pipefail
cd "$(dirname "$0")/../.."; source env.sh
W="1 2 3 5 7 9 11 13 15 30 60 600 6000 10000"
COMMON="--prep results/prep/tracerca --windows $W --selections admxgb admxgb_trace --taus 50 --constructions product --alphas 0.5 --href 120 --min-ref 60 --eps 1e-6 --seed 20261208 --n-boot 1000"
for cov in complete any; do
  /usr/bin/time -l python src/gambitrca/run_grid.py $COMMON --coverage $cov --output results/A_tracerca/all33_$cov --keep-windows > results/A_tracerca/all33_$cov.log 2> results/A_tracerca/all33_$cov.time
  /usr/bin/time -l python src/gambitrca/run_grid.py $COMMON --coverage $cov --case-filter frozen_24 --output results/A_tracerca/frozen24_$cov > results/A_tracerca/frozen24_$cov.log 2> results/A_tracerca/frozen24_$cov.time
done
