#!/usr/bin/env python3
"""Stage Q: ablation and phase split on the evaluation cases (TraceRCA 17, ShapleyIQ 148, RCAEval 180), protocol of the
main table (localization given the incident; windows intersecting the incident; mean over windows). Nothing is chosen:
τ=50 ms, 5-tick window, frozen configurations K (FROZEN_CONFIG_K single) and M (FROZEN_CONFIG_M).
Variants:
  Δ orig.  : a_i(j) − a_i(j−1) (adjacent window), no accumulation, γ=0 (Algorithm 1 of the submitted paper)
  P orig.  : α·unit(max(Δ,0)) + (1−α)·unit(max((a−median)/(MAD+ε),0)), α=0.5, ε=1e-6, history = complete windows outside
             the incident in [s−H_ref, s) with ≥ min_ref ticks (TraceRCA 120/60 min, ShapleyIQ 60/20 s as in Stage I;
             RCAEval: all earlier history, ≥ 10 ticks); abstains without a reference or without positive evidence; γ=0
  static   : a_i(j) of the window itself, γ=0
  K γ=0, K (full)
  M no own latency, M no depth, M no penalty (γ=0), M (full); M does not apply to ShapleyIQ.
Phases: onset = 1st window intersecting the incident; sustained = the following ones (cases with a single window are left out).
Graph (penalty and depth): --graph all (the Stage K graph, as in the main table) or normal (results/Q_ablation).
Usage: q_ablation.py OUT [all|normal]"""
import json, sys
from collections import deque, namedtuple
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import improvements as I
from pipeline import rank_metrics
from rcaeval_common import CONV
OUT = Path(sys.argv[1]); GRAPH = sys.argv[2] if len(sys.argv) > 2 else 'all'; OUT.mkdir(parents=True, exist_ok=True); commit = I.git_commit()
F = json.loads((HERE / 'frozen/FROZEN_CONFIG_stage_I.json').read_text()); TAU, W, ALPHA, EPS = 50.0, 5, 0.5, 1e-6
VARS = ['Δ orig.', 'P orig.', 'static', 'K γ=0', 'K', 'M no own latency', 'M no depth', 'M γ=0', 'M']
def unit(x):
    m = np.max(x); return x / m if m > 0 else np.zeros_like(x)
def p_scores(st, a, full, alarm, href, min_ref):
    """Original P on every window (history = complete windows outside the incident)."""
    Wn, n = a.shape; pos = {s: j for j, s in enumerate(st)}; S = np.full((Wn, n), np.nan); hist = deque()
    for j in np.argsort(st, kind='stable'):
        s = st[j]
        while hist and hist[0][0] < s - href: hist.popleft()
        pj = pos.get(s - W, -1)
        if full[j] and pj >= 0 and full[pj] and len(hist) * W >= min_ref:
            h = np.vstack([v for _, v in hist]); b = np.median(h, 0); mad = np.median(np.abs(h - b), 0)
            L = np.maximum((a[j] - b) / (mad + EPS), 0); C = np.maximum(a[j] - a[pj], 0); rp = ALPHA * unit(C) + (1 - ALPHA) * unit(L)
            if rp.max() > 0: S[j] = rp
        if full[j] and not alarm[j]: hist.append((s, a[j].copy()))
    return S
def finish(score, alarm, js, kids, g, b, dn, ri):
    """Metrics per incident window: list of (A@1, A@3)."""
    out = []
    for j in js:
        if score is None or not alarm[j] or np.isnan(score[j]).any() or not ri: out.append((0., 0.)); continue
        sc = score[j].copy(); pos = np.maximum(score[j], 0)
        if g:
            for i, ch in kids.items():
                if ch: sc[i] = score[j][i] - g * pos[ch].max()
        if b: sc = np.where(sc > 0, sc * (1 + b * dn), sc / (1 + b * dn))
        m = np.mean([rank_metrics(sc, i) for i in ri], 0); out.append((m[0], m[2]))
    return out
