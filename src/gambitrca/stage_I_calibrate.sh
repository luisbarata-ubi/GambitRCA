#!/bin/bash
# Stage I, phase 1: preparation and calibration (calibration cases only). Does not touch the held-out cases.
set -euo pipefail
cd "$(dirname "$0")/../.."; source env.sh
R=results/I_improvements; mkdir -p $R
[ -f results/prep/tracerca_excl/target_ticks.csv ] || python src/gambitrca/prepare_exclusive_tracerca.py --base-prep results/prep/tracerca --output results/prep/tracerca_excl
P=$R/prep_shapleyiq_B120_seed1
[ -f $P/cases.csv ] || python src/gambitrca/build_semisynthetic_shapleyiq.py --raw results/prep/shapleyiq_raw \
   --cases results/prep/shapleyiq/cases.csv --block 120 --seed 1 --taus 20 50 100 --output $P
/usr/bin/time -l python src/gambitrca/improvements.py calibrate --dataset tracerca --prep results/prep/tracerca_excl \
   --split results/C_protocol/split_tracerca/split.csv --ticks-per-hour 60 --windows 2 5 10 15 --taus 20 50 100 \
   --href 120 --min-ref 60 --output $R/calib_tracerca > $R/calib_tracerca.log 2> $R/calib_tracerca.time
/usr/bin/time -l python src/gambitrca/improvements.py calibrate --dataset shapleyiq --prep $P --split $P/split.csv --oracle-onset \
   --ticks-per-hour 3600 --windows 1 2 5 10 --taus 20 50 100 --href 60 --min-ref 20 --output $R/calib_shapleyiq > $R/calib_shapleyiq.log 2> $R/calib_shapleyiq.time
