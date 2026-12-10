#!/usr/bin/env python3
"""Etapa O: junta as 3 repetições em tabelas (CSV, Markdown, LaTeX booktabs) e desenha a figura de escalabilidade.
Corre no venv do TraceRCA (matplotlib). Uso: o_report.py results/O_runtime"""
import json, re, sys
from pathlib import Path
import numpy as np, pandas as pd
O = Path(sys.argv[1]); reps = [1, 2, 3]
def rss(f):
    t = Path(f).read_text(); m = re.search(r'(\d+)\s+maximum resident set size', t); r = re.search(r'([\d.]+) real', t)
    return int(m.group(1)) / 2**30, float(r.group(1))
rows = []
def add(rep, ds, method, diag, prep=None, proc=None):
    diag = np.asarray(diag, float); mem, wall = rss(O / f'rep{rep}/{proc}.time')
    rows.append(dict(rep=rep, dataset=ds, method=method, cases=len(diag), diag_med=np.median(diag), diag_p95=np.quantile(diag, .95), diag_tot=diag.sum(),
                     prep_med=np.nan if prep is None else np.median(prep), prep_tot=np.nan if prep is None else np.sum(prep), mem_gib=mem, proc_wall=wall, proc=proc))
for r in reps:
    G = pd.read_csv(O / f'rep{r}/gambit/gambit_timing_cases.csv')
    for (ds, m), g in G.groupby(['dataset', 'method']): add(r, ds, m, g.sec_diag, g.sec_prep, 'gambit')
    for ds in ['shapleyiq', 'tracerca']:
        d = pd.read_csv(O / f'rep{r}/siq_mr_{ds}/detail.csv')
        for m in ['ShapleyIQ', 'MicroRank']: add(r, ds, m, d[f'sec_{m}'], d.sec_load, f'siq_mr_{ds}')
        d = pd.read_csv(O / f'rep{r}/tr_{ds}/detail.csv'); add(r, ds, 'TraceRCA', d.sec_TraceRCA, None, f'tr_{ds}')
    B = pd.read_csv(O / f'rep{r}/siq_mr_rcaeval/baselines_test_cases.csv')
    for m in ['ShapleyIQ', 'MicroRank']: add(r, 'rcaeval', m, B[B.method == m].seconds, None, 'siq_mr_rcaeval')
    T = pd.read_csv(O / f'rep{r}/tr_rcaeval/tracerca_test_cases.csv'); add(r, 'rcaeval', 'TraceRCA', T.seconds, None, 'tr_rcaeval')
R = pd.DataFrame(rows); R.to_csv(O / 'runtime_reps.csv', index=False)
agg = R.groupby(['dataset', 'method']).agg(cases=('cases', 'first'),
    diag_med=('diag_med', 'median'), diag_p95=('diag_p95', 'median'), diag_tot=('diag_tot', 'median'), diag_tot_min=('diag_tot', 'min'), diag_tot_max=('diag_tot', 'max'),
    prep_med=('prep_med', 'median'), mem_gib=('mem_gib', 'max'), proc=('proc', 'first')).reset_index()
agg['throughput'] = agg.cases / agg.diag_tot
ref = agg[agg.method == 'GambitRCA K'].set_index('dataset').diag_tot; agg['x_vs_gambit'] = agg.diag_tot / agg.dataset.map(ref)
DS = {'tracerca': 'TraceRCA (17)', 'shapleyiq': 'ShapleyIQ (148)', 'rcaeval': 'RCAEval (180)'}
MO = ['GambitRCA K', 'GambitRCA M', 'ShapleyIQ', 'TraceRCA', 'MicroRank']
agg['dsn'] = agg.dataset.map(DS); agg = agg.set_index(['dataset', 'method']).loc[[(d, m) for d in DS for m in MO]].reset_index()
agg.to_csv(O / 'runtime_table.csv', index=False)
def ft(s):
    if s < 1e-3: return f'{s*1e6:.0f}\\,µs'
    if s < 1: return f'{s*1e3:.1f}\\,ms'
    return f'{s:.2f}\\,s' if s < 100 else f'{s:.0f}\\,s'
