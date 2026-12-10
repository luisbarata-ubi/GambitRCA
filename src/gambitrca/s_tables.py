#!/usr/bin/env python3
"""LaTeX tables and CSV files of stages S (extended ablation), P (window), Q (τ) and R (γ, β, offset) from results/S_sens."""
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import numpy as np, pandas as pd
def f(x, d=2):
    if pd.isna(x): return '--'
    return str(Decimal(repr(round(float(x), 9))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))
S = Path('results/S_sens'); P = pd.concat([pd.read_csv(S / f'cases_{d}.csv') for d in ['tracerca', 'shapleyiq', 'rcaeval']], ignore_index=True)
DS = [('tracerca', 'TraceRCA'), ('shapleyiq', 'ShapleyIQ'), ('rcaeval', 'RCAEval')]
NS = {('tracerca', 'calibration'): 16, ('tracerca', 'evaluation'): 17, ('shapleyiq', 'calibration'): 143, ('shapleyiq', 'evaluation'): 148,
      ('rcaeval', 'calibration'): 60, ('rcaeval', 'test'): 180}
P['split'] = P.split.replace({'test': 'evaluation'})
def boot(x, seed=20261208):
    x = np.asarray(x, float); B = np.random.default_rng(seed).integers(0, len(x), (1000, len(x))); return np.percentile(x[B].mean(1), [2.5, 97.5])
# ---------- S: ablation
A = P[P.exp == 'abl']; out = []
for (ds, sp, v), g in A.groupby(['dataset', 'split', 'variant'], sort=False):
    lo, hi = boot(g.A1); out.append(dict(dataset=ds, split=sp, variant=v, cases=len(g), A1=g.A1.mean(), A1_lo=lo, A1_hi=hi, A3=g.A3.mean(), AvgR=g.AvgR.mean(),
                                         coverage=g.covered.mean(), A1_onset=g.A1_onset.mean(), A1_sust=g.A1_sust.mean(), sust_cases=g.A1_sust.notna().sum()))
AB = pd.DataFrame(out); O = Path('results/S_ablation_main'); O.mkdir(exist_ok=True); AB.to_csv(O / 'ablation_summary.csv', index=False)
A.to_csv(O / 'ablation_cases.csv', index=False)
ROWS = [('static', r'(a) Per-window $a_i$'), ('max', r'(b) Max latency only'), ('count', r'(c) Slow-call count only'),
        ('chpos', r'(d) Change-positive $\max(\Delta a_i,0)$'), ('z', r'(e) $z$-score of max latency$^{\S}$'),
        ('delta_orig', r'(f) $\Delta$ (submitted)'), ('P_orig', r'(g) P (submitted)$^{\ddagger}$'), ('P_orig_min2', r"(g$'$) P, $\geq$2 ref.\ windows"),
        ('K_g0', r'(h) GambitRCA-P, $\gamma=0$'), ('K', r'(i) GambitRCA-P'),
        ('M_noexcl', r'(j) GambitRCA-$\Delta$, incl.\ latency'), ('M_nodepth', r'(k) GambitRCA-$\Delta$, $\beta=0$'),
        ('M_g0', r'(l) GambitRCA-$\Delta$, $\gamma=0$'), ('M', r'(m) GambitRCA-$\Delta$')]
X = AB.set_index(['dataset', 'split', 'variant'])
def abl_table(sp, label, cap):
    L = [r'\begin{table*}[t]', r'\centering', r'\caption{' + cap + '}', r'\label{' + label + '}', r'\scriptsize', r'\setlength{\tabcolsep}{2.2pt}',
         r'\begin{tabular}{l' + 'cccc' * 3 + '}', r'\toprule',
         ' & ' + ' & '.join(r'\multicolumn{4}{c}{%s ($N=%d$)}' % (n, NS[(d, sp if not (d == 'rcaeval' and sp == 'evaluation') else 'test')]) for d, n in DS) + r' \\',
         r'\cmidrule(lr){2-5}\cmidrule(lr){6-9}\cmidrule(lr){10-13}', 'Variant' + r' & A@1 [95\% CI] & A@3 & AvgR & Cov.' * 3 + r' \\', r'\midrule']
    for i, (v, lab) in enumerate(ROWS):
        if i in (5, 8, 10): L.append(r'\midrule')
        cells = []
        for d, _ in DS:
            if (d, sp, v) not in X.index: cells.append(r'\multicolumn{4}{c}{n/a}'); continue
            r = X.loc[(d, sp, v)]; cells.append(f'{f(r.A1)} [{f(r.A1_lo)}, {f(r.A1_hi)}] & {f(r.A3)} & {f(r.AvgR)} & {f(r.coverage)}')
        L.append(lab + ' & ' + ' & '.join(cells) + r' \\')
    L += [r'\bottomrule', r'\end{tabular}', r'\par\vspace{2pt}\footnotesize ' +
          r'Same protocol as Table~\ref{tab:main} ($\tau=50$\,ms, 5-tick windows, offset 0, nothing re-tuned). Rows (a)--(g$^\prime$) use no caller penalty ($\gamma=0$). Cov.: fraction of cases with at least one ranking produced in the incident windows; windows without a ranking (abstention) count as failures with rank $n+1$. '
          r'$^{\S}$Mean and standard deviation over the $\leq 20$ preceding normal windows ($\geq 2$ required); on ShapleyIQ these are the semi-synthetic normal block. '
          r'$^{\ddagger}$Submitted settings: $\alpha=0.5$, reference = median/MAD of the last $H=20$ complete normal windows, $\geq 10$ required, $\epsilon=10^{-6}$; RCAEval has only 2--3 pre-fault windows, hence the relaxed row (g$^\prime$). '
          r'GambitRCA-$\Delta$ needs a real pre-fault period and is not applicable to the semi-synthetic ShapleyIQ series.', r'\end{table*}']
    return '\n'.join(L) + '\n'
