#!/usr/bin/env python3
"""Etapa M: aplicação ÚNICA da regra congelada (frozen/FROZEN_CONFIG_M.json) aos 180 casos de teste do RCAEval (análise posterior; casos já usados na Etapa L) e da K única para comparação. Baseado em L2b:
Etapa L2b (profundidade = mediana da profundidade dos spans do serviço nas traces; análise posterior, SÓ nos 60 casos de calibração do RCAEval; os 180 de teste não são usados):
correções para o serviço de entrada dominante, avaliadas com leave-one-out (LOO).
  pre : referência pré-falha — loc=delta com acc=True (a_i agora − a_i na janela anterior ao início do incidente)
        em vez de static acumulado;
  excl: latência própria do span = duração − soma das durações dos filhos diretos (mínimo 0);
  gam : penalização do chamador pelo filho (γ ∈ {0, 1}), como na Etapa K;
  dep : peso da profundidade d_i (distância mínima à entrada no grafo pré-falha, normalizada por max d):
        s' = s·(1+β·d) se s>0, s/(1+β·d) se s≤0, β ∈ {0, 0.5, 1, 2}.
Fixos: tick 60 s (escolhido na Etapa L), janela 5, τ=50 ms. Métrica: A@1 média nas janelas do incidente.
LOO: em cada caso, configuração escolhida nos outros 59 (desempate: ordem da grelha, a congelada primeiro)."""
import itertools, json, sys
from collections import namedtuple, deque
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import improvements as I
from rcaeval_common import CONV, metrics, COLS, summarize
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); commit = I.git_commit()
UNIT, W, TAU = 60, 5, 50.0
Case = namedtuple('Case', 'case_id series root start_tick end_tick split')
T = pd.read_csv(CONV.parent / 'cases.csv'); T = T[T.split == 'test']
MC = json.loads((HERE / 'frozen/FROZEN_CONFIG_M.json').read_text())['configs']['rcaeval']
CN = {('static', False, 1.0, 0.0): 'K única', (MC['loc'], MC['excl'], MC['gamma'], MC['beta']): 'M (regra)'}; CF = list(CN)
rows = []
for c in T.itertuples():
    d = pd.read_pickle(CONV / f'{c.case}.pkl'); inj = c.inject_s * 1_000_000
    d = d.drop_duplicates('span_id').reset_index(drop=True)
    kid = d.groupby('parent_id').dur_us.sum(); d['excl_us'] = (d.dur_us - d.span_id.map(kid).fillna(0)).clip(lower=0)
    players = sorted(d.service.unique()); idx = {p: i for i, p in enumerate(players)}
    pre = d[d.trace_start_us < inj]; par = pre.set_index('span_id').service
    e = pre[pre.parent_id.isin(par.index)]; edges = set(zip(e.parent_id.map(par), e.service)) - {(a, a) for a in players}
    kids = {idx[p]: [idx[q] for (a, q) in edges if a == p] for p in players}
    entry = set(pre[pre.parent_id == ''].service)
    # profundidade de cada span na sua trace (0 = raiz da trace), só tráfego pré-falha; profundidade do serviço = mediana
    pp = pre.drop_duplicates('span_id').set_index('span_id').parent_id; dep = pd.Series(np.where(pp.values == '', 0, -1), index=pp.index)
    for _ in range(30):
        m = dep.values < 0
        if not m.any(): break
        pd_ = pp[m].map(dep); ok = pd_.notna() & (pd_ >= 0); dep.loc[pd_[ok].index] = pd_[ok] + 1
        if not ok.any(): break
    sd = pre.drop_duplicates('span_id').assign(dep=pre.drop_duplicates('span_id').span_id.map(dep))
    med = sd[sd.dep >= 0].groupby('service').dep.median(); depth = {p: float(med.get(p, 0)) for p in players}
    dv = np.array([depth[p] if np.isfinite(depth[p]) else 0 for p in players], float); dn = dv / max(dv.max(), 1)
    d['tick'] = d.start_us // (UNIT * 1_000_000)
    ticks = pd.DataFrame({'series': c.case, 'tick': np.arange(d.tick.min(), d.tick.max() + 1)})
    S = {}
    for excl in [False, True]:
        lat = (d.excl_us if excl else d.dur_us) / 1000.0
        slow = d.assign(lat=lat)[lat > TAU]
        tt = slow.groupby(['tick', 'service']).agg(calls=('lat', 'size'), lat_max=('lat', 'max')).reset_index().assign(series=c.case, tau=TAU, selection='all')
        S[excl] = I.Series(tt, ticks, c.case, players)
    cc = Case(c.case, c.case, c.root, int(c.inject_s // UNIT), int(d.tick.max()) + 1, 'test')
    for loc, excl, gam, beta in CF:
        if True:
            st, alarm, score, det, full = I.run_variant(S[excl], [cc], W, TAU, (loc, True, False, False), None, 0, 0, True)
            js = np.where((st + W > cc.start_tick - S[excl].t0) & (st < cc.end_tick - S[excl].t0))[0]
            if True:
                if True:
                    v = []
                    for j in js:
                        if not alarm[j] or np.isnan(score[j]).any(): v.append(metrics(None, players, c.root)); continue
                        sc = score[j].copy(); pos = np.maximum(score[j], 0)
                        if gam:
                            for i, ch in kids.items():
                                if ch: sc[i] = score[j][i] - gam * pos[ch].max()
                        if beta: sc = np.where(sc > 0, sc * (1 + beta * dn), sc / (1 + beta * dn))
                        v.append(metrics(sc, players, c.root))
                    m = list(np.mean(v, 0)) if v else metrics(None, players, c.root)
                    rows.append(dict(case=c.case, suite=c.suite, system=c.system, fault=c.fault, root=c.root, config=CN[(loc, excl, gam, beta)], root_depth=depth.get(c.root), **dict(zip(COLS, m))))
    print(c.case, flush=True)
R = pd.DataFrame(rows); R.to_csv(OUT / 'M_rcaeval_test_cases.csv', index=False); out = []
for by in [None, 'system', 'suite', 'fault']:
    for k, g in R.groupby(['config'] + ([by] if by else [])):
        k = k if isinstance(k, tuple) else (k,); out.append(dict(group=by or 'all', config=k[0], level=k[1] if by else 'all', **summarize(g[COLS].values)))
S = pd.DataFrame(out); S.to_csv(OUT / 'M_rcaeval_test_summary.csv', index=False)
(OUT / 'M_rcaeval_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, config=MC), indent=2, ensure_ascii=False))
pd.set_option('display.width', 250); print(S[['group', 'config', 'level', 'cases', 'A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'AvgR', 'AvgR_lo', 'AvgR_hi']].round(3).to_string())
