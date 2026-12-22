#!/usr/bin/env python3
"""Stage O: GambitRCA timings (single K configuration and rule M) on the three datasets, on the same evaluation cases.
Ingestion (reading data from disk) is separated from preparation (aggregating spans into counts/maxima per service and tick,
own latency, graph and depth) and from diagnosis (series + windows + scoring + penalty + sorting).
TraceRCA/ShapleyIQ: the aggregated series come from the preparation stage (results/prep); the diagnosis of a series is computed
once and split per window; time per case = cost per window × windows of the case + scoring of the case (measured).
RCAEval: each case is its own series; everything is measured case by case. Usage: o_gambit_timing.py OUT   (Stage T: env GAMBIT_DATASETS / GAMBIT_METHODS restrict the run, e.g. 'rcaeval' / 'GambitRCA M')"""
import json, os, sys, time, resource
from collections import namedtuple
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import improvements as I
from pipeline import rank_metrics
from rcaeval_common import CONV, metrics
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); commit = I.git_commit(); pc = time.perf_counter
F = json.loads((HERE / 'frozen/FROZEN_CONFIG_stage_I.json').read_text()); K = json.loads((HERE / 'frozen/FROZEN_CONFIG_K.json').read_text())
MC = json.loads((HERE / 'frozen/FROZEN_CONFIG_M.json').read_text())['configs']
rows = []; ingest = {}
DSEL = os.environ.get('GAMBIT_DATASETS', 'tracerca,shapleyiq,rcaeval').split(',')  # Stage T: one dataset / one method per process
MSEL = os.environ.get('GAMBIT_METHODS', 'GambitRCA K,GambitRCA M').split(',')
def score_case(score, alarm, js, kids, g, b, dn, ri, n):
    v = []
    for j in js:
        if not alarm[j] or np.isnan(score[j]).any(): v.append(0.); continue
        sc = score[j].copy(); pos = np.maximum(score[j], 0)
        if g:
            for i, ch in kids.items():
                if ch: sc[i] = score[j][i] - g * pos[ch].max()
        if b: sc = np.where(sc > 0, sc * (1 + b * dn), sc / (1 + b * dn))
        v.append(np.mean([rank_metrics(sc, i)[0] for i in ri]))
    return np.mean(v) if v else 0.
for ds in [x for x in ['tracerca', 'shapleyiq'] if x in DSEL]:
    spec = F['datasets'][ds]; t = pc(); D = I.Data(spec['prep'], spec['split'], True, spec['ticks_per_hour']); ingest[ds] = pc() - t
    t = pc(); G = pd.read_csv(f'results/K_error_analysis/graph_{ds}.csv'); G = G[G.source != G.target]
    kids = {i: [D.idx[x] for x in G[G.source == p].target if x in D.idx] for p, i in D.idx.items()}
    from collections import deque
    depth = {p: (0 if p not in set(G.target) else np.inf) for p in D.idx}; q = deque(p for p in D.idx if depth[p] == 0); adj = G.groupby('source').target.apply(list).to_dict()
    while q:
        p = q.popleft()
        for x in adj.get(p, []):
            if x in depth and depth[x] > depth[p] + 1: depth[x] = depth[p] + 1; q.append(x)
    dv = np.array([depth[p] if np.isfinite(depth[p]) else 0 for p in sorted(D.idx, key=D.idx.get)]); dn = dv / max(dv.max(), 1); t_graph = pc() - t
    for cname, c in [x for x in [('GambitRCA K', dict(K['configs']['single'][ds], beta=0.0)), ('GambitRCA M', MC[ds])] if x[0] in MSEL]:
        for s, S in D.S.items():
            cs = D.cases[(D.cases.series == s) & (D.cases.split == 'evaluation')]
            if not len(cs): continue
            w = c['window']; t = pc()
            st, alarm, score, det, full = I.run_variant(S, list(D.cases[D.cases.series == s].itertuples()), w, c['tau'], (c['loc'], c['acc'], c['slide'], c['excl']), None, spec['href'], spec['min_ref'], True)
            t_series = pc() - t; per_win = t_series / max(len(st), 1)
            for cc in cs.itertuples():
                js = np.where((st + w > cc.start_tick - S.t0) & (st < cc.end_tick - S.t0))[0]; ri = [D.idx[r] for r in str(cc.root).split('|') if r in D.idx]
                t = pc(); a1 = score_case(score, alarm, js, kids, c['gamma'], c['beta'], dn, ri, D.n); t_sc = pc() - t
                rows.append(dict(dataset=ds, method=cname, case=cc.case_id, windows=len(js), n_services=D.n, sec_prep=t_graph / len(cs),
                                 sec_diag=per_win * len(js) + t_sc, series_windows=len(st), sec_series=t_series, A1=a1))
