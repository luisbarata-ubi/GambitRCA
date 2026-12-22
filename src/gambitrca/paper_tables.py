#!/usr/bin/env python3
"""LaTeX tables (booktabs, in English) for the paper, from results already computed (nothing is recomputed).
Usage: paper_tables.py results/paper_tables"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from decimal import Decimal, ROUND_HALF_UP
def f2(x, d=2): return str(Decimal(repr(round(float(x), 9))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))
O = Path(sys.argv[1]); O.mkdir(parents=True, exist_ok=True); R = Path('results')
def ci(r, k, d=2):
    return f"{f2(r[k], d)} [{f2(r[k+'_lo'], d)}, {f2(r[k+'_hi'], d)}]"
def write(name, lines): (O / name).write_text('\n'.join(lines) + '\n'); print(f'--- {name}\n' + '\n'.join(lines))
# ---------- (a) main
M = pd.read_csv(R / 'M_depth/M_evaluation_summary.csv'); MR = pd.read_csv(R / 'M_depth/M_rcaeval_test_summary.csv'); MR = MR[MR.group == 'all']
get = {}
for ds in ['tracerca', 'shapleyiq']:
    for cfg, lab in [('single K', 'K'), ('M (rule)', 'M')]: get[(ds, lab)] = M[(M.dataset == ds) & (M.config == cfg)].iloc[0]
    S = pd.read_csv(R / f'F_baselines/{ds}/summary.csv').set_index('method')
    get[(ds, 'ShapleyIQ')] = S.loc['ShapleyIQ']; get[(ds, 'MicroRank')] = S.loc['MicroRank']
    get[(ds, 'TraceRCA')] = pd.read_csv(R / f'F_baselines/tracerca_method_{ds}/summary.csv').iloc[0]
get[('rcaeval', 'M')] = MR[MR.config == 'M (rule)'].iloc[0]
TS = pd.read_csv(R / 'L_rcaeval/test_summary.csv'); get[('rcaeval', 'K')] = TS[(TS.group == 'all') & (TS.method == 'GambitRCA')].iloc[0]  # pre-registered K: Stage L result
B = pd.read_csv(R / 'L_rcaeval/baselines_test_summary.csv').set_index('method')
get[('rcaeval', 'ShapleyIQ')] = B.loc['ShapleyIQ']; get[('rcaeval', 'MicroRank')] = B.loc['MicroRank']
get[('rcaeval', 'TraceRCA')] = pd.read_csv(R / 'L_rcaeval/tracerca_test_summary.csv').iloc[0]
NAMES = [('K', r'GambitRCA-P'), ('M', r'GambitRCA-$\Delta^{\dagger}$'), ('ShapleyIQ', 'ShapleyIQ'), ('TraceRCA', 'TraceRCA'), ('MicroRank', 'MicroRank')]
DS = [('tracerca', 'TraceRCA, held-out ($N=17$)'), ('shapleyiq', 'ShapleyIQ, held-out ($N=148$)'), ('rcaeval', 'RCAEval RE2/RE3, test ($N=180$)')]
L = [r'\begin{table*}[t]', r'\centering',
     r'\caption{Root-cause localization on the evaluation cases of each dataset, given the incident window. Values are means over cases with bootstrap 95\% confidence intervals (1000 resamples over cases, seed 20261208). A@$k$: proportion of cases whose root cause is among the top $k$ (ties counted in expectation; multi-root cases averaged per root); AvgR: mean rank of the root cause (lower is better; failures ranked $n+1$). Best value per dataset and metric in bold.}',
     r'\label{tab:main}', r'\small', r'\setlength{\tabcolsep}{4pt}', r'\begin{tabular}{llccc}', r'\toprule', r'Dataset & Method & A@1 & A@3 & AvgR \\', r'\midrule']
for ds, dl in DS:
    best = {k: (max if k != 'AvgR' else min)(get[(ds, m)][k] for m, _ in NAMES) for k in ['A@1', 'A@3', 'AvgR']}
    for i, (m, ml) in enumerate(NAMES):
        r = get[(ds, m)]; cells = []
        for k in ['A@1', 'A@3', 'AvgR']:
            c = ci(r, k); cells.append(r'\textbf{' + c.split(' [')[0] + '} [' + c.split(' [')[1] if np.isclose(r[k], best[k]) else c)
        L.append(f"{dl if i == 0 else ''} & {ml} & " + ' & '.join(cells) + r' \\')
    L.append(r'\midrule' if ds != 'rcaeval' else r'\bottomrule')
L += [r'\end{tabular}', r'\par\vspace{2pt}\footnotesize $^{\dagger}$GambitRCA-$\Delta$ was developed after the first RCAEval test of GambitRCA-P. It uses a pre-fault reference, exclusive latency and a depth weight where a real pre-fault period exists (TraceRCA and RCAEval), and is identical to GambitRCA-P on ShapleyIQ, whose normal traffic is semi-synthetic.', r'\end{table*}']
write('tab_main.tex', L)
# ---------- (b) RCAEval by system and fault
T = pd.read_csv(R / 'L_rcaeval/test_summary.csv'); MM = pd.read_csv(R / 'M_depth/M_rcaeval_test_summary.csv')
def a1(group, level, meth):
    if meth == 'M': q = MM[(MM.group == group) & (MM.level == level) & (MM.config == 'M (rule)')]
    else: q = T[(T.group == group) & (T.level == level) & (T.method == ('GambitRCA' if meth == 'K' else meth))]
    return q.iloc[0]
rows = [('system', 'OB', 'Online Boutique'), ('system', 'TT', 'Train Ticket'), ('suite', 'RE2', 'RE2 (resource/network)'), ('suite', 'RE3', 'RE3 (code-level)')]
rows += [('fault', f, f) for f in ['cpu', 'mem', 'disk', 'delay', 'loss', 'socket']] + [('fault', f, f.upper()) for f in ['f1', 'f2', 'f3', 'f4', 'f5']]
ms = ['K', 'M', 'ShapleyIQ', 'TraceRCA', 'MicroRank']
L = [r'\begin{table}[t]', r'\centering', r'\caption{A@1 on the 180 RCAEval test cases by system, suite and fault type ($N$ = cases per group). P: GambitRCA-P; $\Delta$: GambitRCA-$\Delta$. F1--F5 are the RE3 code-level faults. Best per row in bold.}', r'\label{tab:rcaeval_breakdown}', r'\small', r'\setlength{\tabcolsep}{3.5pt}',
     r'\begin{tabular}{lrccccc}', r'\toprule', r'Group & $N$ & P & $\Delta$ & ShapleyIQ & TraceRCA & MicroRank \\', r'\midrule']
prev = None
for g, lv, lab in rows:
    if prev and g != prev: L.append(r'\midrule')
    prev = g; vals = [a1(g, lv, m)['A@1'] for m in ms]; n = int(a1(g, lv, 'K')['cases']); b = max(vals)
    L.append(f'{lab} & {n} & ' + ' & '.join((r'\textbf{' + f2(v) + '}') if (np.isclose(v, b) and b > 0) else f2(v) for v in vals) + r' \\')
L.append(r'\midrule'); vals = [a1('all', 'all', m)['A@1'] for m in ms]; b = max(vals)
L.append(r'All & 180 & ' + ' & '.join((r'\textbf{' + f2(v) + '}') if (np.isclose(v, b) and b > 0) else f2(v) for v in vals) + r' \\')
L += [r'\bottomrule', r'\end{tabular}', r'\end{table}']
write('tab_rcaeval_breakdown.tex', L)
# ---------- (c) window
U = pd.read_csv(R / 'J_window_sweep/summary.csv'); S = pd.read_csv(R / 'J_window_sweep/selection.csv')
L = [r'\begin{table}[t]', r'\centering', r'\caption{Sensitivity of GambitRCA to the window size (A@1, offset 0). Windows are in minutes (TraceRCA, 1-min ticks) and seconds (ShapleyIQ, 1-s ticks). \emph{Base}: GambitRCA-$\Delta$0, the change score of the submitted method; \emph{Frozen}: configuration frozen after calibration (Stage I). Cal.: calibration cases (16 / 143); Held.: held-out cases (17 / 148). The last columns give the window chosen on calibration and the Spearman correlation between the calibration and held-out window rankings.}', r'\label{tab:window}', r'\small', r'\setlength{\tabcolsep}{2.6pt}']
W = [1, 2, 3, 5, 7, 10, 20, 30, 60]
L += [r'\begin{tabular}{lll' + 'c' * len(W) + 'cc}', r'\toprule', r'Dataset & Variant & Split & ' + ' & '.join(str(w) for w in W) + r' & Chosen & $\rho$ \\', r'\midrule']
for ds, dl in [('tracerca', 'TraceRCA'), ('shapleyiq', 'ShapleyIQ')]:
    for role, rl in [('base', 'Base'), ('frozen', 'Frozen')]:
        sel = S[(S.dataset == ds) & (S.role == role)].iloc[0]
        for sp, spl in [('calibration', 'Cal.'), ('evaluation', 'Held.')]:
            q = U[(U.dataset == ds) & (U.role == role) & (U.split == sp)].set_index('window')['A@1_off0']
            cells = [f2(q[w]) if w in q.index else '--' for w in W]
            ext = [f"{int(sel.window_chosen_on_calibration)}", f"{sel.spearman_calib_vs_heldout:.2f}"] if sp == 'calibration' else ['', '']
            L.append(f"{dl if (role == 'base' and sp == 'calibration') else ''} & {rl if sp == 'calibration' else ''} & {spl} & " + ' & '.join(cells) + ' & ' + ' & '.join(ext) + r' \\')
    if ds == 'tracerca': L.append(r'\midrule')
L += [r'\bottomrule', r'\end{tabular}', r'\end{table}']
write('tab_window.tex', L)
# ---------- (d) ablation (D) and calibration vs held-out (C): numbers from reports D and C (end-to-end protocol with the ADMXGB detector)
L = [r'\begin{table}[t]', r'\centering', r'\caption{Ablation of the scoring rule and of the per-service construction (A@1, end-to-end with the ADMXGB detector, $\tau=50$\,ms, $\alpha=0.5$; TraceRCA: all 33 incidents, trace-level ADMXGB selection, 5-min window; ShapleyIQ: 148 held-out cases, 5-s window). $\Delta$: change of the game score between windows (original GambitRCA); P: level/change variant weighted by $\alpha$ (GambitRCA-P); Change$^{+}$: $\max(\Delta,0)$; RobustZ: robust $z$-score of the level against the service history; Static: indicator $\phi$ of the current window, without temporal reference.}', r'\label{tab:ablation}', r'\small', r'\setlength{\tabcolsep}{4pt}',
     r'\begin{tabular}{llccccc}', r'\toprule', r'Dataset & Construction & $\Delta$ & P & Change$^{+}$ & RobustZ & Static \\', r'\midrule',
     r'TraceRCA & product ($\max \times |C|$) & 0.56 & 0.50 & 0.57 & 0.61 & 0.76 \\', r' & count ($|C|$) & 0.53 & 0.58 & 0.55 & 0.62 & 0.77 \\', r'\midrule',
     r'ShapleyIQ & product ($\max \times |C|$) & 0.25 & 0.04 & 0.26 & 0.04 & 0.56 \\', r' & count ($|C|$) & 0.22 & 0.04 & 0.23 & 0.05 & 0.72 \\',
     r'\bottomrule', r'\end{tabular}', r'\par\vspace{6pt}',
     r'\begin{tabular}{llcccc}', r'\toprule', r'Dataset & Score & Config.\ chosen on calibration & A@1 [95\% CI] & A@3 & AvgR \\', r'\midrule',
     r'TraceRCA (17) & $\Delta$ & 15 min, count, $\tau$=50 & 0.65 [0.44, 0.85] & 0.88 & 2.50 \\', r' & P & 15 min, count, $\tau$=20, $\alpha$=0 & 0.68 [0.47, 0.88] & 0.85 & 3.24 \\', r' & Static & 20 min, count, $\tau$=50 & 0.71 [0.47, 0.94] & 1.00 & 1.41 \\', r'\midrule',
     r'ShapleyIQ (148) & $\Delta$ & 5 s, product, $\tau$=100 & 0.25 [0.23, 0.28] & 0.39 & 10.73 \\', r' & P & 1 s, count, $\tau$=50, $\alpha$=0 & 0.15 [0.13, 0.18] & 0.20 & 14.46 \\', r' & Static & 60 s, count, $\tau$=50 & 0.77 [0.72, 0.82] & 0.97 & 1.48 \\',
     r'\bottomrule', r'\end{tabular}', r'\par\vspace{2pt}\footnotesize Bottom: configuration selected on the calibration cases only (16 / 143) and evaluated once on the held-out cases (end-to-end, trace-level ADMXGB selection).', r'\end{table}']
write('tab_ablation_calibration.tex', L)
# ---------- runtimes (English)
Q = pd.read_csv(R / 'O_runtime/runtime_table.csv')
def ft(s):
    if s < 1e-3: return f'{s*1e6:.0f}\\,$\\mu$s'
    if s < 1: return f'{s*1e3:.1f}\\,ms'
    return f'{s:.2f}\\,s' if s < 100 else f'{s:.0f}\\,s'
MN = {'GambitRCA K': 'GambitRCA-P', 'GambitRCA M': r'GambitRCA-$\Delta$'}; DN = dict(DS)
L = [r'\begin{table}[t]', r'\centering', r'\caption{Diagnosis time per case (median and 95th percentile over cases), total per dataset (median and [min, max] over 3 repetitions), throughput, and peak resident memory of the process. Times exclude loading the case data from disk; for GambitRCA they also exclude the per-service aggregation, which takes 0.10\,s (GambitRCA-P) / 0.35\,s (GambitRCA-$\Delta$) per RCAEval case (${\approx}395$k spans). Mac mini M4 (10 cores, 24\,GB), Python 3.9.6, single-threaded, one process at a time.}', r'\label{tab:runtime}', r'\small', r'\setlength{\tabcolsep}{3pt}',
     r'\begin{tabular}{llrrrrr}', r'\toprule', r'Dataset & Method & Median & p95 & Total [min, max] & Cases/s & Memory \\', r'\midrule']
for d, g in Q.groupby('dataset', sort=False):
    for i, a in enumerate(g.itertuples()):
        thr = f'{a.throughput:,.0f}'.replace(',', '\\,') if a.throughput >= 10 else f'{a.throughput:.1f}'
        L.append(f"{DN[d].split(',')[0] + ' (' + str(int(a.cases)) + ')' if i == 0 else ''} & {MN.get(a.method, a.method)} & {ft(a.diag_med)} & {ft(a.diag_p95)} & {ft(a.diag_tot)} [{ft(a.diag_tot_min)}, {ft(a.diag_tot_max)}] & {thr} & {a.mem_gib:.1f}\\,GB \\\\")
    L.append(r'\midrule')
L[-1] = r'\bottomrule'; L += [r'\end{tabular}', r'\end{table}']
write('tab_runtime.tex', L)
