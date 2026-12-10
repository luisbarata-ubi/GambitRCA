#!/usr/bin/env python3
"""Avalia nos casos de avaliação cada configuração escolhida por select_config.py (uma execução de run_grid por linha)."""
import argparse, subprocess, sys
from pathlib import Path
import pandas as pd
p = argparse.ArgumentParser(); p.add_argument('--selection-csv', required=True); p.add_argument('--output', required=True)
p.add_argument('--dataset', nargs='+', required=True, help='NOME=prep_dir:ids_avaliacao')
a = p.parse_args()
ds = {s.split('=')[0]: s.split('=')[1].split(':') for s in a.dataset}
C = pd.read_csv(a.selection_csv)
for _, r in C.iterrows():
    prep, ids = ds[r.dataset]
    out = Path(a.output) / f'{r.choice}_{r.dataset}_{r.method}'
    cmd = [sys.executable, str(Path(__file__).parent / 'run_grid.py'), '--prep', prep, '--output', str(out), '--case-ids', ids,
           '--windows', str(int(r.window)), '--selections', r.selection, '--taus', f'{r.tau:g}', '--constructions', r.construction,
           '--alphas', f'{r.alpha:g}', '--href', str(int(r.href)), '--min-ref', str(int(r.min_ref)), '--coverage', r.coverage_rule,
           '--methods', r.method, '--seed', '20261208', '--n-boot', '1000']
    print(' '.join(cmd), flush=True); subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
rows = []
for d in sorted(Path(a.output).iterdir()):
    if (d / 'summary.csv').exists():
        S = pd.read_csv(d / 'summary.csv'); rows.append(S[S.phase == 'all'].assign(run=d.name))
pd.concat(rows).to_csv(Path(a.output) / 'evaluation_summary.csv', index=False)
