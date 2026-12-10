#!/usr/bin/env python3
"""Etapa M (análise posterior): variante "pré-falha + latência própria + profundidade" nos datasets TraceRCA e ShapleyIQ.
Variante M: loc=delta, acc=True (referência = janela antes do início do incidente), excl=True (latência própria),
τ=50 ms, janela 5 ticks, γ=1, peso da profundidade β (s·(1+β·d) se s>0, s/(1+β·d) se s≤0, d normalizada pelo máximo).
Profundidade: distância mínima (BFS) desde os serviços sem chamadores no grafo results/K_error_analysis/graph_<ds>.csv.
Uso: m_depth.py OUT calibration   (só casos de calibração; vários β e a K única para comparação)
     m_depth.py OUT evaluation    (aplicação única da variante congelada em frozen/FROZEN_CONFIG_M.json)"""
import json, sys
from collections import deque
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import improvements as I
from pipeline import rank_metrics
from baselines_common import summarize
OUT = Path(sys.argv[1]); SPLIT = sys.argv[2]; OUT.mkdir(parents=True, exist_ok=True); commit = I.git_commit()
F = json.loads((HERE / 'frozen/FROZEN_CONFIG_stage_I.json').read_text()); K = json.loads((HERE / 'frozen/FROZEN_CONFIG_K.json').read_text())
if SPLIT == 'calibration':
    cfgs = {'K única': dict(K['configs']['single']['tracerca'], beta=0.0)}
    for b in [0.0, 0.5, 1.0, 2.0]: cfgs[f'M β={b}'] = dict(loc='delta', acc=True, slide=False, excl=True, tau=50.0, window=5, gamma=1.0, beta=b)
else:
    MC = json.loads((HERE / 'frozen/FROZEN_CONFIG_M.json').read_text())['configs']
rows, per_case = [], []
for ds in ['tracerca', 'shapleyiq']:
    spec = F['datasets'][ds]; D = I.Data(spec['prep'], spec['split'], True, spec['ticks_per_hour'])
    G = pd.read_csv(f'results/K_error_analysis/graph_{ds}.csv'); G = G[G.source != G.target]
    kids = {i: [D.idx[t] for t in G[G.source == p].target if t in D.idx] for p, i in D.idx.items()}
    depth = {p: np.inf for p in D.idx}; q = deque()
    for p in D.idx:
        if p not in set(G.target): depth[p] = 0; q.append(p)
    adj = G.groupby('source').target.apply(list).to_dict()
    while q:
        p = q.popleft()
        for t in adj.get(p, []):
            if t in depth and depth[t] > depth[p] + 1: depth[t] = depth[p] + 1; q.append(t)
    dv = np.zeros(D.n)
    for p, i in D.idx.items(): dv[i] = depth[p] if np.isfinite(depth[p]) else 0
    dn = dv / max(dv.max(), 1)
    if SPLIT != 'calibration': cfgs = {'K única': dict(K['configs']['single'][ds], beta=0.0), 'M (regra)': MC[ds]}
    for name, c in cfgs.items():
        X = []; w = c['window']; g = c['gamma']; b = c['beta']
        for s, S in D.S.items():
            cs = D.cases[(D.cases.series == s) & (D.cases.split == SPLIT)]
            if not len(cs): continue
            st, alarm, score, det, full = I.run_variant(S, list(D.cases[D.cases.series == s].itertuples()), w, c['tau'], (c['loc'], c['acc'], c['slide'], c['excl']), None, spec['href'], spec['min_ref'], True)
            for cc in cs.itertuples():
                js = np.where((st + w > cc.start_tick - S.t0) & (st < cc.end_tick - S.t0))[0]
                ri = [D.idx[r] for r in str(cc.root).split('|') if r in D.idx]; v = []
                for j in js:
                    if not alarm[j] or np.isnan(score[j]).any(): v.append([0., 0., 0., D.n + 1.]); continue
                    sc = score[j].copy(); pos = np.maximum(score[j], 0)
                    if g:
                        for i, ch in kids.items():
                            if ch: sc[i] = score[j][i] - g * pos[ch].max()
                    if b: sc = np.where(sc > 0, sc * (1 + b * dn), sc / (1 + b * dn))
                    v.append(list(np.mean([rank_metrics(sc, i) for i in ri], 0)))
                m = list(np.mean(v, 0)) if v else [0., 0., 0., D.n + 1.]
                X.append(m); per_case.append(dict(dataset=ds, config=name, case_id=cc.case_id, root=cc.root,
                    root_depth=np.mean([dv[i] for i in ri]) if ri else np.nan, **dict(zip(['A@1', 'A@2', 'A@3', 'AvgR'], m))))
        rows.append(dict(dataset=ds, config=name, split=SPLIT, **c, max_depth=dv.max(), **summarize(X)))
R = pd.DataFrame(rows); R.to_csv(OUT / f'M_{SPLIT}_summary.csv', index=False); P = pd.DataFrame(per_case); P.to_csv(OUT / f'M_{SPLIT}_cases.csv', index=False)
(OUT / f'M_{SPLIT}_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, doc=__doc__), indent=2, ensure_ascii=False))
pd.set_option('display.width', 250)
print(R[['dataset', 'config', 'cases', 'max_depth', 'A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'AvgR']].round(3).to_string())
print(P[P.config == P.config.iloc[-1]].groupby('dataset').root_depth.apply(lambda s: (s == 0).sum()))
