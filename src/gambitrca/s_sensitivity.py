#!/usr/bin/env python3
"""Stages S/P/Q-τ/R: extended ablation and sensitivity (window, τ, γ, β, offset) of GambitRCA-P (K) and GambitRCA-Δ (M),
under the main-table protocol (localization given the incident: alarm = complete windows intersecting the incident;
case result = mean over the windows intersecting the incident; failure/abstention = A@k 0, rank n+1).
Splits: TraceRCA calibration 16 / held-out 17; ShapleyIQ 143 / 148 (semi-synthetic series, 120 s normal block, seed 1);
RCAEval calibration 60 / test 180 (60 s tick). Nothing is chosen here: the sweeps only describe sensitivity.
Ablation variants (τ=50 ms, 5-tick window, offset 0; γ=β=0 unless stated):
  static  a_i(j)=max·count in the window | max  max latency only | count  slow-call count only
  chpos   max(a_i(j)−a_i(j−1),0)       | z  (max_i(j) − mean)/max(sd,1e-6) over ≤20 earlier normal windows (≥2)
  delta_orig  a_i(j)−a_i(j−1) (submitted Δ) | P_orig  α·unit(max(Δ,0))+(1−α)·unit(max((a−med)/max(MAD,1e-6),0)), α=0.5,
          history = last H=20 complete normal windows, ready with ≥10 (original code); P_orig_min2: same with ≥2
  K (γ=1), K_g0 | M (excl, Δ anchored before the onset, γ=1, β=1), M_noexcl, M_nodepth (β=0), M_g0 (γ=0)
Normal windows = complete and outside any incident of the series; an incomplete window resets the history (as in the original).
Stage T additions (--exps=alpha,alpha2,rq3; alpha2 = alpha sweep with the >= 2-window horizon; default --exps=main reproduces the experiments above): P_orig alpha sweep (alpha in {0, 0.25, 0.5, 0.75, 1})
and the RQ3 isolation set (delta_orig, delta_orig + gamma=1, static, static + gamma=1, K with gamma=0, K).
Usage: s_sensitivity.py OUT [tracerca shapleyiq rcaeval] [--exps=main|alpha,rq3]"""
import json, sys, time
from collections import deque, namedtuple
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import improvements as I
from pipeline import rank_metrics
from rcaeval_common import CONV
ARGS = [a for a in sys.argv[2:] if not a.startswith('--exps=')]; EXPS = next((a[7:].split(',') for a in sys.argv[2:] if a.startswith('--exps=')), ['main'])
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); DSS = ARGS or ['tracerca', 'shapleyiq', 'rcaeval']
ALPHAS = [0.0, 0.25, 0.5, 0.75, 1.0]
commit = I.git_commit(); F = json.loads((HERE / 'frozen/FROZEN_CONFIG_stage_I.json').read_text())
TAUS = [0.0, 20.0, 50.0, 100.0, 200.0]; GAMMAS = [0.0, 0.5, 1.0, 2.0]; BETAS = [0.0, 0.5, 1.0, 2.0]
WINS = {'tracerca': [1, 2, 3, 5, 7, 10, 20, 30], 'shapleyiq': [1, 2, 3, 5, 7, 10, 20, 30], 'rcaeval': [1, 2, 3, 5, 10]}
PREP = {'tracerca': 'results/R_prep/tracerca_excl_tau', 'shapleyiq': 'results/R_prep/shapleyiq_B120_seed1_tau'}
def unit(x):
    m = np.nanmax(x); return x / m if m > 0 else np.zeros_like(x)
def alarm_of(st, full, cases, w, t0):
    inc = np.zeros(len(st), bool)
    for c in cases: inc |= (st + w > c.start_tick - t0) & (st < c.end_tick - t0)
    return inc & full
