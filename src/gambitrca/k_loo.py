#!/usr/bin/env python3
"""Etapa K: correções sugeridas pela análise de erros, avaliadas SÓ na calibração com leave-one-out (LOO).
Erros observados (k_error_analysis.py): (A) a raiz tem mais chamadas lentas no incidente mas perde no Δ (a janela anterior
já está contaminada pelo incidente); (B) serviços de muito tráfego ganham à raiz em contagem bruta; (C) chamadores a montante
herdam a latência do filho.
Correções:
  A  ancorar ao início do incidente (acc=True: Δ face à janela antes do início / soma desde o início);
  B  normalizar pelo próprio histórico do serviço (loc = zcount, z robusto da contagem de chamadas lentas);
  C  penalizar chamadores explicados pelo filho: s_i' = s_i − γ·max_{c filho de i} max(s_c, 0), γ ∈ {0; 0,25; 0,5; 1}
     (grafo de chamadas sem rótulos, k_graphs.py).
Grelha: loc ∈ {delta, static, zcount}, acc, excl, τ ∈ {20, 50, 100}, janela ∈ {3, 5, 10} (TraceRCA, min) ou {3, 5, 20} (ShapleyIQ, s), γ.
LOO: para cada caso de calibração k, escolhe a configuração com maior A@1 médio nos outros casos (desempate: ordem da
grelha, a atual primeiro) e regista o A@1 de k com ela. Famílias: só A, só B, só C, A+B, A+B+C (grelha toda).
Métrica: A@1 incident-mean (offset 0). Nada é calculado nos casos retidos."""
import itertools, json, sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import improvements as I
from pipeline import rank_metrics
OUT = Path(sys.argv[1]); commit = I.git_commit()
F = json.loads((HERE / 'frozen/FROZEN_CONFIG_stage_I.json').read_text())
WIN = {'tracerca': [3, 5, 10], 'shapleyiq': [3, 5, 20]}; GAM = [0, 0.25, 0.5, 1.0]
CUR = {'tracerca': {'frozen': ('delta', False, False, True, 100.0, 3), 'base': ('delta', False, False, False, 50.0, 3)},
       'shapleyiq': {'frozen': ('zcount', True, False, False, 20.0, 3), 'base': ('delta', False, False, False, 50.0, 20)}}
res_all = []
for ds in ['tracerca', 'shapleyiq']:
    spec = F['datasets'][ds]; D = I.Data(spec['prep'], spec['split'], True, spec['ticks_per_hour'])
    G = pd.read_csv(OUT / f'graph_{ds}.csv'); kids = {i: [D.idx[t] for t in G[G.source == p].target if t in D.idx] for p, i in D.idx.items()}
    cal = D.cases[D.cases.split == 'calibration']; cal_ids = list(cal.case_id)
    M = {}
    for loc, acc, excl, tau, w in itertools.product(['delta', 'static', 'zcount'], [False, True], [False, True], [20.0, 50.0, 100.0], WIN[ds]):
        per = {g: [] for g in GAM}
        for s in cal.series.unique():
            S = D.S[s]; cs = D.cases[D.cases.series == s]
            st, alarm, score, det, full = I.run_variant(S, list(cs.itertuples()), w, tau, (loc, acc, False, excl), None, spec['href'], spec['min_ref'], True)
            for c in cs[cs.split == 'calibration'].itertuples():
                js = np.where((st + w > c.start_tick - S.t0) & (st < c.end_tick - S.t0))[0]
                ri = [D.idx[r] for r in str(c.root).split('|') if r in D.idx]
                for g in GAM:
                    v = []
                    for j in js:
                        if not alarm[j] or np.isnan(score[j]).any(): v.append(0.0); continue
                        sc = score[j].copy()
                        if g:
                            pos = np.maximum(score[j], 0)
                            for i, ch in kids.items():
                                if ch: sc[i] = score[j][i] - g * pos[ch].max()
                        v.append(np.mean([rank_metrics(sc, i)[0] for i in ri]))
                    per[g].append((c.case_id, np.mean(v) if v else 0.0))
        for g in GAM:
            d = dict(per[g]); M[(loc, acc, False, excl, tau, w, g)] = np.array([d[k] for k in cal_ids])
        print(ds, loc, acc, excl, tau, w, flush=True)
    keys = list(M)
    def fam(name, cur):
        lc, ac, _, ex, ta, ww = cur
        if name == 'atual': return [cur + (0,)]
        allowed = {'A': lambda k: k[0] == lc and k[3] == ex and k[6] == 0,
                   'B': lambda k: k[0] in (lc, 'zcount') and k[1] == ac and k[3] == ex and k[6] == 0,
                   'C': lambda k: k[:6] == cur,
                   'A+B': lambda k: k[3] == ex and k[6] == 0,
                   'A+B+C': lambda k: True}[name]
        ks = [k for k in keys if allowed(k)]
        return [cur + (0,)] + [k for k in ks if k != cur + (0,)]
    for role, cur in CUR[ds].items():
        for name in ['atual', 'A', 'B', 'C', 'A+B', 'A+B+C']:
            ks = fam(name, cur); X = np.vstack([M[k] for k in ks]); n = X.shape[1]; loo = []; picks = []
            for i in range(n):
                m = (X.sum(1) - X[:, i]) / (n - 1); b = int(np.argmax(m)); loo.append(X[b, i]); picks.append(ks[b])
            full_best = ks[int(np.argmax(X.mean(1)))]
            res_all.append(dict(dataset=ds, start_from=role, family=name, n_configs=len(ks), cases=n,
                                A1_current=M[cur + (0,)].mean(), A1_LOO=float(np.mean(loo)),
                                A1_insample_best=float(X.mean(1).max()), best_config_all_cases=str(full_best),
                                most_picked=str(pd.Series([str(p) for p in picks]).mode().iloc[0])))
    pd.DataFrame({str(k): v for k, v in M.items()}, index=cal_ids).to_csv(OUT / f'loo_matrix_{ds}.csv')
R = pd.DataFrame(res_all); R.to_csv(OUT / 'loo_results.csv', index=False)
(OUT / 'loo_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, doc=__doc__), indent=2, ensure_ascii=False))
pd.set_option('display.width', 250); print(R.round(3).to_string())
