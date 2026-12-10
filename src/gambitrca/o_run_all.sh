#!/bin/bash
# Stage O (resumable: skips steps already measured): runs all timing measurements, 3 repetitions, serially (one process at a time), with /usr/bin/time -l.
set -u; cd "$(dirname "$0")/../.."; source env.sh; TR=third_party/.venv-tracerca/bin/python; O=results/O_runtime
run() { local name=$1; shift; grep -q " real " $O/$name.time 2>/dev/null && return; echo "$(date +%T) $name" >> $O/progress.log; /usr/bin/time -l "$@" > $O/$name.log 2> $O/$name.time; }
[ -f $O/scaling/scaling_summary.csv ] || python src/gambitrca/o_scaling.py $O/scaling > $O/scaling.log 2>&1
for r in 1 2 3; do
  run rep$r/gambit           python src/gambitrca/o_gambit_timing.py $O/rep$r/gambit
  run rep$r/siq_mr_shapleyiq python src/gambitrca/baselines_shapleyiq_dataset.py --output $O/rep$r/siq_mr_shapleyiq
  run rep$r/siq_mr_tracerca  python src/gambitrca/baselines_tracerca_dataset.py --output $O/rep$r/siq_mr_tracerca
  run rep$r/tr_shapleyiq     $TR src/gambitrca/baselines_tracerca_method.py --dataset shapleyiq --output $O/rep$r/tr_shapleyiq
  run rep$r/tr_tracerca      $TR src/gambitrca/baselines_tracerca_method.py --dataset tracerca --output $O/rep$r/tr_tracerca
  run rep$r/tr_rcaeval       $TR src/gambitrca/rcaeval_tracerca.py $O/rep$r/tr_rcaeval test
  run rep$r/siq_mr_rcaeval   python src/gambitrca/rcaeval_baselines.py $O/rep$r/siq_mr_rcaeval test
done
echo "$(date +%T) done" >> $O/progress.log
