#!/bin/bash
# Etapa G: GambitRCA como detetor (sem ADMXGB). Usa a divisão da Etapa C.
set -euo pipefail
cd "$(dirname "$0")/../.."; source env.sh
R=results/G_self_detection; mkdir -p $R
/usr/bin/time -l python src/gambitrca/self_detection.py --prep results/prep/tracerca --split results/C_protocol/split_tracerca/split.csv \
  --windows 2 5 --href 120 --min-ref 60 --coverage complete --ticks-per-hour 60 --output $R/tracerca > $R/tracerca.log 2> $R/tracerca.time
/usr/bin/time -l python src/gambitrca/self_detection.py --prep results/prep/shapleyiq --split results/C_protocol/split_shapleyiq/split.csv \
  --windows 1 5 60 --href 30 --min-ref 5 --coverage any --ticks-per-hour 3600 --output $R/shapleyiq > $R/shapleyiq.log 2> $R/shapleyiq.time