Case = namedtuple('Case', 'case_id series root start_tick end_tick split')
T = pd.read_csv(CONV.parent / 'cases.csv'); T = T[(T.split == 'test') & ('rcaeval' in DSEL)]; UNIT, TAU, W = 60, 50.0, 5
for c in T.itertuples():
    t = pc(); d = pd.read_pickle(CONV / f'{c.case}.pkl'); t_ing = pc() - t; inj = c.inject_s * 1_000_000; nsp = len(d)
    for cname in [x for x in ['GambitRCA K', 'GambitRCA M'] if x in MSEL]:
        M_ = cname.endswith('M'); cfg = MC['rcaeval'] if M_ else dict(K['configs']['single']['tracerca'], beta=0.0)
        t = pc(); x = d.drop_duplicates('span_id') if M_ else d
        if M_:
            kid = x.groupby('parent_id').dur_us.sum(); lat = (x.dur_us - x.span_id.map(kid).fillna(0)).clip(lower=0) / 1000.0
        else: lat = x.dur_us / 1000.0
        players = sorted(x.service.unique()); idx = {p: i for i, p in enumerate(players)}
        pre = x[x.trace_start_us < inj]; par = pre.drop_duplicates('span_id').set_index('span_id').service
        e = pre[pre.parent_id.isin(par.index)]; edges = set(zip(e.parent_id.map(par), e.service)) - {(a, a) for a in players}
        kids = {idx[p]: [idx[q] for (a, q) in edges if a == p] for p in players}; dn = np.zeros(len(players))
        if M_:
            pp = pre.drop_duplicates('span_id').set_index('span_id').parent_id; dep = pd.Series(np.where(pp.values == '', 0, -1), index=pp.index)
            for _ in range(30):
                m = dep.values < 0
                if not m.any(): break
                pd_ = pp[m].map(dep); ok = pd_.notna() & (pd_ >= 0); dep.loc[pd_[ok].index] = pd_[ok] + 1
                if not ok.any(): break
            sd = pre.drop_duplicates('span_id'); sd = sd.assign(dep=sd.span_id.map(dep)); med = sd[sd.dep >= 0].groupby('service').dep.median()
            dv = np.array([float(med.get(p, 0)) for p in players]); dn = dv / max(dv.max(), 1)
        tick = x.start_us // (UNIT * 1_000_000); sl = lat > TAU
        tt = pd.DataFrame({'tick': tick[sl], 'service': x.service[sl], 'lat': lat[sl]}).groupby(['tick', 'service']).agg(calls=('lat', 'size'), lat_max=('lat', 'max')).reset_index().assign(series=c.case, tau=TAU, selection='all')
        ticks = pd.DataFrame({'series': c.case, 'tick': np.arange(tick.min(), tick.max() + 1)}); t_prep = pc() - t
        t = pc(); S = I.Series(tt, ticks, c.case, players); cc = Case(c.case, c.case, c.root, int(c.inject_s // UNIT), int(tick.max()) + 1, 'test')
        st, alarm, score, det, full = I.run_variant(S, [cc], W, TAU, (cfg['loc'], True, False, False), None, 0, 0, True)
        js = np.where((st + W > cc.start_tick - S.t0) & (st < cc.end_tick - S.t0))[0]
        a1 = score_case(score, alarm, js, kids, cfg['gamma'], cfg['beta'], dn, [idx[c.root]] if c.root in idx else [], len(players)) if c.root in idx else 0.
        rows.append(dict(dataset='rcaeval', method=cname, case=c.case, windows=len(js), n_services=len(players), n_spans=nsp, sec_ingest=t_ing,
                         sec_prep=t_prep, sec_diag=pc() - t, series_windows=len(st), A1=a1))
R = pd.DataFrame(rows); R.to_csv(OUT / 'gambit_timing_cases.csv', index=False)
(OUT / 'gambit_timing_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, ingest_seconds=ingest,
    peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, doc=__doc__), indent=2, ensure_ascii=False))
print(R.groupby(['dataset', 'method']).agg(cases=('case', 'size'), A1=('A1', 'mean'), prep_med=('sec_prep', 'median'), diag_med=('sec_diag', 'median'),
      diag_p95=('sec_diag', lambda s: s.quantile(.95)), diag_tot=('sec_diag', 'sum')).to_string())
