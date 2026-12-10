#!/usr/bin/env python3
"""Etapa K: análise de erros do GambitRCA SÓ nos casos de calibração (TraceRCA 16, ShapleyIQ 143).
Configurações (janela escolhida na calibração na Etapa J, offset 0, localização dado o incidente):
  base Δ: TraceRCA w=3 min, ShapleyIQ w=20 s, τ=50;  congelada: TraceRCA only5 τ=100 w=3; ShapleyIQ +1+2+3 τ=20 w=3.
Por caso: A@1 incident-mean; falha = A@1 < 1. Para cada janela do incidente regista o 1.º classificado;
o 1.º "típico" do caso = o mais frequente nas janelas falhadas. Relação com a raiz no grafo de chamadas (k_graphs.py):
  chamador direto (aresta 1.º→raiz), antepassado (caminho 1.º→…→raiz), chamado direto, descendente, irmão (chamador comum),
  sem relação. Abstenção = janela sem score (Δ indefinido / histórico insuficiente).
Volume da raiz: chamadas lentas (>τ) da raiz no incidente relativamente à mediana dos outros serviços."""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import improvements as I
from pipeline import rank_metrics
OUT = Path(sys.argv[1])
F = json.loads((HERE / 'frozen/FROZEN_CONFIG_stage_I.json').read_text())
CFG = {('tracerca', 'base'): ('base', 50.0, 3), ('tracerca', 'frozen'): ('only5', 100.0, 3),
       ('shapleyiq', 'base'): ('base', 50.0, 20), ('shapleyiq', 'frozen'): ('+1+2+3', 20.0, 3)}

def relations(G):
    ch = G.groupby('source').target.apply(set).to_dict(); pa = G.groupby('target').source.apply(set).to_dict()
    def reach(start, nxt):
        seen, st = set(), [start]
        while st:
            for y in nxt.get(st.pop(), ()):
                if y not in seen: seen.add(y); st.append(y)
        return seen
    def rel(x, r):
        if x == r: return 'raiz'
        if r in ch.get(x, ()): return 'chamador direto'
        if x in ch.get(r, ()): return 'chamado direto'
        if r in reach(x, ch): return 'antepassado'
        if x in reach(r, ch): return 'descendente'
        if pa.get(x, set()) & pa.get(r, set()): return 'irmão'
        return 'sem relação'
    return rel

def analyse(ds, role, D, rel):
    var, tau, w = CFG[(ds, role)]; spec = F['datasets'][ds]; v = I.VARIANTS[var]; rows = []
    for s, S in D.S.items():
        cs = D.cases[D.cases.series == s]
        st, alarm, score, det, full = I.run_variant(S, list(cs.itertuples()), w, tau, v, None, spec['href'], spec['min_ref'], True)
        C, M = S.data[('all_excl' if v[3] else 'all', tau)]
        for c in cs[cs.split == 'calibration'].itertuples():
            js = np.where((st + w > c.start_tick - S.t0) & (st < c.end_tick - S.t0))[0]
            roots = str(c.root).split('|'); ri = [D.idx[r] for r in roots if r in D.idx]
            per = []; tops = []; absn = 0
            for j in js:
                if not alarm[j] or np.isnan(score[j]).any(): absn += 1; per.append([0, 0, 0, D.n + 1]); continue
                per.append(list(np.mean([rank_metrics(score[j], i) for i in ri], 0)))
                if per[-1][0] < 1: tops.append(D.pl[int(np.argmax(score[j]))])
            per = np.array(per); a1 = per[:, 0].mean() if len(per) else 0.0
            a = C[max(0, c.start_tick - S.t0):c.end_tick - S.t0].sum(0)
            top = Counter(tops).most_common(1)[0][0] if tops else None
            rows.append(dict(dataset=ds, config=role, case_id=c.case_id, root=c.root, multi_root=len(roots) > 1, windows=len(js),
                             A1=a1, rank_mean=per[:, 3].mean() if len(per) else np.nan, abstained_windows=absn,
                             top1_when_wrong=top, relation=(rel(top, roots[0]) if top else ('abstenção' if absn else '')),
                             top1_share=(Counter(tops)[top] / len(tops) if tops else np.nan),
                             root_slow_calls=float(a[ri].sum()), median_other_slow_calls=float(np.median(np.delete(a, ri))),
                             top_slow_calls=(float(a[D.idx[top]]) if top else np.nan)))
    return rows

def categorize(r):
    if r.A1 >= 1: return 'acerto'
    if r.multi_root and r.A1 >= 0.5: return 'várias raízes (só uma no topo)'
    if r.abstained_windows == r.windows: return 'abstenção / sem score'
    if r.relation in ('chamador direto', 'antepassado'): return 'montante (chamador)'
    if r.relation in ('chamado direto', 'descendente'): return 'jusante (chamado)'
    if r.relation == 'irmão': return 'irmão'
    if r.root_slow_calls == 0: return 'raiz sem chamadas lentas (falha sem latência)'
    return 'sem relação'

if __name__ == '__main__':
    rows = []
    for ds in ['tracerca', 'shapleyiq']:
        spec = F['datasets'][ds]; D = I.Data(spec['prep'], spec['split'], True, spec['ticks_per_hour'])
        rel = relations(pd.read_csv(OUT / f'graph_{ds}.csv'))
        for role in ['base', 'frozen']: rows += analyse(ds, role, D, rel)
    R = pd.DataFrame(rows); R['category'] = R.apply(categorize, axis=1); R.to_csv(OUT / 'calibration_cases.csv', index=False)
    T = R.groupby(['dataset', 'config', 'category']).agg(cases=('case_id', 'size'), A1_lost=('A1', lambda x: (1 - x).sum())).reset_index()
    T.to_csv(OUT / 'categories.csv', index=False); pd.set_option('display.width', 250); print(T.round(2).to_string())
    F_ = R[R.A1 < 1]
    print(F_[F_.dataset == 'tracerca'][['config', 'case_id', 'root', 'A1', 'rank_mean', 'top1_when_wrong', 'relation', 'top1_share', 'root_slow_calls', 'top_slow_calls', 'median_other_slow_calls']].round(2).to_string())
    print(F_[F_.dataset == 'shapleyiq'].groupby(['config', 'top1_when_wrong', 'relation']).size().sort_values(ascending=False).head(20).to_string())
