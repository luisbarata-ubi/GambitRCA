#!/bin/bash
# Stage B: Table 2 on ShapleyIQ, evaluation scenarios only, ADMXGB (trained on the calibration half) as the detector.
set -euo pipefail
cd "$(dirname "$0")/../.."; source env.sh
W="1 2 3 4 5 6 7 8 9 10 20 60 600 6000"
COMMON="--prep results/prep/shapleyiq --windows $W --selections admxgb_trace all --taus 50 --constructions product --alphas 0.5 --eps 1e-6 --seed 20261208 --n-boot 1000 --case-filter evaluation"
for cov in any complete; do
  /usr/bin/time -l python src/gambitrca/run_grid.py $COMMON --coverage $cov --href 120 --min-ref 60 --output results/B_shapleyiq/eval_href120_min60_$cov > results/B_shapleyiq/eval_href120_min60_$cov.log 2> results/B_shapleyiq/eval_href120_min60_$cov.time
  /usr/bin/time -l python src/gambitrca/run_grid.py $COMMON --coverage $cov --href 30 --min-ref 5 --output results/B_shapleyiq/eval_href30_min5_$cov > results/B_shapleyiq/eval_href30_min5_$cov.log 2> results/B_shapleyiq/eval_href30_min5_$cov.time
done