def raw(S, cases, w, tau, off, which, has_excl):
    """dict variant -> (st, alarm, score)."""
    R = {}; st, cnt, a, full = S.windows(w, w, 'all', tau, off); al = alarm_of(st, full, cases, w, S.t0)
    if which == 'abl':
        mx = np.divide(a, cnt, out=np.zeros_like(a), where=cnt > 0); pos = {s: j for j, s in enumerate(st)}
        prev = np.array([pos.get(s - w, -1) for s in st]); hp = (prev >= 0) & full & np.where(prev >= 0, full[np.maximum(prev, 0)], False)
        d = np.where(hp[:, None], a - a[np.maximum(prev, 0)], np.nan)
        R['static'] = (st, al, np.where(full[:, None], a, np.nan)); R['max'] = (st, al, np.where(full[:, None], mx, np.nan))
        R['count'] = (st, al, np.where(full[:, None], cnt, np.nan)); R['chpos'] = (st, al, np.maximum(d, 0)); R['delta_orig'] = (st, al, d)
        Z = np.full(a.shape, np.nan); P10 = np.full(a.shape, np.nan); P2 = np.full(a.shape, np.nan)
        hz, ha = deque(maxlen=20), deque(maxlen=20); PA = {al_: np.full(a.shape, np.nan) for al_ in ALPHAS}; PA2 = {al_: np.full(a.shape, np.nan) for al_ in ALPHAS}
        for j in np.argsort(st, kind='stable'):
            if not full[j]: hz.clear(); ha.clear(); continue
            if len(hz) >= 2:
                h = np.vstack(hz); Z[j] = (mx[j] - h.mean(0)) / np.maximum(h.std(0), 1e-6)
            if hp[j] and len(ha) >= 2:
                h = np.vstack(ha); b = np.median(h, 0); mad = np.median(np.abs(h - b), 0)
                cn, ln = unit(np.maximum(d[j], 0)), unit(np.maximum((a[j] - b) / np.maximum(mad, 1e-6), 0)); rp = 0.5 * cn + 0.5 * ln
                P2[j] = rp
                for al_ in ALPHAS: PA2[al_][j] = al_ * cn + (1 - al_) * ln
                if len(ha) >= 10:
                    P10[j] = rp
                    for al_ in ALPHAS: PA[al_][j] = al_ * cn + (1 - al_) * ln
            if not al[j]: hz.append(mx[j].copy()); ha.append(a[j].copy())
        R['z'] = (st, al, Z); R['P_orig'] = (st, al, P10); R['P_orig_min2'] = (st, al, P2)
        for al_ in ALPHAS: R[f'P_orig_a{al_:g}'] = (st, al, PA[al_]); R[f'P_orig_min2_a{al_:g}'] = (st, al, PA2[al_])
    _, al2, sc, _, _ = I.run_variant(S, cases, w, tau, ('static', True, False, False), None, 0, 0, True, off); R['K'] = (st, al2, sc)
    if has_excl:
        _, al2, sc, _, _ = I.run_variant(S, cases, w, tau, ('delta', True, False, True), None, 0, 0, True, off); R['M'] = (st, al2, sc)
        if which == 'abl':
            _, al2, sc, _, _ = I.run_variant(S, cases, w, tau, ('delta', True, False, False), None, 0, 0, True, off); R['M_noexcl'] = (st, al2, sc)
    return R
def evalcase(st, al, score, w, c, t0, n, ri, kids, g, b, dn):
    js = np.where((st + w > c.start_tick - t0) & (st < c.end_tick - t0))[0]; out = []
    for j in js:
        if score is None or not al[j] or np.isnan(score[j]).any(): out.append((0., 0., n + 1., False)); continue
        sc = score[j].copy(); pp = np.maximum(score[j], 0)
        if g:
            for i, ch in kids.items():
                if ch: sc[i] = score[j][i] - g * pp[ch].max()
        if b: sc = np.where(sc > 0, sc * (1 + b * dn), sc / (1 + b * dn))
        ms = [rank_metrics(sc, i) if i is not None else [0., 0., 0., n + 1.] for i in ri]; m = np.mean(ms, 0); out.append((m[0], m[2], m[3], True))
    if not out: out = [(0., 0., n + 1., False)]
    o = np.array(out, float)
    return dict(A1=o[:, 0].mean(), A3=o[:, 1].mean(), AvgR=o[:, 2].mean(), A1_onset=o[0, 0], A1_sust=o[1:, 0].mean() if len(o) > 1 else np.nan,
                covered=bool(o[:, 3].any()), windows=len(o))
