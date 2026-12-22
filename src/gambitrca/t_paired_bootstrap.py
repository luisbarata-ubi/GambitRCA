#!/usr/bin/env python3
"""Stage T (audit), analysis 1: paired bootstrap and confidence intervals. Nothing is re-run; only existing per-case results are read.
(a) Main table: for each dataset, paired bootstrap of the difference (GambitRCA − baseline) in A@1, A@3 and AvgR, resampling
    cases jointly (1000 resamples, seed 20261208, percentile 95% CI); also the share of resamples with difference > 0.
    GambitRCA-P = frozen single K; GambitRCA-Δ = rule M (TraceRCA and RCAEval; on ShapleyIQ the rule gives K).
    Sources: results/M_depth/M_evaluation_cases.csv, results/M_depth/M_rcaeval_test_cases.csv, results/L_rcaeval/test_all_cases.csv,
    results/F_baselines/<ds>/cases_{ShapleyIQ,MicroRank}.csv, results/F_baselines/tracerca_method_<ds>/cases_TraceRCA.csv.
(b) Sensitivity tables (window, τ, γ/β, offset): 95% bootstrap CI of A@1, A@3 and AvgR per configuration from results/S_sens/cases_*.csv.
Usage: t_paired_bootstrap.py OUT"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path('results'); OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
SEED, NB = 20261208, 1000
commit = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
MET = ['A@1', 'A@3', 'AvgR']

def load():
    """dict dataset -> DataFrame indexed by case with columns (method, metric)."""
    out = {}
    M = pd.read_csv(R / 'M_depth/M_evaluation_cases.csv', dtype={'case_id': str})
    for ds in ['tracerca', 'shapleyiq']:
        parts = {}
        for cfg, lab in [('single K', 'GambitRCA-P'), ('M (rule)', 'GambitRCA-Δ')]:
            parts[lab] = M[(M.dataset == ds) & (M.config == cfg)].set_index('case_id')[MET]
        for m in ['ShapleyIQ', 'MicroRank']:
            parts[m] = pd.read_csv(R / f'F_baselines/{ds}/cases_{m}.csv', dtype={'case_id': str}).set_index('case_id')[MET]
        parts['TraceRCA'] = pd.read_csv(R / f'F_baselines/tracerca_method_{ds}/cases_TraceRCA.csv', dtype={'case_id': str}).set_index('case_id')[MET]
        out[ds] = pd.concat(parts, axis=1)
    T = pd.read_csv(R / 'L_rcaeval/test_all_cases.csv').set_index('case'); MR = pd.read_csv(R / 'M_depth/M_rcaeval_test_cases.csv').set_index('case')
    parts = {'GambitRCA-P': T[T.method == 'GambitRCA'][MET], 'GambitRCA-Δ': MR[MR.config == 'M (rule)'][MET]}
    for m in ['ShapleyIQ', 'TraceRCA', 'MicroRank']: parts[m] = T[T.method == m][MET]
    out['rcaeval'] = pd.concat(parts, axis=1)
    for ds, D in out.items():
        assert not D.isna().any().any(), ds
    return out

def boot_idx(n):
    return np.random.default_rng(SEED).integers(0, n, (NB, n))

rows = []; means = []
for ds, D in load().items():
    B = boot_idx(len(D))
    for m in D.columns.levels[0]:
        r = dict(dataset=ds, method=m, cases=len(D))
        for k in MET:
            x = D[(m, k)].values; bm = x[B].mean(1); lo, hi = np.percentile(bm, [2.5, 97.5])
            r.update({k: x.mean(), f'{k}_lo': lo, f'{k}_hi': hi})
        means.append(r)
    for g in ['GambitRCA-P', 'GambitRCA-Δ']:
        if ds == 'shapleyiq' and g == 'GambitRCA-Δ': continue   # identical to K by rule
        for b in ['ShapleyIQ', 'TraceRCA', 'MicroRank'] + (['GambitRCA-P'] if g == 'GambitRCA-Δ' else []):
            r = dict(dataset=ds, gambit=g, baseline=b, cases=len(D))
            for k in MET:
                d = D[(g, k)].values - D[(b, k)].values; bd = d[B].mean(1); lo, hi = np.percentile(bd, [2.5, 97.5])
                r.update({f'd{k}': d.mean(), f'd{k}_lo': lo, f'd{k}_hi': hi, f'P(d{k}>0)': (bd > 0).mean(),
                          f'{k}_wins': int((d > 0).sum()), f'{k}_losses': int((d < 0).sum())})
            rows.append(r)
P = pd.DataFrame(rows); P.to_csv(OUT / 'paired_main.csv', index=False)
Mn = pd.DataFrame(means); Mn.to_csv(OUT / 'main_means_check.csv', index=False)

# (b) sensitivity CIs
S = pd.concat([pd.read_csv(R / f'S_sens/cases_{d}.csv') for d in ['tracerca', 'shapleyiq', 'rcaeval']], ignore_index=True)
KEYS = {'win': ['w'], 'tau': ['tau'], 'gb': ['gamma', 'beta'], 'off': ['off']}
srows = []
for exp, keys in KEYS.items():
    for key, g in S[S.exp == exp].groupby(['dataset', 'split', 'variant'] + keys):
        r = dict(zip(['dataset', 'split', 'variant'] + keys, key), exp=exp, cases=len(g), coverage=g.covered.mean())
        Bi = boot_idx(len(g))
        for k, c in [('A@1', 'A1'), ('A@3', 'A3'), ('AvgR', 'AvgR')]:
            x = g[c].values; bm = x[Bi].mean(1); lo, hi = np.percentile(bm, [2.5, 97.5]); r.update({k: x.mean(), f'{k}_lo': lo, f'{k}_hi': hi})
        srows.append(r)
SC = pd.DataFrame(srows); SC.to_csv(OUT / 'sensitivity_ci.csv', index=False)
(OUT / 'meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, n_boot=NB, seed=SEED, doc=__doc__), indent=2, ensure_ascii=False))

def f(x, d=2): return f'{x:.{d}f}'
L = ['## (a) Paired bootstrap, GambitRCA − baseline (held-out / test cases)', '',
     '| Dataset | GambitRCA | Baseline | N | ΔA@1 [95% CI] | P(ΔA@1>0) | ΔA@3 [95% CI] | P(ΔA@3>0) | ΔAvgR [95% CI] (neg. = better) | P(ΔAvgR>0) | A@1 wins/losses |', '|---|---|---|---|---|---|---|---|---|---|---|']
for r in rows:
    L.append(f"| {r['dataset']} | {r['gambit']} | {r['baseline']} | {r['cases']} | {f(r['dA@1'])} [{f(r['dA@1_lo'])}, {f(r['dA@1_hi'])}] | {f(r['P(dA@1>0)'], 3)} | "
             f"{f(r['dA@3'])} [{f(r['dA@3_lo'])}, {f(r['dA@3_hi'])}] | {f(r['P(dA@3>0)'], 3)} | {f(r['dAvgR'])} [{f(r['dAvgR_lo'])}, {f(r['dAvgR_hi'])}] | {f(r['P(dAvgR>0)'], 3)} | {r['A@1_wins']}/{r['A@1_losses']} |")
L += ['', '## Check: means recomputed from the per-case files (should match Table 3)', '', '| Dataset | Method | N | A@1 [95% CI] | A@3 | AvgR |', '|---|---|---|---|---|---|']
for r in means:
    L.append(f"| {r['dataset']} | {r['method']} | {r['cases']} | {f(r['A@1'])} [{f(r['A@1_lo'])}, {f(r['A@1_hi'])}] | {f(r['A@3'])} | {f(r['AvgR'])} |")
(OUT / 'paired_main.md').write_text('\n'.join(L) + '\n'); print('\n'.join(L))

# markdown of the sensitivity CIs (A@1 [95% CI]; K = GambitRCA-P, M = GambitRCA-Δ)
L = ['## (b) Sensitivity tables with 95% bootstrap CIs of A@1', '']
for exp, keys in KEYS.items():
    g = SC[(SC.exp == exp) & SC.variant.isin(['K', 'M'])]
    L += [f'### {exp} ({", ".join(keys)})', '', '| Dataset | Method | Split | ' + ' | '.join(keys) + ' | N | A@1 [95% CI] | A@3 | AvgR | Coverage |', '|---' * (8 + len(keys)) + '|']
    for _, r in g.sort_values(['dataset', 'variant', 'split'] + keys).iterrows():
        L.append(f"| {r.dataset} | {'GambitRCA-P' if r.variant == 'K' else 'GambitRCA-Δ'} | {r.split} | " + ' | '.join(f'{r[k]:g}' for k in keys) +
                 f" | {r.cases} | {f(r['A@1'])} [{f(r['A@1_lo'])}, {f(r['A@1_hi'])}] | {f(r['A@3'])} | {f(r['AvgR'])} | {f(r.coverage)} |")
    L.append('')
(OUT / 'sensitivity_ci.md').write_text('\n'.join(L) + '\n')
