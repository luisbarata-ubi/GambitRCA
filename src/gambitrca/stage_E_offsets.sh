#!/bin/bash
# Etapa E: 5 desvios de início por tamanho de janela (0, .2, .4, .6, .8 da janela), fases início/sustentado, tempo e memória.
set -euo pipefail
cd "$(dirname "$0")/../.."; source env.sh
R=results/E_offsets; mkdir -p $R
G="--offset-fractions 0 0.2 0.4 0.6 0.8 --taus 50 --constructions product count --alphas 0.5 --seed 20261208 --n-boot 1000"
run() { [ -f "${@: -1}/summary.csv" ] && { echo "já existe: ${@: -1}"; return; }; /usr/bin/time -l python src/gambitrca/run_grid.py "$@" > "${@: -1}.log" 2> "${@: -1}.time"; }
for sel in admxgb_trace admxgb; do
  run --prep results/prep/tracerca --windows 1 2 3 5 7 9 11 13 15 30 60 $G --selections $sel --coverage complete --href 120 --min-ref 60 --output $R/tracerca33_$sel
done
run --prep results/prep/shapleyiq --case-filter evaluation --windows 1 2 3 4 5 6 7 8 9 10 20 60 $G --selections admxgb_trace --coverage any --href 30 --min-ref 5 --output $R/shapleyiq_eval
