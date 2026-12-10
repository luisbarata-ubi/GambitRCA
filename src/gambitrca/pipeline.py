#!/usr/bin/env python3
"""Fixed GambitRCA pipeline (Algorithm 1 of the paper) + baselines, over per-tick aggregates.

Inputs (preparation folder, produced by prepare_*.py):
  target_ticks.csv : series, tau, tick, selection, service, calls, lat_max, lat_sum
  ticks.csv        : series, tick, detected     (observed ticks; detected = ADMXGB)
  cases.csv        : case_id, series, root, start_tick, end_tick (exclusive end)  [evaluation only]
  players.json     : {series: [candidate services]}

Rules (identical for all methods):
  * tumbling window of w ticks, start aligned to (tick - offset) // w; coverage 'complete'
    (every tick observed) or 'any' (at least one tick observed); window without coverage
    -> abstention; gap -> resets the history and the previous window
  * selection q = ADMXGB-anomalous calls ('admxgb') or all calls ('all'); latency > tau
  * a_i(t): product = max. retained latency x number of retained calls (paper); max; count; sum
  * detector per window = some tick with a positive ADMXGB flag; P/RobustZ reference only from earlier
    detector-negative windows in [s_t - H_ref, s_t), requires >= min_ref normal ticks
  * labels (cases.csv) only define the cases and compute the metrics

Methods: GambitRCA-Delta, GambitRCA-P, Change-positive, Static-phi, RobustZ (= level L).
"""
from collections import deque
import numpy as np
import pandas as pd

METHODS = ['GambitRCA-Delta', 'GambitRCA-P', 'Change-positive', 'Static-phi', 'RobustZ']

def unit(x):
    mx = np.max(x)
    return x / mx if mx > 0 else np.zeros_like(x)

def rank_metrics(v, root_idx):
    z = v[root_idx]; tol = 1e-10 * max(1., abs(z))
    above = int((v > z + tol).sum()); ties = int((np.abs(v - z) <= tol).sum())
    out = [max(0, min(ties, k - above)) / ties for k in (1, 2, 3)]
    return out + [above + (ties + 1) / 2]

def window_phi(tt, ticks, series, w, offset, construction, coverage='complete'):
    """phi matrix (complete windows x services) and detector flags for one series."""
    tk = ticks[ticks.series == series]
    win = (tk.tick - offset) // w * w + offset
    cnt = win.value_counts()
    full = np.sort((cnt[cnt == w] if coverage == 'complete' else cnt[cnt > 0]).index.to_numpy())
    det = tk.detected.groupby(win.to_numpy()).any().reindex(full).to_numpy()
    q = tt[tt.series == series]
    qw = (q.tick - offset) // w * w + offset
    g = q.groupby([qw.rename('window'), q.service]).agg(calls=('calls', 'sum'), lat_max=('lat_max', 'max'),
                                                         lat_sum=('lat_sum', 'sum'))
    a = {'product': g.lat_max * g.calls, 'max': g.lat_max, 'count': g.calls.astype(float), 'sum': g.lat_sum}[construction]
    return a, full, det

def temporal_scores(phi, full, det, w, href, min_ref, eps, alpha):
    """phi: array (W x n) aligned with full. Returns dict method -> (scores W x n, ok W bool), ref_ticks."""
    W, n = phi.shape
    S = {m: np.full((W, n), np.nan) for m in METHODS}; OK = {m: np.zeros(W, bool) for m in METHODS}
    reason = {m: np.array(['ok'] * W, dtype=object) for m in METHODS}
    ref_ticks = np.zeros(W, int)
    hist = deque(); prev = None; last = None
    for j in range(W):
        t = full[j]; x = phi[j]
        if last is not None and t - last != w:
            hist.clear(); prev = None
        while hist and hist[0][0] < t - href:
            hist.popleft()
        ref = len(hist) * w; ref_ticks[j] = ref
        S['Static-phi'][j] = x; OK['Static-phi'][j] = True
        if prev is not None:
            d = x - prev; C = np.maximum(d, 0)
            S['GambitRCA-Delta'][j] = d; OK['GambitRCA-Delta'][j] = True
            S['Change-positive'][j] = C; OK['Change-positive'][j] = True
        else:
            for m in ['GambitRCA-Delta', 'Change-positive', 'GambitRCA-P']:
                reason[m][j] = 'abstain_preceding_unavailable'
        if ref >= min_ref:
            h = np.vstack([z for _, z in hist]); b = np.median(h, axis=0); mad = np.median(np.abs(h - b), axis=0)
            L = np.maximum((x - b) / (mad + eps), 0)
            S['RobustZ'][j] = L; OK['RobustZ'][j] = True
            if prev is not None:
                rp = alpha * unit(C) + (1 - alpha) * unit(L)
                if rp.max() > 0:
                    S['GambitRCA-P'][j] = rp; OK['GambitRCA-P'][j] = True
                else:
                    reason['GambitRCA-P'][j] = 'abstain_no_positive_evidence'
        else:
            reason['RobustZ'][j] = 'abstain_insufficient_reference'
            if prev is not None:
                reason['GambitRCA-P'][j] = 'abstain_insufficient_reference'
        if not det[j]:
            hist.append((t, x.copy()))
        prev = x; last = t
    return S, OK, reason, ref_ticks