def variant_scores(S_all, S_excl, cases_s, href, min_ref):
    """Returns dict variant -> (st, alarm, score, uses_excl, γ, β)."""
    R = {}
    st, al, sc, _, full = I.run_variant(S_all, cases_s, W, TAU, ('delta', False, False, False), None, 0, 0, True); R['Δ orig.'] = (st, al, sc, 0, 0)
    st, cnt, a, full = S_all.windows(W, W, 'all', TAU); R['P orig.'] = (st, al, p_scores(st, a, full, al, href, min_ref), 0, 0)
    st, al, sc, _, _ = I.run_variant(S_all, cases_s, W, TAU, ('static', False, False, False), None, 0, 0, True); R['static'] = (st, al, sc, 0, 0)
    st, al, sc, _, _ = I.run_variant(S_all, cases_s, W, TAU, ('static', True, False, False), None, 0, 0, True); R['K γ=0'] = (st, al, sc, 0, 0); R['K'] = (st, al, sc, 1, 0)
    if S_excl is not None:
        st, al, sc, _, _ = I.run_variant(S_all, cases_s, W, TAU, ('delta', True, False, False), None, 0, 0, True); R['M no own latency'] = (st, al, sc, 1, 1)
        st, al, sc, _, _ = I.run_variant(S_excl, cases_s, W, TAU, ('delta', True, False, False), None, 0, 0, True)
        R['M no depth'] = (st, al, sc, 1, 0); R['M γ=0'] = (st, al, sc, 0, 1); R['M'] = (st, al, sc, 1, 1)
    return R
rows = []
def record(ds, case, R, t0, cc, kids, dn, ri, kidsM=None, dnM=None):
    for v in VARS:
        if v not in R: rows.append(dict(dataset=ds, case=case, variant=v, applies=False)); continue
        st, al, sc, g, b = R[v]; M_ = v.startswith('M'); k = kidsM if (M_ and kidsM is not None) else kids; d_ = dnM if (M_ and dnM is not None) else dn
        js = np.where((st + W > cc.start_tick - t0) & (st < cc.end_tick - t0))[0]; m = finish(sc, al, js, k, g, b, d_, ri)
        if not m: m = [(0., 0.)]
        rows.append(dict(dataset=ds, case=case, variant=v, applies=True, A1=np.mean([x[0] for x in m]), A3=np.mean([x[1] for x in m]),
                         A1_onset=m[0][0], A1_sust=np.mean([x[0] for x in m[1:]]) if len(m) > 1 else np.nan, windows=len(m)))
from collections import deque as _dq
def bfs_depth(G, players, idx):
    depth = {p: (0 if p not in set(G.target) else np.inf) for p in players}; q = _dq(p for p in players if depth[p] == 0); adj = G.groupby('source').target.apply(list).to_dict()
    while q:
        p = q.popleft()
        for x in adj.get(p, []):
            if x in depth and depth[x] > depth[p] + 1: depth[x] = depth[p] + 1; q.append(x)
    dv = np.zeros(len(players))
    for p in players: dv[idx[p]] = depth[p] if np.isfinite(depth[p]) else 0
    return dv / max(dv.max(), 1)
for ds in ['tracerca', 'shapleyiq']:
    spec = F['datasets'][ds]; D = I.Data(spec['prep'], spec['split'], True, spec['ticks_per_hour'])
    gf = f'results/K_error_analysis/graph_{ds}.csv' if GRAPH == 'all' else f'results/Q_ablation/graph_normal_{ds}.csv'
    G = pd.read_csv(gf); G = G[G.source != G.target]; kids = {i: [D.idx[t] for t in G[G.source == p].target if t in D.idx] for p, i in D.idx.items()}
    dn = bfs_depth(G, list(D.idx), D.idx)
    for s, S in D.S.items():
        cs_all = list(D.cases[D.cases.series == s].itertuples()); cs = [c for c in cs_all if c.split == 'evaluation']
        if not cs: continue
        S_excl = S if (ds == 'tracerca' and ('all_excl', TAU) in S.data) else None
        if S_excl is not None:
            S_excl = I.Series.__new__(I.Series); S_excl.__dict__.update(S.__dict__); S_excl.data = {('all', TAU): S.data[('all_excl', TAU)]}
        R = variant_scores(S, S_excl, cs_all, spec['href'], spec['min_ref'])
        for cc in cs: record(ds, cc.case_id, R, S.t0, cc, kids, dn, [D.idx[r] for r in str(cc.root).split('|') if r in D.idx])
    print(ds, 'ok', flush=True)
