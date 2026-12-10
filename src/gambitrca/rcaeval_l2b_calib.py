#!/usr/bin/env python3
"""Stage L2b (depth = median depth of the service's spans in the traces; post-hoc analysis, ONLY on the 60 RCAEval calibration cases; the 180 test cases are not used):
fixes for the dominant entry service, evaluated with leave-one-out (LOO).
  pre : pre-fault reference — loc=delta with acc=True (a_i now − a_i in the window before the incident onset)
        instead of accumulated static;
  excl: own latency of the span = duration − sum of the durations of its direct children (minimum 0);
  gam : caller penalty by the child (γ ∈ {0, 1}), as in Stage K;
  dep : depth weight d_i (shortest distance from the entry in the pre-fault graph, normalised by max d):
        s' = s·(1+β·d) if s>0, s/(1+β·d) if s≤0, β ∈ {0, 0.5, 1, 2}.
Fixed: 60 s tick (chosen in Stage L), window 5, τ=50 ms. Metric: mean A@1 over the incident windows.
LOO: in each case, configuration chosen on the other 59 (ties: grid order, the frozen one first)."""
import itertools, json, sys
from collections import namedtuple, deque
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import improvements as I
from rcaeval_common import CONV, metrics, COLS
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); commit = I.git_commit()
UNIT, W, TAU = 60, 5, 50.0
Case = namedtuple('Case', 'case_id series root start_tick end_tick split')
T = pd.read_csv(CONV.parent / 'cases.csv'); T = T[T.split == 'calibration']
GRID = list(itertools.product(['static', 'delta'], [False, True], [0.0, 1.0], [0.0, 0.5, 1.0, 2.0]))  # (loc, excl, gam, beta); acc=True always
res = {g: [] for g in GRID}; info = []
for c in T.itertuples():
    d = pd.read_pickle(CONV / f'{c.case}.pkl'); inj = c.inject_s * 1_000_000
    d = d.drop_duplicates('span_id').reset_index(drop=True)
    kid = d.groupby('parent_id').dur_us.sum(); d['excl_us'] = (d.dur_us - d.span_id.map(kid).fillna(0)).clip(lower=0)
    players = sorted(d.service.unique()); idx = {p: i for i, p in enumerate(players)}
    pre = d[d.trace_start_us < inj]; par = pre.set_index('span_id').service
    e = pre[pre.parent_id.isin(par.index)]; edges = set(zip(e.parent_id.map(par), e.service)) - {(a, a) for a in players}
    kids = {idx[p]: [idx[q] for (a, q) in edges if a == p] for p in players}
    entry = set(pre[pre.parent_id == ''].service)
    # depth of each span in its trace (0 = trace root), pre-fault traffic only; service depth = median
    pp = pre.drop_duplicates('span_id').set_index('span_id').parent_id; dep = pd.Series(np.where(pp.values == '', 0, -1), index=pp.index)
    for _ in range(30):
        m = dep.values < 0
        if not m.any(): break
        pd_ = pp[m].map(dep); ok = pd_.notna() & (pd_ >= 0); dep.loc[pd_[ok].index] = pd_[ok] + 1
        if not ok.any(): break
    sd = pre.drop_duplicates('span_id').assign(dep=pre.drop_duplicates('span_id').span_id.map(dep))
    med = sd[sd.dep >= 0].groupby('service').dep.median(); depth = {p: float(med.get(p, 0)) for p in players}
    dv = np.array([depth[p] if np.isfinite(depth[p]) else 0 for p in players], float); dn = dv / max(dv.max(), 1)
    d['tick'] = d.start_us // (UNIT * 1_000_000)
    ticks = pd.DataFrame({'series': c.case, 'tick': np.arange(d.tick.min(), d.tick.max() + 1)})
    S = {}
    for excl in [False, True]:
        lat = (d.excl_us if excl else d.dur_us) / 1000.0
        slow = d.assign(lat=lat)[lat > TAU]
        tt = slow.groupby(['tick', 'service']).agg(calls=('lat', 'size'), lat_max=('lat', 'max')).reset_index().assign(series=c.case, tau=TAU, selection='all')
        S[excl] = I.Series(tt, ticks, c.case, players)
    cc = Case(c.case, c.case, c.root, int(c.inject_s // UNIT), int(d.tick.max()) + 1, 'calibration')
    for loc in ['static', 'delta']:
        for excl in [False, True]:
            st, alarm, score, det, full = I.run_variant(S[excl], [cc], W, TAU, (loc, True, False, False), None, 0, 0, True)
            js = np.where((st + W > cc.start_tick - S[excl].t0) & (st < cc.end_tick - S[excl].t0))[0]
            for gam in [0.0, 1.0]:
                for beta in [0.0, 0.5, 1.0, 2.0]:
                    v = []
                    for j in js:
                        if not alarm[j] or np.isnan(score[j]).any(): v.append(0.0); continue
                        sc = score[j].copy(); pos = np.maximum(score[j], 0)
                        if gam:
                            for i, ch in kids.items():
                                if ch: sc[i] = score[j][i] - gam * pos[ch].max()
                        if beta: sc = np.where(sc > 0, sc * (1 + beta * dn), sc / (1 + beta * dn))
                        v.append(metrics(sc, players, c.root)[0])
                    res[(loc, excl, gam, beta)].append(np.mean(v) if v else 0.0)
    info.append(dict(case=c.case, system=c.system, fault=c.fault, root=c.root, root_depth=depth.get(c.root), max_depth=dv.max(), entry=','.join(sorted(entry))))
    print(c.case, flush=True)
M = pd.DataFrame({str(k): v for k, v in res.items()}, index=T.case.values); M.to_csv(OUT / 'l2_calib_matrix.csv')
pd.DataFrame(info).to_csv(OUT / 'l2_calib_cases.csv', index=False)
frozen = ('static', False, 1.0, 0.0)
fams = {'frozen (single K)': lambda k: k == frozen,
        '+ pre-fault reference': lambda k: k[1] == frozen[1] and k[2] == frozen[2] and k[3] == 0,
        '+ own latency': lambda k: k[0] == frozen[0] and k[2] == frozen[2] and k[3] == 0,
        '+ depth': lambda k: k[:3] == frozen[:3],
        'pre-fault + own latency': lambda k: k[2] == frozen[2] and k[3] == 0,
        'pre-fault + own latency + depth': lambda k: k[2] == frozen[2],
        'everything (free γ)': lambda k: True}
sysv = pd.Series([i['system'] for i in info], index=T.case.values); rows = []
rng = np.random.default_rng(20261208)
for name, f in fams.items():
    ks = [frozen] + [k for k in GRID if f(k) and k != frozen]; X = np.vstack([res[k] for k in ks]); n = X.shape[1]
    loo = np.array([X[int(np.argmax((X.sum(1) - X[:, i]) / (n - 1))), i] for i in range(n)])
    dlt = loo - X[0]; B = rng.integers(0, n, (2000, n)); lo, hi = np.percentile(dlt[B].mean(1), [2.5, 97.5])
    best = ks[int(np.argmax(X.mean(1)))]
    rows.append(dict(family=name, n_configs=len(ks), A1_LOO=loo.mean(), A1_LOO_OB=loo[(sysv == 'OB').values].mean(), A1_LOO_TT=loo[(sysv == 'TT').values].mean(),
                     gain=dlt.mean(), gain_lo=lo, gain_hi=hi, best_insample=str(best), best_insample_A1=X.mean(1).max()))
R = pd.DataFrame(rows); R.to_csv(OUT / 'l2_calib_loo.csv', index=False)
(OUT / 'l2_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, doc=__doc__), indent=2, ensure_ascii=False))
pd.set_option('display.width', 250); print(R.round(3).to_string())
I_ = pd.DataFrame(info); print(I_.groupby('system')[['root_depth', 'max_depth']].mean()); print(I_.entry.value_counts().head())
