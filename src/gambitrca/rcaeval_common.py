"""Stage L: shared RCAEval utilities (no dependencies beyond numpy/pandas)."""
import os, re
from pathlib import Path
import numpy as np, pandas as pd
RAW = Path.home() / 'GambitRCA-dados/RCAEval'
CONV = Path(os.environ['GAMBIT_CONV']) if os.environ.get('GAMBIT_CONV') else Path(__file__).resolve().parents[2] / 'results/L_rcaeval/converted'  # GAMBIT_CONV: alternative converted folder (Stage T, same_traces)

def case_table():
    rows = []
    for d in sorted(RAW.glob('re[23]*_*')):
        if not (d / 'traces.parquet').exists(): continue
        m = re.match(r're([23])(ob|tt)_(.+)_([a-z0-9]+)_(\d+)$', d.name)
        suite, sysm, svc, fault, rep = m.groups()
        rows.append(dict(case=d.name, suite=f'RE{suite}', system=sysm.upper(), root=svc, fault=fault, rep=int(rep),
                         inject_s=int(open(d / 'inject_time.txt').read().strip())))
    T = pd.DataFrame(rows)
    T['split'] = np.where((T.suite == 'RE2') & (T.rep == 1), 'calibration', 'test')
    return T

def rank_k(v, i, ks=(1, 2, 3, 4, 5)):
    """Expected A@k with ties, and mean rank; v = scores (higher = more suspicious)."""
    z = v[i]; tol = 1e-10 * max(1., abs(z))
    above = int((v > z + tol).sum()); ties = int((np.abs(v - z) <= tol).sum())
    return [max(0, min(ties, k - above)) / ties for k in ks] + [above + (ties + 1) / 2]

def metrics(scores, players, root):
    n = len(players)
    if scores is None or root not in players: return [0.] * 5 + [n + 1.]
    return rank_k(np.asarray(scores, float), players.index(root))

COLS = ['A@1', 'A@2', 'A@3', 'A@4', 'A@5', 'AvgR']

def summarize(X, n_boot=1000, seed=20261208):
    X = np.asarray(X, float); r = {'cases': len(X)}
    if not len(X): return r
    rng = np.random.default_rng(seed); B = rng.integers(0, len(X), (n_boot, len(X))); bm = X[B].mean(1)
    lo, hi = np.percentile(bm, [2.5, 97.5], 0)
    for i, k in enumerate(COLS): r[k] = X[:, i].mean(); r[k + '_lo'] = lo[i]; r[k + '_hi'] = hi[i]
    r['Avg@5'] = X[:, :5].mean()
    return r