(O / 'tab_ablation_main.tex').write_text(abl_table('evaluation', 'tab:ablation_main', r'Ablation and simple baselines on the evaluation cases (TraceRCA held-out, ShapleyIQ held-out, RCAEval test).'))
(O / 'tab_ablation_main_calibration.tex').write_text(abl_table('calibration', 'tab:ablation_main_cal', r'Ablation and simple baselines on the calibration cases (same rows as Table~\ref{tab:ablation_main}).'))
# ---------- summary per configuration (mean over cases)
def summ(exp, keys):
    g = P[P.exp == exp].groupby(['dataset', 'split', 'variant'] + keys)
    return g.agg(cases=('A1', 'size'), A1=('A1', 'mean'), A3=('A3', 'mean'), AvgR=('AvgR', 'mean'), coverage=('covered', 'mean')).reset_index()
SPL = [('calibration', 'Cal.'), ('evaluation', 'Eval.')]; MET = [('K', 'GambitRCA-P'), ('M', r'GambitRCA-$\Delta$')]
def grid_table(T, key, cols, caption, label, colhead):
    T = T.set_index(['dataset', 'split', 'variant', key]); L = [r'\begin{table*}[t]', r'\centering', r'\caption{' + caption + '}', r'\label{' + label + '}', r'\small',
         r'\setlength{\tabcolsep}{3pt}', r'\begin{tabular}{lll' + 'c' * len(cols) + '}', r'\toprule', r'Dataset & Method & Split & ' + ' & '.join(colhead) + r' \\']
    for metric, mname in [('A1', 'A@1'), ('AvgR', 'AvgR')]:
        L += [r'\midrule', r'\multicolumn{%d}{l}{\emph{%s}} \\' % (3 + len(cols), mname)]
        for d, dn in DS:
            first = True
            for v, vn in MET:
                for sp, spn in SPL:
                    cells = [f(T.loc[(d, sp, v, c), metric]) if (d, sp, v, c) in T.index else '--' for c in cols]
                    if d == 'shapleyiq' and v == 'M': cells = ['n/a'] * len(cols)
                    L.append(f"{dn if first else ''} & {vn if sp == 'calibration' else ''} & {spn} & " + ' & '.join(cells) + r' \\'); first = False
    L += [r'\bottomrule', r'\end{tabular}', r'\end{table*}']; return '\n'.join(L) + '\n'
W = summ('win', ['w']); O = Path('results/P_window_KM'); O.mkdir(exist_ok=True); W.to_csv(O / 'window_KM_summary.csv', index=False)
(O / 'tab_window_KM.tex').write_text(grid_table(W, 'w', [1, 2, 3, 5, 7, 10, 20, 30],
    r'Window-size sensitivity of GambitRCA-P (K) and GambitRCA-$\Delta$ (M), same protocol as Table~\ref{tab:main} ($\tau=50$\,ms, offset 0). Windows in ticks: minutes on TraceRCA and RCAEval, seconds on ShapleyIQ (RCAEval: 1, 2, 3, 5, 10 only; its pre-fault period is 12--15 min). The frozen configurations use 5 ticks. Cal.: calibration (16 / 143 / 60 cases); Eval.: held-out / test (17 / 148 / 180).',
    'tab:window_KM', ['1', '2', '3', '5', '7', '10', '20', '30']))
