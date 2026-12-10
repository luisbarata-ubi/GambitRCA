#!/usr/bin/env python3
"""Etapa O: escalabilidade do GambitRCA com dados sintéticos.
(a) preparação (agregar M spans em contagens e máximos por serviço e tick) para M = 1e4..1e7, n = 100 serviços;
(b) diagnóstico (série + janelas + pontuação estática/delta + penalização γ=1 sobre um grafo aleatório em árvore + ordenação)
    para n ∈ {10, 100, 1000} serviços e W ∈ {100, 1000, 10000} janelas de 5 ticks. 3 repetições, mediana. Uso: o_scaling.py OUT"""
import json, sys, time
from collections import namedtuple
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import improvements as I
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); commit = I.git_commit(); pc = time.perf_counter; rng = np.random.default_rng(0)
Case = namedtuple('Case', 'case_id series root start_tick end_tick split'); rows = []
for M in [10**4, 10**5, 10**6, 10**7]:
    tick = rng.integers(0, 1000, M); svc = rng.integers(0, 100, M).astype(str); lat = rng.lognormal(3, 1, M)
    for r in range(3):
        t = pc(); sl = lat > 50
        tt = pd.DataFrame({'tick': tick[sl], 'service': svc[sl], 'lat': lat[sl]}).groupby(['tick', 'service']).agg(calls=('lat', 'size'), lat_max=('lat', 'max')).reset_index()
        rows.append(dict(part='prep', M=M, n=100, W=np.nan, rep=r, sec=pc() - t))
    print('prep', M, flush=True)
for n in [10, 100, 1000]:
    players = [f's{i}' for i in range(n)]; par = [-1] + [int(rng.integers(0, i)) for i in range(1, n)]
    kids = {i: [j for j in range(n) if par[j] == i] for i in range(n)}
    for Wn in [100, 1000, 10000]:
        Tt = 5 * Wn; ti, si = np.meshgrid(np.arange(Tt), np.arange(n), indexing='ij')
        calls = rng.poisson(3, ti.size); keep = calls > 0
        tt = pd.DataFrame({'tick': ti.ravel()[keep], 'service': np.array(players)[si.ravel()[keep]], 'calls': calls[keep], 'lat_max': rng.lognormal(4, .5, keep.sum())}).assign(series='x', tau=50.0, selection='all')
        ticks = pd.DataFrame({'series': 'x', 'tick': np.arange(Tt)}); cc = Case('c', 'x', 's0', Tt // 2, Tt, 'test')
        for loc in ['static', 'delta']:
            for r in range(3):
                t = pc(); S = I.Series(tt, ticks, 'x', players)
                st, alarm, score, det, full = I.run_variant(S, [cc], 5, 50.0, (loc, True, False, False), None, 0, 0, True)
                for j in range(len(st)):
                    sc = score[j].copy(); pos = np.maximum(score[j], 0)
                    for i, ch in kids.items():
                        if ch: sc[i] = score[j][i] - pos[ch].max()
                    np.argsort(-sc)
                rows.append(dict(part=f'diag_{loc}', M=len(tt), n=n, W=len(st), rep=r, sec=pc() - t))
        print('diag', n, Wn, rows[-1]['sec'], flush=True)
R = pd.DataFrame(rows); R.to_csv(OUT / 'scaling_raw.csv', index=False)
S = R.groupby(['part', 'M', 'n', 'W'], dropna=False).sec.agg(['median', 'min', 'max']).reset_index(); S.to_csv(OUT / 'scaling_summary.csv', index=False)
(OUT / 'scaling_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, doc=__doc__), indent=2, ensure_ascii=False))
print(S.to_string())
