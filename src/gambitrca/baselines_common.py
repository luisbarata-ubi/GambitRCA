"""Etapa F: utilitários comuns (ranking por serviço, métricas, bootstrap)."""
import numpy as np, pandas as pd, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline import rank_metrics

def service_scores(op_scores, players):
    """op_scores: {'servico:operacao[,n]': score}. Score de serviço = máximo sobre as suas operações; sem score = 0."""
    s = {p: 0.0 for p in players}
    for k, v in (op_scores or {}).items():
        svc = str(k).split(':')[0]
        if svc in s and v is not None and np.isfinite(v): s[svc] = max(s[svc], float(v))
    return np.array([s[p] for p in players])

def case_row(scores, root, players, ok=True):
    n = len(players); idx = {p: i for i, p in enumerate(players)}
    if not ok or scores is None: return [0., 0., 0., n + 1.]
    ms = [rank_metrics(scores, idx[r]) if r in idx else [0., 0., 0., n + 1.] for r in str(root).split('|')]
    return list(np.mean(ms, 0))

def summarize(rows, n_boot=1000, seed=20261208):
    X = np.array(rows); rng = np.random.default_rng(seed); B = rng.integers(0, len(X), (n_boot, len(X)))
    bm = X[B].mean(1); lo, hi = np.percentile(bm, [2.5, 97.5], 0); out = {'cases': len(X)}
    for i, k in enumerate(['A@1', 'A@2', 'A@3', 'AvgR']):
        out[k] = X[:, i].mean(); out[k + '_lo'] = lo[i]; out[k + '_hi'] = hi[i]
    return out
