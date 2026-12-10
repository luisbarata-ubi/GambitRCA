#!/usr/bin/env python3
"""Stage Q: LaTeX tables of the ablation and of the phase split, and the scalability CSV."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from decimal import Decimal, ROUND_HALF_UP
def f2(x, d=2): return str(Decimal(repr(round(float(x), 9))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))
O = Path('results/Q_ablation'); S = pd.read_csv(O / 'q_summary_all.csv').set_index(['dataset', 'variant'])
DS = [('tracerca', 'TraceRCA (17)'), ('shapleyiq', 'ShapleyIQ (148)'), ('rcaeval', 'RCAEval (180)')]
V = [('Δ orig.', r'$\Delta$ (submitted, adjacent window)'), ('P orig.', r'P (submitted, $\alpha=0.5$, MAD)'), ('static', r'Per-window $a_i$ (no accumulation, $\gamma=0$)'),
     ('K γ=0', r'GambitRCA-P without caller penalty ($\gamma=0$)'), ('K', r'GambitRCA-P (full)'), ('M no own latency', r'GambitRCA-$\Delta$ without exclusive latency'),
     ('M no depth', r'GambitRCA-$\Delta$ without depth weight ($\beta=0$)'), ('M γ=0', r'GambitRCA-$\Delta$ without caller penalty ($\gamma=0$)'), ('M', r'GambitRCA-$\Delta$ (full)')]
def cell(ds, v, k):
    if (ds, v) not in S.index: return 'n/a'
    return f2(S.loc[(ds, v), k])
L = [r'\begin{table*}[t]', r'\centering', r'\caption{Ablation on the evaluation cases, same protocol as Table~\ref{tab:main} (localization given the incident, $\tau=50$\,ms, 5-tick windows, nothing re-tuned). GambitRCA-$\Delta$ requires a real pre-fault period and is not applicable (n/a) to the semi-synthetic ShapleyIQ series.}', r'\label{tab:ablation_main}', r'\small',
     r'\begin{tabular}{lcccccc}', r'\toprule', r' & \multicolumn{2}{c}{TraceRCA (17)} & \multicolumn{2}{c}{ShapleyIQ (148)} & \multicolumn{2}{c}{RCAEval (180)} \\', r'\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}', r'Variant & A@1 & A@3 & A@1 & A@3 & A@1 & A@3 \\', r'\midrule']
for i, (v, vl) in enumerate(V):
    if i in (3, 5): L.append(r'\midrule')
    L.append(vl + ' & ' + ' & '.join(f'{cell(d, v, "A1")} & {cell(d, v, "A3")}' for d, _ in DS) + r' \\')
L += [r'\bottomrule', r'\end{tabular}', r'\end{table*}']; (O / 'tab_ablation_main.tex').write_text('\n'.join(L) + '\n')
VP = [('Δ orig.', r'$\Delta$ (submitted)'), ('P orig.', 'P (submitted)'), ('K', 'GambitRCA-P'), ('M', r'GambitRCA-$\Delta$')]
L = [r'\begin{table}[t]', r'\centering', r'\caption{A@1 by incident phase on the evaluation cases (same protocol as Table~\ref{tab:main}). Onset: first window intersecting the incident; sustained: the following windows (cases with a single incident window excluded; $N_s$ = cases with sustained windows).}', r'\label{tab:phase}', r'\small', r'\setlength{\tabcolsep}{3.5pt}',
     r'\begin{tabular}{lcccccc}', r'\toprule', r' & \multicolumn{2}{c}{TraceRCA} & \multicolumn{2}{c}{ShapleyIQ} & \multicolumn{2}{c}{RCAEval} \\', r'\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}',
     r'Method & Onset & Sust. & Onset & Sust. & Onset & Sust. \\', r'\midrule']
for v, vl in VP: L.append(vl + ' & ' + ' & '.join(f'{cell(d, v, "A1_onset")} & {cell(d, v, "A1_sust")}' for d, _ in DS) + r' \\')
ns = ' & '.join(f'{int(S.loc[(d, "K"), "A1_onset_n"])} & {int(S.loc[(d, "K"), "A1_sust_n"])}' for d, _ in DS)
L += [r'\midrule', r'$N$ / $N_s$ & ' + ns + r' \\', r'\bottomrule', r'\end{tabular}', r'\end{table}']; (O / 'tab_phase.tex').write_text('\n'.join(L) + '\n')
Z = pd.read_csv('results/O_runtime/scaling/scaling_summary.csv')
d = Z[Z.part.str.startswith('diag')].assign(variant=lambda x: x.part.str.replace('diag_', '')).rename(columns={'n': 'services', 'W': 'windows', 'M': 'cells_in_input', 'median': 'diag_s_median', 'min': 'diag_s_min', 'max': 'diag_s_max'})
p = Z[Z.part == 'prep'].rename(columns={'M': 'spans', 'n': 'services', 'median': 'agg_s_median', 'min': 'agg_s_min', 'max': 'agg_s_max'})
d[['variant', 'services', 'windows', 'cells_in_input', 'diag_s_median', 'diag_s_min', 'diag_s_max']].astype({'windows': int}).to_csv(O / 'scaling_diag.csv', index=False)
p[['services', 'spans', 'agg_s_median', 'agg_s_min', 'agg_s_max']].to_csv(O / 'scaling_agg.csv', index=False)
for f in ['tab_ablation_main.tex', 'tab_phase.tex', 'scaling_diag.csv', 'scaling_agg.csv']: print('===', f); print((O / f).read_text())
