# Copiar para env.sh e ajustar:  cp env.example.sh env.sh && source env.sh
# Ambiente principal (Python 3.9, requirements/main.txt)
source "$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)/.venv/bin/activate"
# Pasta dos dados do ShapleyIQ (contém traces/ e os ficheiros de cenário)
export SHAPLEYIQ_DATA="$HOME/GambitRCA-dados/ShapleyIQ/data"
# Em macOS, se o xgboost não encontrar o libomp:
# export DYLD_LIBRARY_PATH="$PWD/.venv/lib/python3.9/site-packages/sklearn/.dylibs"
