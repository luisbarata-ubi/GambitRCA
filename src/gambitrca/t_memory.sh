#!/bin/bash
# Stage T (audit), analysis 4 (baseline_memory): peak RSS and wall time, ONE method per process, one process at a time,
# whole run per dataset (loading included), measured with /usr/bin/time -l for every method. Resumable (skips finished steps).
# Usage: src/gambitrca/t_memory.sh OUT
set -u; cd "$(dirname "$0")/../.."; source env.sh; TR=third_party/.venv-tracerca/bin/python; O=$1; mkdir -p $O
run() { local name=$1; shift; grep -q " real " $O/$name.time 2>/dev/null && return; echo "$(date +%T) $name" >> $O/progress.log; /usr/bin/time -l "$@" > $O/$name.log 2> $O/$name.time; }
for ds in tracerca shapleyiq; do
  GAMBIT_METHODS=ShapleyIQ run ${ds}__ShapleyIQ python src/gambitrca/baselines_${ds}_dataset.py --output $O/${ds}__ShapleyIQ
  GAMBIT_METHODS=MicroRank run ${ds}__MicroRank python src/gambitrca/baselines_${ds}_dataset.py --output $O/${ds}__MicroRank
  run ${ds}__TraceRCA $TR src/gambitrca/baselines_tracerca_method.py --dataset $ds --output $O/${ds}__TraceRCA
  GAMBIT_DATASETS=$ds GAMBIT_METHODS="GambitRCA K" run ${ds}__GambitRCA-P python src/gambitrca/o_gambit_timing.py $O/${ds}__GambitRCA-P
  GAMBIT_DATASETS=$ds GAMBIT_METHODS="GambitRCA M" run ${ds}__GambitRCA-D python src/gambitrca/o_gambit_timing.py $O/${ds}__GambitRCA-D
done
run tracerca__GambitRCA-prep python src/gambitrca/prepare_exclusive_tracerca.py --base-prep results/prep/tracerca --output $O/tracerca__GambitRCA-prep
GAMBIT_DATASETS=rcaeval GAMBIT_METHODS="GambitRCA K" run rcaeval__GambitRCA-P python src/gambitrca/o_gambit_timing.py $O/rcaeval__GambitRCA-P
GAMBIT_DATASETS=rcaeval GAMBIT_METHODS="GambitRCA M" run rcaeval__GambitRCA-D python src/gambitrca/o_gambit_timing.py $O/rcaeval__GambitRCA-D
run rcaeval__TraceRCA $TR src/gambitrca/rcaeval_tracerca.py $O/rcaeval__TraceRCA test
GAMBIT_METHODS=MicroRank run rcaeval__MicroRank python src/gambitrca/rcaeval_baselines.py $O/rcaeval__MicroRank test
GAMBIT_METHODS=ShapleyIQ run rcaeval__ShapleyIQ python src/gambitrca/rcaeval_baselines.py $O/rcaeval__ShapleyIQ test
echo "$(date +%T) done" >> $O/progress.log
