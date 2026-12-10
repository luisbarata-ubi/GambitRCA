#!/usr/bin/env python3
"""Escolhe configurações só com resultados de calibração (summary.csv, fase 'all').
Critério: maior A@1 fim-a-fim; desempate por maior A@3, menor AvgR, menor janela, depois ordem lexicográfica.
- por conjunto de dados e método: --summaries NOME=dir[,dir...] (vários dirs = vários H_ref, cada um com run_meta.json)
- comum: configuração (janela em ticks, construção, tau, alpha) com maior média de A@1 entre conjuntos de dados,
  usando para cada conjunto o H_ref escolhido por esse conjunto para esse método."""
import argparse, json
from pathlib import Path
import pandas as pd
p = argparse.ArgumentParser(); p.add_argument('--summaries', nargs='+', required=True); p.add_argument('--output', required=True)
a = p.parse_args()
KEY = ['window', 'selection', 'tau', 'construction', 'alpha', 'href', 'min_ref']
frames = []
for spec in a.summaries:
    name, dirs = spec.split('=')
    for d in dirs.split(','):
        cfg = json.loads((Path(d) / 'run_meta.json').read_text())['config']
        S = pd.read_csv(Path(d) / 'summary.csv'); S = S[S.phase == 'all']
        frames.append(S.assign(dataset=name, href=cfg['href'], min_ref=cfg['min_ref'], coverage_rule=cfg['coverage'], source=d))
S = pd.concat(frames, ignore_index=True)
def best(g):
    return g.sort_values(['A@1', 'A@3', 'AvgR', 'window', 'tau', 'construction', 'alpha', 'href'],
                         ascending=[False, False, True, True, True, True, True, True]).iloc[0]
per = S.groupby(['dataset', 'method'], group_keys=False).apply(best).reset_index(drop=True)
rows = []
for m, g in S.groupby('method'):
    # H_ref por conjunto: o escolhido na seleção específica desse conjunto
    hsel = per[per.method == m].set_index('dataset')[['href', 'min_ref']]
    gg = g.merge(hsel, left_on='dataset', right_index=True, suffixes=('', '_sel'))
    gg = gg[(gg.href == gg.href_sel) & (gg.min_ref == gg.min_ref_sel)]
    k = ['window', 'tau', 'construction', 'alpha']
    agg = gg.groupby(k).agg(n_ds=('dataset', 'nunique'), A1=('A@1', 'mean'), A3=('A@3', 'mean'), AvgR=('AvgR', 'mean')).reset_index()
    agg = agg[agg.n_ds == S.dataset.nunique()]
    b = agg.sort_values(['A1', 'A3', 'AvgR', 'window', 'tau', 'construction', 'alpha'],
                        ascending=[False, False, True, True, True, True, True]).iloc[0]
    for ds in S.dataset.unique():
        r = gg[(gg.dataset == ds) & (gg.window == b.window) & (gg.tau == b.tau) & (gg.construction == b.construction) & (gg.alpha == b.alpha)].iloc[0]
        r = r.copy(); r['choice'] = 'common'; r['common_mean_A1'] = b.A1; rows.append(r)
per['choice'] = 'dataset_specific'
out = pd.concat([per, pd.DataFrame(rows)], ignore_index=True)
cols = ['choice', 'dataset', 'method'] + KEY + ['coverage_rule', 'A@1', 'A@3', 'AvgR', 'cases', 'cases_with_evaluation', 'coverage', 'common_mean_A1', 'source']
cols = list(dict.fromkeys(c for c in cols if c in out.columns))
Path(a.output).parent.mkdir(parents=True, exist_ok=True)
out[cols].to_csv(a.output, index=False); print(out[cols].to_string())
