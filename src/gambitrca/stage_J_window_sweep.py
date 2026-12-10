#!/usr/bin/env python3
"""Etapa J: varrimento do tamanho da janela do GambitRCA (base Δ e versão congelada da Etapa I), tudo o resto fixo.
Protocolo da Etapa F: localização dado o incidente (alarme = janelas que intersetam o incidente, sem ADMXGB),
métrica = média sobre as janelas do incidente; IC95 bootstrap sobre casos (1000, seed 20261208), calculado no offset 0.
Offsets da grelha de janelas: 0, 0,2, 0,4, 0,6, 0,8 de w (arredondados ao tick; duplicados removidos para w pequenos).
Escolha da janela: maior A@1 médio sobre offsets na calibração (desempate: menor AvgR, depois menor janela).
Configurações fixas: base = Δ, product, τ=50 (como na Etapa F); congelada = FROZEN_CONFIG_stage_I.json (variante e τ),
só a janela varia. ShapleyIQ: série semi-sintética da Etapa I (120 s de tráfego normal antes de cada cenário)."""
import json, sys, time
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import improvements as I
from scipy.stats import spearmanr
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); t00 = time.perf_counter(); commit = I.git_commit()
F = json.loads((HERE / 'frozen/FROZEN_CONFIG_stage_I.json').read_text())
WIN = {'tracerca': [1, 2, 3, 5, 7, 10, 15, 20, 30, 60], 'shapleyiq': [1, 2, 3, 5, 7, 10, 20, 30, 60]}
FR = [0, 0.2, 0.4, 0.6, 0.8]; rows = []; cases_rows = []
for ds, spec in F['datasets'].items():
    D = I.Data(spec['prep'], spec['split'], True, spec['ticks_per_hour']); fin = spec['configs']['final']
    for role, var, tau, wfrozen in [('base', 'base', 50.0, 5), ('frozen', fin['variant'], float(fin['tau']), fin['window'])]:
        for w in WIN[ds]:
            offs = sorted(set(int(round(f * w)) for f in FR))
            for o in offs:
                t = time.perf_counter(); R = D.evaluate_splits(w, tau, I.VARIANTS[var], None, spec['href'], spec['min_ref'], o)
                for sp, X in R.items():
                    s = I.summarize(X, 1000 if o == 0 else 0, 20261208)
                    rows.append(dict(dataset=ds, role=role, variant=var, tau=tau, window=w, offset=o, split=sp,
                                     frozen_window=wfrozen, seconds=time.perf_counter() - t, **s))
                    if o == 0: cases_rows.append(pd.DataFrame(X[:, 4:8], columns=['A@1', 'A@2', 'A@3', 'AvgR']).assign(dataset=ds, role=role, window=w, split=sp))
            print(ds, role, w, flush=True)
A = pd.DataFrame(rows); A.to_csv(out / 'all_offsets.csv', index=False); pd.concat(cases_rows).to_csv(out / 'cases_offset0.csv', index=False)
g = A.groupby(['dataset', 'role', 'split', 'window'])
S = g[['A@1', 'A@3', 'AvgR']].mean().add_suffix('_offmean').join(g['A@1'].min().rename('A@1_offmin')).join(g['A@1'].max().rename('A@1_offmax')).join(g.offset.nunique().rename('n_offsets'))
z = A[A.offset == 0].set_index(['dataset', 'role', 'split', 'window'])[['A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'A@3_lo', 'A@3_hi', 'AvgR', 'AvgR_lo', 'AvgR_hi', 'cases']].add_suffix('_off0')
S = S.join(z).reset_index(); S.to_csv(out / 'summary.csv', index=False)
sel = []
for (ds, role), q in S.groupby(['dataset', 'role']):
    c = q[q.split == 'calibration'].set_index('window'); e = q[q.split == 'evaluation'].set_index('window')
    wc = c.sort_values(['A@1_offmean', 'AvgR_offmean'], ascending=[False, True], kind='stable').index[0]
    we = e.sort_values(['A@1_offmean', 'AvgR_offmean'], ascending=[False, True], kind='stable').index[0]
    rho, p = spearmanr(c.loc[e.index, 'A@1_offmean'], e['A@1_offmean'])
    sel.append(dict(dataset=ds, role=role, window_chosen_on_calibration=wc, calib_A1=c.loc[wc, 'A@1_offmean'],
                    heldout_A1_at_chosen=e.loc[wc, 'A@1_offmean'], heldout_A1_at_chosen_off0=e.loc[wc, 'A@1_off0'],
                    heldout_A1_at_chosen_lo=e.loc[wc, 'A@1_lo_off0'], heldout_A1_at_chosen_hi=e.loc[wc, 'A@1_hi_off0'],
                    heldout_A3_at_chosen=e.loc[wc, 'A@3_offmean'], heldout_AvgR_at_chosen=e.loc[wc, 'AvgR_offmean'],
                    best_window_heldout_OPTIMISTIC=we, heldout_A1_best_OPTIMISTIC=e.loc[we, 'A@1_offmean'],
                    spearman_calib_vs_heldout=rho, spearman_p=p, n_windows=len(e)))
Sel = pd.DataFrame(sel); Sel.to_csv(out / 'selection.csv', index=False)
(out / 'run_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, seconds=time.perf_counter() - t00, doc=__doc__), indent=2, ensure_ascii=False))
pd.set_option('display.width', 250)
print(S[['dataset', 'role', 'split', 'window', 'A@1_offmean', 'A@1_offmin', 'A@1_offmax', 'A@1_lo_off0', 'A@1_hi_off0', 'A@3_offmean', 'AvgR_offmean', 'cases_off0']].round(3).to_string())
print(Sel.round(3).T.to_string())
