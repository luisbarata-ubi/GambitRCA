#!/bin/bash
# Downloads from Hugging Face (phamquiluan/RCAEval, pinned revision 8b6c06a, MIT licence) ONLY the data files
# needed: traces.parquet + inject_time.txt of the RE2-OB, RE2-TT, RE3-OB, RE3-TT cases (240 cases), cases.parquet and README.
# File list in src/gambitrca/rcaeval_files.txt (≈2.6 GB). Runs no third-party code. Resumes if interrupted.
set -euo pipefail
REV=8b6c06a7a15bcecdbf70b611a13b789c5925dc17
DEST="$HOME/GambitRCA-dados/RCAEval"; LIST="$(dirname "$0")/rcaeval_files.txt"
mkdir -p "$DEST"
n=0; total=$(wc -l < "$LIST")
while IFS=$'\t' read -r path size; do
  n=$((n+1)); out="$DEST/$path"; mkdir -p "$(dirname "$out")"
  if [ -f "$out" ] && [ "$(stat -f%z "$out")" = "$size" ]; then continue; fi
  echo "[$n/$total] $path"
  curl -fsSL --retry 4 -C - -o "$out" "https://huggingface.co/datasets/phamquiluan/RCAEval/resolve/$REV/$path"
done < "$LIST"
echo "$REV" > "$DEST/REVISION.txt"
du -sh "$DEST"