Case = namedtuple('Case', 'case_id series root start_tick end_tick split'); UNIT = 60
T = pd.read_csv(CONV.parent / 'cases.csv'); T = T[T.split == 'test']
def ctx(d, inj, excl):
    if excl:
        d = d.drop_duplicates('span_id').reset_index(drop=True); kid = d.groupby('parent_id').dur_us.sum()
        lat = (d.dur_us - d.span_id.map(kid).fillna(0)).clip(lower=0) / 1000.0
    else: lat = d.dur_us / 1000.0
    return d, lat
for c in T.itertuples():
    d0 = pd.read_pickle(CONV / f'{c.case}.pkl'); inj = c.inject_s * 1_000_000
    players = sorted(d0.service.unique()); idx = {p: i for i, p in enumerate(players)}
    tick = d0.start_us // (UNIT * 1_000_000); ticks = pd.DataFrame({'series': c.case, 'tick': np.arange(tick.min(), tick.max() + 1)})
    SS = {}; KD = {}
    for excl in [False, True]:
        d, lat = ctx(d0, inj, excl); tk = d.start_us // (UNIT * 1_000_000); sl = lat > TAU
        tt = pd.DataFrame({'tick': tk[sl], 'service': d.service[sl], 'lat': lat[sl]}).groupby(['tick', 'service']).agg(calls=('lat', 'size'), lat_max=('lat', 'max')).reset_index().assign(series=c.case, tau=TAU, selection='all')
        SS[excl] = I.Series(tt, ticks, c.case, players)
        pre = d[d.trace_start_us < inj]; par = pre.drop_duplicates('span_id').set_index('span_id').service
        e = pre[pre.parent_id.isin(par.index)]; edges = set(zip(e.parent_id.map(par), e.service)) - {(a, a) for a in players}
        kd = {idx[p]: [idx[q] for (a, q) in edges if a == p] for p in players}
        pp = pre.drop_duplicates('span_id').set_index('span_id').parent_id; dep = pd.Series(np.where(pp.values == '', 0, -1), index=pp.index)
        for _ in range(30):
            m = dep.values < 0
            if not m.any(): break
            pd_ = pp[m].map(dep); ok = pd_.notna() & (pd_ >= 0); dep.loc[pd_[ok].index] = pd_[ok] + 1
            if not ok.any(): break
        sd = pre.drop_duplicates('span_id'); sd = sd.assign(dep=sd.span_id.map(dep)); med = sd[sd.dep >= 0].groupby('service').dep.median()
        dv = np.array([float(med.get(p, 0)) for p in players]); KD[excl] = (kd, dv / max(dv.max(), 1))
    cc = Case(c.case, c.case, c.root, int(c.inject_s // UNIT), int(tick.max()) + 1, 'test')
    R = variant_scores(SS[False], SS[True], [cc], 10 ** 9, 10)
    # M without own latency uses the inclusive series but the same graph/depth as M
    record('rcaeval', c.case, R, SS[False].t0, cc, KD[False][0], KD[False][1], [idx[c.root]] if c.root in idx else [], KD[True][0], KD[True][1])
print('rcaeval ok', flush=True)
P = pd.DataFrame(rows); P.to_csv(OUT / f'q_cases_{GRAPH}.csv', index=False)
rng = np.random.default_rng(20261208); out = []
for (ds, v), g in P[P.applies].groupby(['dataset', 'variant'], sort=False):
    r = dict(dataset=ds, variant=v, cases=len(g))
    for k in ['A1', 'A3', 'A1_onset', 'A1_sust']:
        x = g[k].dropna().to_numpy(); r[k] = x.mean(); r[k + '_n'] = len(x)
        B = rng.integers(0, len(x), (1000, len(x))); r[k + '_lo'], r[k + '_hi'] = np.percentile(x[B].mean(1), [2.5, 97.5])
    out.append(r)
Sm = pd.DataFrame(out); Sm.to_csv(OUT / f'q_summary_{GRAPH}.csv', index=False)
(OUT / f'q_meta_{GRAPH}.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, doc=__doc__), indent=2, ensure_ascii=False))
pd.set_option('display.width', 250); print(Sm[['dataset', 'variant', 'cases', 'A1', 'A3', 'A1_onset', 'A1_sust', 'A1_sust_n']].round(3).to_string())
