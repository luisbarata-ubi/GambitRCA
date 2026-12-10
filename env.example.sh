# Copy to env.sh and adjust:  cp env.example.sh env.sh && source env.sh
# Main environment (Python 3.9, requirements/main.txt)
source "$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)/.venv/bin/activate"
# ShapleyIQ data folder (contains traces/ and the scenario files)
export SHAPLEYIQ_DATA="$HOME/GambitRCA-dados/ShapleyIQ/data"
# On macOS, if xgboost cannot find libomp:
# export DYLD_LIBRARY_PATH="$PWD/.venv/lib/python3.9/site-packages/sklearn/.dylibs"
