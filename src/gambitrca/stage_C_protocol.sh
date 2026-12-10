#!/bin/bash
# Stage C: choice of window, construction, tau, alpha and H_ref on calibration cases only; evaluation on the held-out cases.
set -euo pipefail
cd "$(dirname "$0")/../.."; source env.sh
R=results/C_protocol; mkdir -p $R/calib
python src/gambitrca/split_cases.py --prep results/prep/tracerca --output $R/split_tracerca
python src/gambitrca/split_cases.py --prep results/prep/shapleyiq --output $R/split_shapleyiq
W="1 2 3 5 7 9 11 13 15 20 30 60"
G="--windows $W --taus 0 20 50 100 200 --constructions product max count sum --alphas 0 0.25 0.5 0.75 1 --seed 20261208 --n-boot 1"
run() { [ -f "${@: -1}/summary.csv" ] && { echo "already exists: ${@: -1}"; return; }; /usr/bin/time -l python src/gambitrca/run_grid.py "$@" > "${@: -1}.log" 2> "${@: -1}.time"; }
for sel in admxgb admxgb_trace; do for h in "60 30" "120 60"; do set -- $h
  run --prep results/prep/tracerca --case-ids $R/split_tracerca/calibration_ids.txt $G --selections $sel --coverage complete --href $1 --min-ref $2 --output $R/calib/tracerca_${sel}_href$1_min$2
done; done
for h in "30 5" "60 10" "120 60"; do set -- $h
  run --prep results/prep/shapleyiq --case-ids $R/split_shapleyiq/calibration_ids.txt $G --selections admxgb_trace --coverage any --href $1 --min-ref $2 --output $R/calib/shapleyiq_href$1_min$2
done
T=$R/calib/tracerca; S=$R/calib/shapleyiq
python src/gambitrca/select_config.py --output $R/selected_trace.csv \
  --summaries tracerca=${T}_admxgb_trace_href60_min30,${T}_admxgb_trace_href120_min60 shapleyiq=${S}_href30_min5,${S}_href60_min10,${S}_href120_min60 > $R/selected_trace.txt
python src/gambitrca/select_config.py --output $R/selected_admxgb.csv \
  --summaries tracerca=${T}_admxgb_href60_min30,${T}_admxgb_href120_min60 shapleyiq=${S}_href30_min5,${S}_href60_min10,${S}_href120_min60 > $R/selected_admxgb.txt
DS="tracerca=results/prep/tracerca:$R/split_tracerca/evaluation_ids.txt shapleyiq=results/prep/shapleyiq:$R/split_shapleyiq/evaluation_ids.txt"
python src/gambitrca/eval_selected.py --selection-csv $R/selected_trace.csv --output $R/eval_trace --dataset $DS > $R/eval_trace.log
python src/gambitrca/eval_selected.py --selection-csv $R/selected_admxgb.csv --output $R/eval_admxgb --dataset $DS > $R/eval_admxgb.log
