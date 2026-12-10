#!/usr/bin/env python3
"""Etapa N (só calibração): penalização do chamador mais forte/recursiva sobre a K única, LOO. Dataset ShapleyIQ e TraceRCA.
γ ∈ {1, 1.5, 2, 3}; modo 'max' (filho direto) ou 'rec' (máximo sobre todos os descendentes)."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import improvements as I
from pipeline import rank_metrics
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); commit = I.git_commit()
F = json.loads((HERE / 'frozen/FROZEN_CONFIG_stage_I.json').read_text())
GR = [(m, g) for m in ['max', 'rec'] for g in [1.0, 1.5, 2.0, 3.0]]; out = []
for ds in ['shapleyiq', 'tracerca']:
    spec = F['datasets'][ds]; D = I.Data(spec['prep'], spec['split'], True, spec['ticks_per_hour'])
    G = pd.read_csv(f'results/K_error_analysis/graph_{ds}.csv'); G = G[G.source != G.target]
    kids = {i: [D.idx[t] for t in G[G.source == p].target if t in D.idx] for p, i in D.idx.items()}
    desc = {}
    for i in kids:
        seen, st_ = set(), list(kids[i])
        while st_:
            x = st_.pop()
            if x not in seen and x != i: seen.add(x); st_ += kids.get(x, [])
        desc[i] = sorted(seen)
    res = {k: [] for k in GR}
    for s, S in D.S.items():
        cs = D.cases[(D.cases.series == s) & (D.cases.split == 'calibration')]
        if not len(cs): continue
        st, alarm, score, det, full = I.run_variant(S, list(D.cases[D.cases.series == s].itertuples()), 5, 50.0, ('static', True, False, False), None, spec['href'], spec['min_ref'], True)
        for cc in cs.itertuples():
            js = np.where((st + 5 > cc.start_tick - S.t0) & (st < cc.end_tick - S.t0))[0]; ri = [D.idx[r] for r in str(cc.root).split('|') if r in D.idx]
            for (m, g) in GR:
                v = []
                for j in js:
                    if not alarm[j] or np.isnan(score[j]).any(): v.append(0.); continue
                    sc = score[j].copy(); pos = np.maximum(score[j], 0); nb = kids if m == 'max' else desc
                    for i, ch in nb.items():
                        if ch: sc[i] = score[j][i] - g * pos[ch].max()
                    v.append(np.mean([rank_metrics(sc, i)[0] for i in ri]))
                res[(m, g)].append(np.mean(v) if v else 0.)
    X = np.array([res[k] for k in GR]); n = X.shape[1]
    loo = np.array([X[int(np.argmax((X.sum(1) - X[:, i]) / (n - 1))), i] for i in range(n)])
    d = loo - X[0]; B = np.random.default_rng(20261208).integers(0, n, (2000, n)); lo, hi = np.percentile(d[B].mean(1), [2.5, 97.5])
    for k, x in zip(GR, X.mean(1)): out.append(dict(dataset=ds, mode=k[0], gamma=k[1], A1=x))
    out.append(dict(dataset=ds, mode='LOO', gamma=np.nan, A1=loo.mean(), gain=d.mean(), gain_lo=lo, gain_hi=hi))
R = pd.DataFrame(out); R.to_csv(OUT / 'n_gamma_calibration.csv', index=False)
(OUT / 'n_gamma_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit), indent=2))
print(R.round(3).to_string())
