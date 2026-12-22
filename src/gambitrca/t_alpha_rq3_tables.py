#!/usr/bin/env python3
"""Stage T (audit), analysis 2: tables for the P0 alpha sweep and the RQ3 isolation by phase, from
<DIR>/cases_<ds>_alpha_rq3.csv (s_sensitivity.py --exps=alpha,rq3). Same metric definitions as Table 10 (onset = first window
intersecting the incident; sustained = mean A@1 over the following windows; cases with a single incident window excluded from
the sustained column). 95% CIs: bootstrap over cases, 1000 resamples, seed 20261208; paired differences resample cases jointly.
Usage: t_alpha_rq3_tables.py DIR"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
D = Path(sys.argv[1]); SEED, NB = 20261208, 1000
P = pd.concat([pd.read_csv(D / f'cases_{d}_alpha_rq3.csv') for d in ['tracerca', 'shapleyiq', 'rcaeval']]
              + [pd.read_csv(p) for p in sorted(D.glob('cases_*_alpha2.csv'))], ignore_index=True)
P['split'] = P.split.replace({'test': 'evaluation'})
def ci(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if not len(x): return np.nan, np.nan, np.nan, 0
    b = x[np.random.default_rng(SEED).integers(0, len(x), (NB, len(x)))].mean(1); lo, hi = np.percentile(b, [2.5, 97.5]); return x.mean(), lo, hi, len(x)
def f(x): return '--' if pd.isna(x) else f'{x:.2f}'
def fc(t): return '--' if not t[3] else f'{f(t[0])} [{f(t[1])}, {f(t[2])}]'
SH = {'K_g0': 'P (γ=0)', 'static': 'static (γ=0)', 'delta_orig': 'Î0 (γ=0)', 'K': 'P (γ=1)', 'static_g1': 'static + penalty (γ=1)'}
DS = ['tracerca', 'shapleyiq', 'rcaeval']; rows = []; L = []
# (a) alpha sweep (alpha: Table 5 horizon, ranking once >= 10 normal windows; alpha2: once >= 2, the horizon behind Table 10's RCAEval row)
for EXP, HZ in [('alpha', 'ranking only once >= 10 are available (Table 5 horizon)'), ('alpha2', 'ranking once >= 2 are available (additional)')]:
    A = P[P.exp == EXP]
    if not len(A): continue
    L += ['' if L else '', f"## (a{'' if EXP == 'alpha' else '2'}) GambitRCA-P0 (P_orig) alpha sweep — reference horizon H = 20 normal windows, {HZ}, eps = 1e-6, gamma = 0, tau = 50 ms, 5-tick windows, offset 0", '',
          '| Dataset | Split | alpha | N | A@1 [95% CI] | A@3 | AvgR | Coverage | Onset A@1 | Sust. A@1 (N_s) |', '|---|---|---|---|---|---|---|---|---|---|']
    for d in DS:
        for sp in ['calibration', 'evaluation']:
            for v in sorted(A.variant.unique(), key=lambda s: float(s.split('_a')[1])):
                g = A[(A.dataset == d) & (A.split == sp) & (A.variant == v)]; a1 = ci(g.A1); su = ci(g.A1_sust)
                r = dict(part=EXP, dataset=d, split=sp, alpha=float(v.split('_a')[1]), cases=len(g), A1=a1[0], A1_lo=a1[1], A1_hi=a1[2], A3=g.A3.mean(), AvgR=g.AvgR.mean(),
                         coverage=g.covered.mean(), A1_onset=g.A1_onset.mean(), A1_sust=su[0], A1_sust_lo=su[1], A1_sust_hi=su[2], N_s=su[3]); rows.append(r)
                L.append(f"| {d} | {sp} | {r['alpha']:g} | {len(g)} | {fc(a1)} | {f(r['A3'])} | {f(r['AvgR'])} | {f(r['coverage'])} | {f(r['A1_onset'])} | {f(su[0])} ({su[3]}) |")
# (b) RQ3 isolation, held-out
Q = P[(P.exp == 'rq3') & (P.split == 'evaluation')]
NAME = {'delta_orig': 'Î0 (window-to-window Δ, γ=0)', 'delta_orig_g1': 'Î0 + caller penalty (γ=1)', 'static': 'static per-window a (γ=0)',
        'static_g1': 'static + caller penalty (γ=1)', 'K_g0': 'P with γ=0 (persistence only)', 'K': 'P (persistence + penalty, γ=1)'}
L += ['', '## (b) RQ3 isolation by phase — held-out / test cases, A@1 [95% CI]', '', '| Variant | ' + ' | '.join(f'{d} onset | {d} sust.' for d in DS) + ' |', '|---' * 7 + '|']
for v, vn in NAME.items():
    cells = []
    for d in DS:
        g = Q[(Q.dataset == d) & (Q.variant == v)]; o = ci(g.A1_onset); s = ci(g.A1_sust); cells += [fc(o), fc(s)]
        rows.append(dict(part='rq3', dataset=d, variant=v, cases=len(g), A1=g.A1.mean(), A1_onset=o[0], A1_onset_lo=o[1], A1_onset_hi=o[2], A1_sust=s[0], A1_sust_lo=s[1], A1_sust_hi=s[2], N_s=s[3], coverage=g.covered.mean()))
    L.append(f'| {vn} | ' + ' | '.join(cells) + ' |')
L.append('| N / N_s | ' + ' | '.join(f"{len(Q[(Q.dataset == d) & (Q.variant == 'K')])} | {Q[(Q.dataset == d) & (Q.variant == 'K')].A1_sust.notna().sum()}" for d in DS) + ' |')
L += ['', '### Paired bootstrap of sustained-phase A@1 differences (held-out; cases with a sustained phase; resampling cases jointly)', '',
      '| Dataset | Difference | N_s | mean diff [95% CI] | P(diff > 0) | wins/losses |', '|---|---|---|---|---|---|']
for d in DS:
    W = Q[Q.dataset == d].pivot(index='case', columns='variant', values='A1_sust')
    for a, b in [('K_g0', 'static'), ('K_g0', 'delta_orig'), ('K', 'static_g1')]:
        x = (W[a] - W[b]).dropna().values; B = x[np.random.default_rng(SEED).integers(0, len(x), (NB, len(x)))].mean(1); lo, hi = np.percentile(B, [2.5, 97.5])
        rows.append(dict(part='rq3_paired', dataset=d, variant=f'{a} - {b}', N_s=len(x), diff=x.mean(), diff_lo=lo, diff_hi=hi, p_pos=(B > 0).mean(), wins=int((x > 0).sum()), losses=int((x < 0).sum())))
        L.append(f"| {d} | {SH[a]} − {SH[b]} | {len(x)} | {f(x.mean())} [{f(lo)}, {f(hi)}] | {(B > 0).mean():.3f} | {int((x > 0).sum())}/{int((x < 0).sum())} |")
pd.DataFrame(rows).to_csv(D / 'alpha_rq3_summary.csv', index=False); (D / 'alpha_rq3.md').write_text('\n'.join(L) + '\n'); print('\n'.join(L))
