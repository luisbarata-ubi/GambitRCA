#!/usr/bin/env python3
"""Stage T (audit), analysis 3: table comparing every method on the RCAEval test cases with the incident traffic capped to the
same <= 2000 traces (results/T_audit/same_traces/run) against the uncapped runs of Table 3; paired bootstrap capped − uncapped.
Usage: t_same_traces_table.py DIR"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
D = Path(sys.argv[1]); R = Path('results'); MET = ['A@1', 'A@3', 'AvgR']; SEED, NB = 20261208, 1000
U = pd.read_csv(R / 'L_rcaeval/test_all_cases.csv'); MU = pd.read_csv(R / 'M_depth/M_rcaeval_test_cases.csv')
C_g = pd.read_csv(D / 'run/gambit_test_cases.csv'); C_m = pd.read_csv(D / 'run/M_rcaeval_test_cases.csv'); C_t = pd.read_csv(D / 'run/tracerca_test_cases.csv')
def s(df): return df.set_index('case')[MET]
pairs = {'GambitRCA-P': (s(U[U.method == 'GambitRCA']), s(C_g)), 'GambitRCA-Δ': (s(MU[MU.config == 'M (rule)']), s(C_m[C_m.config == 'M (rule)'])),
         'GambitRCA-P (rcaeval_m_test path)': (s(MU[MU.config == 'single K']), s(C_m[C_m.config == 'single K'])),
         'TraceRCA': (s(U[U.method == 'TraceRCA']), s(C_t)), 'ShapleyIQ': (s(U[U.method == 'ShapleyIQ']),) * 2, 'MicroRank': (s(U[U.method == 'MicroRank']),) * 2}
def ci(x, B): b = x[B].mean(1); return np.percentile(b, [2.5, 97.5])
L = ['| Method | Input (incident traffic) | A@1 [95% CI] | A@3 | AvgR | uncapped A@1 [95% CI] | A@3 | AvgR | capped − uncapped A@1 [95% CI] | cases changed |', '|---' * 10 + '|']; rows = []
IN = {'ShapleyIQ': 'same ≤2000 traces (unchanged run)', 'MicroRank': 'same ≤2000 traces (unchanged run)'}
for m, (u, c) in pairs.items():
    u = u.loc[c.index] if set(c.index) == set(u.index) else u; assert len(c) == 180 and set(c.index) == set(u.index), m; u = u.loc[c.index]
    B = np.random.default_rng(SEED).integers(0, len(c), (NB, len(c)))
    lo, hi = ci(c['A@1'].values, B); ulo, uhi = ci(u['A@1'].values, B); d = c['A@1'].values - u['A@1'].values; dlo, dhi = ci(d, B)
    r = dict(method=m, A1=c['A@1'].mean(), A1_lo=lo, A1_hi=hi, A3=c['A@3'].mean(), AvgR=c.AvgR.mean(), u_A1=u['A@1'].mean(), u_A1_lo=ulo, u_A1_hi=uhi,
             u_A3=u['A@3'].mean(), u_AvgR=u.AvgR.mean(), dA1=d.mean(), dA1_lo=dlo, dA1_hi=dhi, changed=int((np.abs(d) > 1e-12).sum())); rows.append(r)
    L.append(f"| {m} | {IN.get(m, 'same ≤2000 traces')} | {r['A1']:.2f} [{lo:.2f}, {hi:.2f}] | {r['A3']:.2f} | {r['AvgR']:.2f} | {r['u_A1']:.2f} [{ulo:.2f}, {uhi:.2f}] | {r['u_A3']:.2f} | {r['u_AvgR']:.2f} | {r['dA1']:+.2f} [{dlo:+.2f}, {dhi:+.2f}] | {r['changed']} |")
pd.DataFrame(rows).to_csv(D / 'same_traces_summary.csv', index=False); (D / 'same_traces.md').write_text('\n'.join(L) + '\n'); print('\n'.join(L))
# paired differences between methods, all on the same capped input
L = ['', '| Comparison (same capped input) | ΔA@1 [95% CI] | P(Δ>0) | ΔAvgR [95% CI] |', '|---|---|---|---|']; prow = []
cap = {m: c for m, (u, c) in pairs.items()}; idx = cap['ShapleyIQ'].index
for g in ['GambitRCA-P', 'GambitRCA-Δ']:
    for b in ['ShapleyIQ', 'TraceRCA', 'MicroRank']:
        B = np.random.default_rng(SEED).integers(0, len(idx), (NB, len(idx)))
        d = cap[g].loc[idx, 'A@1'].values - cap[b].loc[idx, 'A@1'].values; bd = d[B].mean(1); lo, hi = np.percentile(bd, [2.5, 97.5])
        e = cap[g].loc[idx, 'AvgR'].values - cap[b].loc[idx, 'AvgR'].values; elo, ehi = ci(e, B)
        prow.append(dict(gambit=g, baseline=b, dA1=d.mean(), lo=lo, hi=hi, p_pos=(bd > 0).mean(), dAvgR=e.mean(), dAvgR_lo=elo, dAvgR_hi=ehi))
        L.append(f'| {g} − {b} | {d.mean():+.2f} [{lo:+.2f}, {hi:+.2f}] | {(bd > 0).mean():.3f} | {e.mean():+.2f} [{elo:+.2f}, {ehi:+.2f}] |')
pd.DataFrame(prow).to_csv(D / 'same_traces_paired.csv', index=False)
with open(D / 'same_traces.md', 'a') as fh: fh.write('\n'.join(L) + '\n')
print('\n'.join(L))
