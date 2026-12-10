#!/bin/bash
# Pipeline final original (prepare_tracerca.py + evaluate_gambitrca.py), sem alterações aos scripts.
# Mede cada etapa com /usr/bin/time -l (tempo real e RSS máximo).
set -euo pipefail
source "$HOME/GambitRCA/env.sh"
SRC="$HOME/GambitRCA/src/original"
IN="$HOME/GambitRCA-dados/art3_rca_all_datase.csv"
OUT="$HOME/GambitRCA/results/repro_tracerca/original_pipeline"
mkdir -p "$OUT"
for method in sum product_filtered; do
 for m in 5 2; do
  d="$OUT/${method}_${m}min"; mkdir -p "$d"
  cmd=(python "$SRC/prepare_tracerca.py" --input "$IN" --frequency ${m}min --latency-method $method \
       --trace-selection all --negative-latency drop --diagnostics "$d/diagnostics" --output "$d/shapley.csv")
  echo "${cmd[*]}" > "$d/prepare.cmd"
  /usr/bin/time -l "${cmd[@]}" > "$d/prepare.log" 2> "$d/prepare.time"
  for mode in detected all_incident_windows; do
   extra=(); [ $mode = all_incident_windows ] && extra=(--all-incident-windows)
   cmd=(python "$SRC/evaluate_gambitrca.py" --input "$d/shapley.csv" --frequency ${m}min --output "$d/eval_$mode" \
        --alpha 0.5 --horizon 20 --min-normal 10 --persistence 5 --threshold 3 --scale-floor 1e-6 ${extra[@]+"${extra[@]}"})
   echo "${cmd[*]}" > "$d/eval_$mode.cmd"
   /usr/bin/time -l "${cmd[@]}" > "$d/eval_$mode.log" 2> "$d/eval_$mode.time"
  done
  echo "done $method $m"
 done
done