ABL = [('static', 'static', 0, 0), ('max', 'max', 0, 0), ('count', 'count', 0, 0), ('chpos', 'chpos', 0, 0), ('z', 'z', 0, 0),
       ('delta_orig', 'delta_orig', 0, 0), ('P_orig', 'P_orig', 0, 0), ('P_orig_min2', 'P_orig_min2', 0, 0), ('K_g0', 'K', 0, 0), ('K', 'K', 1, 0),
       ('M_noexcl', 'M_noexcl', 1, 1), ('M_nodepth', 'M', 1, 0), ('M_g0', 'M', 0, 1), ('M', 'M', 1, 1)]
rows = []
def run_series(ds, S, cases_all, cases_eval, n, idxf, kidsK, dnK, kidsM, dnM, has_excl):
    """cases_eval: list of (case, split). Runs every experiment for this series."""
    def emit(exp, R, var, src, g, b, w, tau, off, splits=None):
        if src not in R: return
        st, al, sc = R[src]; M_ = src.startswith('M')
        for c, sp in cases_eval:
            if splits and sp not in splits: continue
            r = evalcase(st, al, sc, w, c, S.t0, n, idxf(c), kidsM if M_ else kidsK, g, b, dnM if M_ else dnK)
            rows.append(dict(dataset=ds, split=sp, case=c.case_id, exp=exp, variant=var, w=w, tau=tau, off=off, gamma=g, beta=b, **r))
    R = raw(S, cases_all, 5, 50.0, 0, 'abl', has_excl)
    if 'alpha' in EXPS:   # Stage T: P_orig (Pv1) alpha sweep, H=20 normal windows, ready with >= 10, eps 1e-6, gamma 0
        for al_ in ALPHAS: emit('alpha', R, f'P_orig_a{al_:g}', f'P_orig_a{al_:g}', 0, 0, 5, 50.0, 0)
    if 'alpha2' in EXPS:  # same sweep, ranking once >= 2 normal windows are available (the P_orig_min2 horizon)
        for al_ in ALPHAS: emit('alpha2', R, f'P_orig_min2_a{al_:g}', f'P_orig_min2_a{al_:g}', 0, 0, 5, 50.0, 0)
    if 'rq3' in EXPS:     # Stage T: RQ3 isolation by phase
        for var, src, g in [('delta_orig', 'delta_orig', 0), ('delta_orig_g1', 'delta_orig', 1), ('static', 'static', 0),
                            ('static_g1', 'static', 1), ('K_g0', 'K', 0), ('K', 'K', 1)]: emit('rq3', R, var, src, g, 0, 5, 50.0, 0)
    if 'main' not in EXPS: return
    for var, src, g, b in ABL: emit('abl', R, var, src, g, b, 5, 50.0, 0)
    for g in GAMMAS: emit('gb', R, 'K', 'K', g, 0, 5, 50.0, 0, ['calibration'])
    for g in GAMMAS:
        for b in BETAS: emit('gb', R, 'M', 'M', g, b, 5, 50.0, 0, ['calibration'])
    for w in WINS[ds]:
        R = raw(S, cases_all, w, 50.0, 0, 'k', has_excl); emit('win', R, 'K', 'K', 1, 0, w, 50.0, 0); emit('win', R, 'M', 'M', 1, 1, w, 50.0, 0)
    for tau in TAUS:
        R = raw(S, cases_all, 5, tau, 0, 'k', has_excl); emit('tau', R, 'K', 'K', 1, 0, 5, tau, 0); emit('tau', R, 'M', 'M', 1, 1, 5, tau, 0)
    for off in range(5):
        R = raw(S, cases_all, 5, 50.0, off, 'k', has_excl); emit('off', R, 'K', 'K', 1, 0, 5, 50.0, off); emit('off', R, 'M', 'M', 1, 1, 5, 50.0, off)