def evaluate(prep, w, *, offset=0, selection='admxgb', tau=50, construction='product', href, min_ref,
             eps=1e-6, alpha=0.5, methods=METHODS, require_detection=True, coverage='complete'):
    """Returns a DataFrame (case, window, method) with status and metrics."""
    tt_all, ticks, cases, players = prep['tt'], prep['ticks'], prep['cases'], prep['players']
    tt = tt_all[(tt_all.selection == selection) & (tt_all.tau == tau)]
    rows = []
    for series, cs in cases.groupby('series'):
        pl = players[series]; idx = {s: i for i, s in enumerate(pl)}
        a, full, det = window_phi(tt, ticks, series, w, offset, construction, coverage)
        phi = a.unstack().reindex(index=full, columns=pl).fillna(0.0).to_numpy() if len(full) else np.zeros((0, len(pl)))
        S, OK, reason, ref = temporal_scores(phi, full, det, w, href, min_ref, eps, alpha) if len(full) else ({}, {}, {}, [])
        pos = {t: j for j, t in enumerate(full)}
        for c in cs.itertuples(index=False):
            first = (c.start_tick - offset) // w * w + offset
            t = first
            while t < c.end_tick:
                j = pos.get(t)
                for m in methods:
                    r = dict(case_id=c.case_id, series=series, root=c.root, window=t,
                             phase='onset' if t == first else 'sustained', method=m)
                    if j is None:
                        r.update(complete=False, detected=False, status='abstain_incomplete_window')
                    else:
                        r.update(complete=True, detected=bool(det[j]), ref_ticks=int(ref[j]), status=reason[m][j])
                        if OK[m][j]:
                            # several causes ('a|b'): mean per cause (expected recall@k); cause outside the candidates = rank n+1
                            ms = [rank_metrics(S[m][j], idx[x]) if x in idx else [0., 0., 0., len(pl) + 1.]
                                  for x in str(c.root).split('|')]
                            r.update(zip(['A@1', 'A@2', 'A@3', 'AvgR'], np.mean(ms, axis=0)))
                            if not any(x in idx for x in str(c.root).split('|')): r['status'] = 'root_not_candidate'
                    if r['status'] == 'ok' and require_detection and not r['detected']:
                        r['status'] = 'not_detected'
                    rows.append(r)
                t += w
    d = pd.DataFrame(rows)
    for k in ['A@1', 'A@2', 'A@3', 'AvgR', 'ref_ticks']:
        if k not in d: d[k] = np.nan
    d['n_candidates'] = d.series.map({s: len(p) for s, p in players.items()})
    return d

def case_table(d):
    """One row per (method, case). Abstention/no detection/incomplete window = failure:
    A@k = 0 and rank = n+1. Also keeps the conditional version (evaluated windows only)."""
    e = d.copy(); ok = e.status.eq('ok')
    for k in ['A@1', 'A@2', 'A@3']: e[k + '_e2e'] = np.where(ok, e[k], 0.0)
    e['AvgR_e2e'] = np.where(ok, e['AvgR'], e.n_candidates + 1)
    e['ok'] = ok
    g = e.groupby(['method', 'case_id'])
    out = g.agg(windows=('window', 'size'), evaluated_windows=('ok', 'sum'),
                **{k + '_e2e': (k + '_e2e', 'mean') for k in ['A@1', 'A@2', 'A@3', 'AvgR']},
                **{k + '_cond': (k, 'mean') for k in ['A@1', 'A@2', 'A@3', 'AvgR']}).reset_index()
    return out

def summarize(ct, n_boot=1000, seed=20261208):
    rng = np.random.default_rng(seed); rows = []
    for m, g in ct.groupby('method'):
        n = len(g); keys = ['A@1_e2e', 'A@2_e2e', 'A@3_e2e', 'AvgR_e2e']
        X = g[keys].to_numpy(); B = rng.integers(0, n, size=(n_boot, n))
        boot = X[B].mean(axis=1); lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
        ev = g[g.evaluated_windows > 0]
        r = dict(method=m, cases=n, cases_with_evaluation=len(ev), windows=int(g.windows.sum()),
                 evaluated_windows=int(g.evaluated_windows.sum()), coverage=g.evaluated_windows.sum() / g.windows.sum())
        for i, k in enumerate(keys):
            base = k.replace('_e2e', '')
            r[base] = X[:, i].mean(); r[base + '_lo'] = lo[i]; r[base + '_hi'] = hi[i]
        for k in ['A@1', 'A@2', 'A@3', 'AvgR']:
            r[k + '_cond'] = ev[k + '_cond'].mean() if len(ev) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)

def load_prep(path):
    import json
    from pathlib import Path
    p = Path(path)
    return dict(tt=pd.read_csv(p / 'target_ticks.csv', dtype={'series': str, 'service': str}),
                ticks=pd.read_csv(p / 'ticks.csv', dtype={'series': str}),
                cases=pd.read_csv(p / 'cases.csv', dtype={'case_id': str, 'series': str, 'root': str}),
                players=json.loads((p / 'players.json').read_text()))