L = [r'\begin{table}[t]', r'\centering', r'\caption{Tempo de diagnóstico por caso (mediana e p95), total por dataset (mediana e mín.–máx. de 3 repetições), débito e memória de pico do processo. Mac mini M4 (10 núcleos, 24\,GB), Python 3.9.6, um processo de cada vez, sem paralelismo.}', r'\label{tab:runtime}',
     r'\small', r'\begin{tabular}{llrrrrr}', r'\toprule', r'Dataset & Método & Mediana/caso & p95/caso & Total [mín.--máx.] & Casos/s & Memória \\', r'\midrule']
md = ['| Dataset | Método | Mediana/caso | p95/caso | Total [mín–máx] | Casos/s | × GambitRCA K | Memória (processo) |', '|---|---|---|---|---|---|---|---|']
for i, a in agg.iterrows():
    tot = f"{ft(a.diag_tot)} [{ft(a.diag_tot_min)}--{ft(a.diag_tot_max)}]"
    thr = f'{a.throughput:,.0f}'.replace(',', '\\,') if a.throughput >= 10 else f'{a.throughput:.1f}'
    L.append(f"{a.dsn if a.method == MO[0] else ''} & {a.method} & {ft(a.diag_med)} & {ft(a.diag_p95)} & {tot} & {thr} & {a.mem_gib:.1f}\\,GB \\\\".replace('µs', '$\\mu$s'))
    if a.method == MO[-1] and a.dataset != 'rcaeval': L.append(r'\midrule')
    md.append(f"| {a.dsn} | {a.method} | {ft(a.diag_med)} | {ft(a.diag_p95)} | {tot.replace('--', '–')} | {a.throughput:,.1f} | {a.x_vs_gambit:,.0f}× | {a.mem_gib:.1f} GB |".replace('\\,', ' '))
L += [r'\bottomrule', r'\end{tabular}', r'\end{table}']
(O / 'runtime_table.tex').write_text('\n'.join(L) + '\n'); (O / 'runtime_table.md').write_text('\n'.join(md) + '\n'); print('\n'.join(md))
S = pd.read_csv(O / 'scaling/scaling_summary.csv')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(9, 3.6))
for part, mk, lab in [('diag_static', 'o', 'estático'), ('diag_delta', 's', 'pré-falha (delta)')]:
    q = S[S.part == part].assign(x=lambda d: d.W * d.n).sort_values('x'); ax[0].loglog(q.x, q['median'], mk, label=lab, alpha=.8)
q = S[S.part == 'diag_static'].assign(x=lambda d: d.W * d.n); x = np.array([1e3, 1e7]); c = np.median(q['median'] / q.x)
ax[0].loglog(x, c * x, 'k--', lw=.8, label='declive 1 (linear)'); ax[0].set_xlabel('janelas × serviços (W·n)'); ax[0].set_ylabel('tempo de diagnóstico (s)'); ax[0].legend(fontsize=8); ax[0].set_title('(a) diagnóstico')
q = S[S.part == 'prep'].sort_values('M'); ax[1].loglog(q.M, q['median'], 'o'); c = np.median(q['median'] / q.M); x = np.array([1e4, 1e7])
ax[1].loglog(x, c * x, 'k--', lw=.8); ax[1].set_xlabel('spans (M)'); ax[1].set_ylabel('tempo de agregação (s)'); ax[1].set_title('(b) preparação (n = 100)')
for a_ in ax: a_.grid(True, which='both', alpha=.2)
fig.tight_layout(); fig.savefig(O / 'scaling_loglog.pdf'); fig.savefig(O / 'scaling_loglog.png', dpi=200)
for part in ['diag_static', 'diag_delta']:
    q = S[S.part == part]; b = np.polyfit(np.log10(q.W * q.n), np.log10(q['median']), 1)[0]; print(part, 'declive', round(b, 3))
q = S[S.part == 'prep']; print('prep declive', round(np.polyfit(np.log10(q.M), np.log10(q['median']), 1)[0], 3))