from collections import deque as _dq
def bfs_depth(G, players, idx):
    tg = set(G.target); depth = {p: (0 if p not in tg else np.inf) for p in players}; q = _dq(p for p in players if depth[p] == 0)
    adj = G.groupby('source').target.apply(list).to_dict()
    while q:
        p = q.popleft()
        for x in adj.get(p, []):
            if x in depth and depth[x] > depth[p] + 1: depth[x] = depth[p] + 1; q.append(x)
    dv = np.zeros(len(players))
    for p in players: dv[idx[p]] = depth[p] if np.isfinite(depth[p]) else 0
    return dv / max(dv.max(), 1)
t0 = time.perf_counter()
for ds in [d for d in DSS if d != 'rcaeval']:
    spec = F['datasets'][ds]; D = I.Data(PREP[ds], spec['split'], True, spec['ticks_per_hour'])
    G = pd.read_csv(f'results/K_error_analysis/graph_{ds}.csv'); G = G[G.source != G.target]
    kids = {i: [D.idx[t] for t in G[G.source == p].target if t in D.idx] for p, i in D.idx.items()}; dn = bfs_depth(G, list(D.idx), D.idx)
    for s, S in D.S.items():
        ca = list(D.cases[D.cases.series == s].itertuples()); ce = [(c, c.split) for c in ca]
        run_series(ds, S, ca, ce, D.n, lambda c: [D.idx.get(r) for r in str(c.root).split('|')], kids, dn, kids, dn, ds == 'tracerca')
    print(ds, 'ok', f'{time.perf_counter() - t0:.0f}s', flush=True)
if 'rcaeval' in DSS:
    Case = namedtuple('Case', 'case_id series root start_tick end_tick split'); UNIT = 60
    T = pd.read_csv(CONV.parent / 'cases.csv')
    for k, c in enumerate(T.itertuples()):
        d0 = pd.read_pickle(CONV / f'{c.case}.pkl'); inj = c.inject_s * 1_000_000
        players = sorted(d0.service.unique()); idx = {p: i for i, p in enumerate(players)}
        tick = d0.start_us // (UNIT * 1_000_000); ticks = pd.DataFrame({'series': c.case, 'tick': np.arange(tick.min(), tick.max() + 1)})
        parts = []; KD = {}
        for excl in [False, True]:
            if excl:
                d = d0.drop_duplicates('span_id').reset_index(drop=True); kid = d.groupby('parent_id').dur_us.sum()
                lat = (d.dur_us - d.span_id.map(kid).fillna(0)).clip(lower=0) / 1000.0
            else: d = d0; lat = d.dur_us / 1000.0
            tk = d.start_us // (UNIT * 1_000_000)
            for tau in TAUS:
                sl = (lat > tau).to_numpy()
                parts.append(pd.DataFrame({'tick': tk[sl], 'service': d.service[sl], 'lat': lat[sl]}).groupby(['tick', 'service'])
                             .agg(calls=('lat', 'size'), lat_max=('lat', 'max')).reset_index().assign(series=c.case, tau=tau, selection='all_excl' if excl else 'all'))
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
        S = I.Series(pd.concat(parts), ticks, c.case, players)
        for sel in ['all', 'all_excl']:
            for tau in TAUS:
                if (sel, tau) not in S.data: S.data[(sel, tau)] = (np.zeros((S.T, len(players))), np.zeros((S.T, len(players))))  # no call above τ
        cc = Case(c.case, c.case, c.root, int(c.inject_s // UNIT), int(tick.max()) + 1, c.split)
        run_series('rcaeval', S, [cc], [(cc, c.split)], len(players), lambda x: [idx.get(x.root)], KD[False][0], np.zeros(len(players)), KD[True][0], KD[True][1], True)
        if k % 20 == 0: print('rcaeval', k, f'{time.perf_counter() - t0:.0f}s', flush=True)
    print('rcaeval ok', flush=True)
TAG = '_'.join(DSS) + ('' if EXPS == ['main'] else '_' + '_'.join(EXPS))
P = pd.DataFrame(rows); P.to_csv(OUT / f'cases_{TAG}.csv', index=False)
(OUT / f'meta_{TAG}.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, seconds=time.perf_counter() - t0, doc=__doc__), indent=2, ensure_ascii=False))
print('done', f'{time.perf_counter() - t0:.0f}s')
