#!/bin/bash
# Stage H: self-detection (no ADMXGB) on ShapleyIQ with a semi-synthetic timeline; TraceRCA with the same evaluator.
set -euo pipefail
cd "$(dirname "$0")/../.."; source env.sh
R=results/H_shapleyiq_selfdet; mkdir -p $R/prep
for B in 60 120 300; do for S in 1 2 3; do
  P=$R/prep/B${B}_seed$S
  [ -f $P/cases.csv ] || /usr/bin/time -l python src/gambitrca/build_semisynthetic_shapleyiq.py --raw results/prep/shapleyiq_raw \
     --cases results/prep/shapleyiq/cases.csv --block $B --seed $S --output $P > $P.log 2> $P.time
  [ -f $R/B${B}_seed$S/summary.csv ] || /usr/bin/time -l python src/gambitrca/self_detection.py --prep $P --split $P/split.csv \
     --windows 1 2 5 10 --href 60 --min-ref 20 --coverage complete --ticks-per-hour 3600 --neg-split case \
     --output $R/B${B}_seed$S > $R/B${B}_seed$S.log 2> $R/B${B}_seed$S.time
done; done
[ -f $R/tracerca/summary.csv ] || /usr/bin/time -l python src/gambitrca/self_detection.py --prep results/prep/tracerca \
  --split results/C_protocol/split_tracerca/split.csv --windows 2 5 --href 120 --min-ref 60 --coverage complete \
  --ticks-per-hour 60 --neg-split hour --output $R/tracerca > $R/tracerca.log 2> $R/tracerca.time