T = summ('tau', ['tau']); O = Path('results/Q_tau'); O.mkdir(exist_ok=True); T.to_csv(O / 'tau_summary.csv', index=False)
(O / 'tab_tau.tex').write_text(grid_table(T, 'tau', [0.0, 20.0, 50.0, 100.0, 200.0],
    r'Sensitivity to the slow-call threshold $\tau$ (ms), same protocol as Table~\ref{tab:main} (5-tick windows, offset 0). The frozen configurations use $\tau=50$\,ms; $\tau=0$ keeps every call. Cal.: calibration; Eval.: held-out / test.',
    'tab:tau', ['0', '20', '50', '100', '200']))
O = Path('results/R_sens'); O.mkdir(exist_ok=True); G = summ('gb', ['gamma', 'beta']); G.to_csv(O / 'gamma_beta_calibration.csv', index=False)
OF = summ('off', ['off']); OF.to_csv(O / 'offset_summary.csv', index=False)
Gi = G.set_index(['dataset', 'variant', 'gamma', 'beta'])
L = [r'\begin{table}[t]', r'\centering', r'\caption{Sensitivity to the caller penalty $\gamma$ and the depth weight $\beta$ on the calibration cases only (A@1; $\tau=50$\,ms, 5-tick windows). Frozen values: $\gamma=1$ (both), $\beta=1$ (GambitRCA-$\Delta$).}',
     r'\label{tab:gamma_beta}', r'\small', r'\setlength{\tabcolsep}{4pt}', r'\begin{tabular}{llcccc}', r'\toprule', r'Dataset & Setting & $\gamma=0$ & $0.5$ & $1$ & $2$ \\', r'\midrule']
for d, dn in DS:
    L.append(f'{dn} ({NS[(d, "calibration")]}) & GambitRCA-P & ' + ' & '.join(f(Gi.loc[(d, 'K', g, 0.0), 'A1']) for g in [0.0, 0.5, 1.0, 2.0]) + r' \\')
    if d != 'shapleyiq':
        for b in [0.0, 0.5, 1.0, 2.0]:
            L.append(f' & GambitRCA-$\\Delta$, $\\beta={f(b, 1) if b % 1 else int(b)}$ & ' + ' & '.join(f(Gi.loc[(d, 'M', g, b), 'A1']) for g in [0.0, 0.5, 1.0, 2.0]) + r' \\')
    if d != 'rcaeval': L.append(r'\midrule')
L += [r'\bottomrule', r'\end{tabular}', r'\end{table}']; (O / 'tab_gamma_beta.tex').write_text('\n'.join(L) + '\n')
Os = OF.groupby(['dataset', 'split', 'variant']).A1.agg(['mean', 'std', 'min', 'max']).reset_index(); Os.to_csv(O / 'offset_stats.csv', index=False); Oi = Os.set_index(['dataset', 'split', 'variant'])
L = [r'\begin{table}[t]', r'\centering', r'\caption{Sensitivity to the window offset (alignment of the 5-tick tumbling windows, offsets 0--4): mean $\pm$ standard deviation and [min, max] of A@1 over the five offsets ($\tau=50$\,ms). Offset 0 is the one reported in Table~\ref{tab:main}.}',
     r'\label{tab:offset}', r'\small', r'\setlength{\tabcolsep}{3pt}', r'\begin{tabular}{llcc}', r'\toprule', r'Dataset & Method & Calibration & Evaluation \\', r'\midrule']
for d, dn in DS:
    for i, (v, vn) in enumerate(MET):
        if d == 'shapleyiq' and v == 'M': continue
        c = [f"{f(Oi.loc[(d, sp, v), 'mean'])} $\\pm$ {f(Oi.loc[(d, sp, v), 'std'])} [{f(Oi.loc[(d, sp, v), 'min'])}, {f(Oi.loc[(d, sp, v), 'max'])}]" for sp in ['calibration', 'evaluation']]
        L.append(f"{dn if i == 0 else ''} & {vn} & " + ' & '.join(c) + r' \\')
L += [r'\bottomrule', r'\end{tabular}', r'\end{table}']; (O / 'tab_offset.tex').write_text('\n'.join(L) + '\n')
for p in ['S_ablation_main/tab_ablation_main.tex', 'S_ablation_main/tab_ablation_main_calibration.tex', 'P_window_KM/tab_window_KM.tex', 'Q_tau/tab_tau.tex', 'R_sens/tab_gamma_beta.tex', 'R_sens/tab_offset.tex']:
    print('=== results/' + p); print(Path('results', p).read_text())
