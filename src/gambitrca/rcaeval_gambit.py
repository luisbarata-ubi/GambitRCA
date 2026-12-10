#!/usr/bin/env python3
"""Stage L: GambitRCA (frozen single K configuration) on RCAEval, following frozen/PROTOCOL_L_RCAEval.md.
Usage: rcaeval_gambit.py calibrate OUT  |  rcaeval_gambit.py test OUT UNIT_S"""
import json, sys, time
from collections import namedtuple
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import improvements as I
from rcaeval_common import CONV, metrics, summarize, COLS
K = json.loads((HERE / 'frozen/FROZEN_CONFIG_K.json').read_text())['configs']['single']['tracerca']  # identical for both datasets
VAR = (K['loc'], K['acc'], K['slide'], K['excl']); TAU = K['tau']; W = K['window']; GAM = K['gamma']
Case = namedtuple('Case', 'case_id series root start_tick end_tick split')

def run_case(c, unit):
    d = pd.read_pickle(CONV / f'{c.case}.pkl'); inj_us = c.inject_s * 1_000_000
    players = sorted(d.service.unique()); idx = {p: i for i, p in enumerate(players)}
    pre = d[d.trace_start_us < inj_us]; par = pre.set_index('span_id').service
    e = pre[pre.parent_id.isin(par.index)]; ps = e.parent_id.map(par)
    edges = set(zip(ps, e.service)); kids = {idx[p]: [idx[q] for (a, q) in edges if a == p and q != p] for p in players}
    d['tick'] = d.start_us // (unit * 1_000_000); d['lat_ms'] = d.dur_us / 1000.0
    slow = d[d.lat_ms > TAU]
    tt = slow.groupby(['tick', 'service']).agg(calls=('lat_ms', 'size'), lat_max=('lat_ms', 'max')).reset_index()
    tt = tt.assign(series=c.case, tau=TAU, selection='all')
    ticks = pd.DataFrame({'series': c.case, 'tick': np.arange(d.tick.min(), d.tick.max() + 1)})
    S = I.Series(tt, ticks, c.case, players)
    cc = Case(c.case, c.case, c.root, int(c.inject_s // unit), int(d.tick.max()) + 1, c.split)
    st, alarm, score, det, full = I.run_variant(S, [cc], W, TAU, VAR, None, 0, 0, True)
    js = np.where((st + W > cc.start_tick - S.t0) & (st < cc.end_tick - S.t0))[0]; v = []
    for j in js:
        if not alarm[j] or np.isnan(score[j]).any(): v.append(metrics(None, players, c.root)); continue
        sc = score[j].copy(); pos = np.maximum(score[j], 0)
        if GAM:
            for i, ch in kids.items():
                if ch: sc[i] = score[j][i] - GAM * pos[ch].max()
        v.append(metrics(sc, players, c.root))
    m = list(np.mean(v, 0)) if v else metrics(None, players, c.root)
    return m, dict(n_players=len(players), root_in_traces=c.root in idx, windows=len(js))

if __name__ == '__main__':
    mode, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); commit = I.git_commit(); t0 = time.perf_counter()
    T = pd.read_csv(CONV.parent / 'cases.csv')
    units = [1, 60] if mode == 'calibrate' else [int(sys.argv[3])]
    T = T[T.split == ('calibration' if mode == 'calibrate' else 'test')]
    rows = []
    for u in units:
        for c in T.itertuples():
            m, info = run_case(c, u)
            rows.append(dict(case=c.case, suite=c.suite, system=c.system, fault=c.fault, root=c.root, unit_s=u, method='GambitRCA', **dict(zip(COLS, m)), **info))
    R = pd.DataFrame(rows); R.to_csv(out / f'gambit_{mode}_cases.csv', index=False)
    summ = [dict(unit_s=u, **summarize(g[COLS].values)) for u, g in R.groupby('unit_s')]
    S_ = pd.DataFrame(summ); S_.to_csv(out / f'gambit_{mode}_summary.csv', index=False)
    meta = dict(command=' '.join(sys.argv), commit=commit, seconds=time.perf_counter() - t0, config=K)
    if mode == 'calibrate':
        a = S_.set_index('unit_s')['A@1']; meta['chosen_unit_s'] = int(60 if a[60] >= a[1] else 1)
    (out / f'gambit_{mode}_meta.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    print(S_[['unit_s', 'cases', 'A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'AvgR', 'Avg@5']].round(3).to_string()); print(meta.get('chosen_unit_s'))
