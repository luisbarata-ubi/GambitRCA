#!/usr/bin/env python3
"""Direct implementation of Algorithm 1 of the paper (GambitRCA-Δ and GambitRCA-P) on the
per-minute aggregates of prepare_minutes.py.

  - tumbling windows of m minutes aligned to UTC; window without complete coverage -> abstention
  - selection q: 'admxgb_tau' (calls with ADMXGB anomaly = 1) or 'all_tau'; latency > tau
  - a_i(t) = (max. retained latency) x (number of retained calls) for target i  [paper construction]
    or 'sum' (sum of the retained latencies)
  - phi(t) = a(t)  (additive game)
  - Δ: phi(t)-phi(t-1), the adjacent previous window is required, otherwise abstains
  - P: alpha*C~ + (1-alpha)*L~, reference = earlier windows classified normal by the detector
       (ADMXGB) within H_ref minutes; requires >= min_ref normal minutes; L with MAD + eps;
       abstains if the reference is insufficient or if max R_P == 0
  - detector per window = some minute with ADMXGB anomaly = 1
Labels (ret_info.csv) in the evaluation only. Temporal logic identical to temporal_selected.temporal_fixed
(folder TraceRCA/B), with H_ref, minimum coverage, eps and alpha exposed, and P's abstention on
null evidence added, as in Algorithm 1.
"""
import argparse, json, time
from collections import deque
from pathlib import Path
import numpy as np
import pandas as pd

def unit(x):
    return x / x.max() if np.nanmax(x) > 0 else np.zeros_like(x)

def metrics(v, root):
    z = v[root]; tol = 1e-10 * max(1., abs(z))
    above = int((v > z + tol).sum()); ties = int((abs(v - z) <= tol).sum())
    return {**{f'A@{k}': max(0, min(ties, k - above)) / ties for k in (1, 2, 3)}, 'AvgR': above + (ties + 1) / 2}

def build_phi(prep, m, selection, construction, players):
    tm = pd.read_csv(prep / 'target_minutes.csv'); mins = pd.read_csv(prep / 'minutes.csv')
    mins['window'] = mins.minute // m * m
    cnt = mins.groupby('window').size()
    full = cnt[cnt == m].index                     # windows with every minute observed
    det = mins.groupby('window').detected.any().reindex(full)
    q = tm[tm.selection == selection].copy(); q['window'] = q.minute // m * m
    g = q.groupby(['window', 'service']).agg(calls=('calls', 'sum'), lat_max=('lat_max', 'max'), lat_sum=('lat_sum', 'sum'))
    a = g.lat_max * g.calls if construction == 'product' else g.lat_sum
    phi = a.unstack().reindex(index=full, columns=players).fillna(0.0)
    return phi, det, cnt

def temporal(phi, det, m, href, min_ref, eps, alpha):
    hist = deque(); prev = None; last = None; rows = []
    for t, row in phi.iterrows():
        if last is not None and t - last != m:     # gap: resets the state, no imputation
            hist.clear(); prev = None
        while hist and hist[0][0] < t - href:      # s_u >= s_t - H_ref
            hist.popleft()
        x = row.to_numpy(float); ref_min = len(hist) * m
        d_ok = prev is not None
        delta = x - prev if d_ok else np.full(len(x), np.nan)
        p_ok = d_ok and ref_min >= min_ref
        if p_ok:
            h = np.vstack([z for _, z in hist]); b = np.median(h, axis=0); mad = np.median(abs(h - b), axis=0)
            L = np.maximum((x - b) / (mad + eps), 0); C = np.maximum(delta, 0)
            rp = alpha * unit(C) + (1 - alpha) * unit(L)
            p_status = 'ok' if rp.max() > 0 else 'abstain_no_positive_evidence'
        else:
            rp = np.full(len(x), np.nan)
            p_status = 'abstain_preceding_unavailable' if not d_ok else 'abstain_insufficient_reference'
        rows.append(dict(window=t, detected=bool(det[t]), ref_minutes=ref_min,
                         delta_status='ok' if d_ok else 'abstain_preceding_unavailable', p_status=p_status,
                         delta=delta, rp=rp))
        if not det[t]:
            hist.append((t, x.copy()))
        prev = x; last = t
    return {r['window']: r for r in rows}

def injection_pairs(inc, m):
    rows = []
    for r in inc.itertuples(index=False):
        s = int(r.start.value // 60_000_000_000); e = int(r.end.value // 60_000_000_000)
        w = s // m * m
        while w < e:
            rows.append(dict(fault_id=r.fault_id, root=r.ground_truth, window=w,
                             phase='onset' if w == s // m * m else 'persistent')); w += m
    return pd.DataFrame(rows)

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--prep', required=True); p.add_argument('--faults', required=True)
    p.add_argument('--frozen', required=True); p.add_argument('--output', required=True)
    p.add_argument('--minutes', type=int, required=True)
    p.add_argument('--selection', default='admxgb_tau', choices=['admxgb_tau', 'all_tau'])
    p.add_argument('--construction', default='product', choices=['product', 'sum'])
    p.add_argument('--href', type=int, default=120, help='H_ref in minutes')
    p.add_argument('--min-ref', type=int, default=60, help='minimum normal reference coverage, minutes')
    p.add_argument('--eps', type=float, default=1e-6); p.add_argument('--alpha', type=float, default=0.5)
    a = p.parse_args(); t0 = time.perf_counter()
    prep = Path(a.prep); out = Path(a.output); out.mkdir(parents=True, exist_ok=True); m = a.minutes
    tm = pd.read_csv(prep / 'target_minutes.csv', usecols=['selection', 'service'])
    players = sorted(tm[tm.selection == 'all_tau'].service.unique())
    inc = pd.read_csv(a.faults, dtype={'fault_id': str})
    inc['start'] = pd.to_datetime(inc.time_preliminary, utc=True); inc['end'] = inc.start + pd.to_timedelta(inc.duration)
    frozen = set(json.loads(Path(a.frozen).read_text())['common_incidents'])
    phi, det, cnt = build_phi(prep, m, a.selection, a.construction, players)
    st = temporal(phi, det, m, a.href, a.min_ref, a.eps, a.alpha)
    pairs = injection_pairs(inc, m); rows = []
    for r in pairs.itertuples(index=False):
        s = st.get(r.window)
        for method, key, status in [('GambitRCA-Delta', 'delta', 'delta_status'), ('GambitRCA-P', 'rp', 'p_status')]:
            base = dict(fault_id=r.fault_id, root=r.root, window=r.window, phase=r.phase, method=method)
            if s is None:
                rows.append({**base, 'complete': False, 'detected': np.nan, 'status': 'abstain_incomplete_window'}); continue
            v = pd.Series(s[key], index=players); ok = s[status] == 'ok'
            rows.append({**base, 'complete': True, 'detected': s['detected'], 'ref_minutes': s['ref_minutes'],
                         'status': s[status], **(metrics(v, r.root) if ok else {})})
    d = pd.DataFrame(rows)
    for k in ['A@1', 'A@2', 'A@3', 'AvgR', 'ref_minutes']:
        if k not in d: d[k] = np.nan
    d['window_utc'] = pd.to_datetime(d.window * 60, unit='s', utc=True)
    d.to_csv(out / 'incident_window_metrics.csv', index=False)
    summ = []
    for iset, ids in [('ret_info_33', set(inc.fault_id)), ('frozen_24', frozen)]:
        for method, g in d[d.fault_id.isin(ids)].groupby('method'):
            ranked = g.status.eq('ok')
            for view, sel in [('paper_style_detected_and_ranked', ranked & g.detected.eq(True)),
                              ('attribution_only_ranked_any_detector', ranked)]:
                h = g[sel]
                summ.append(dict(incident_set=iset, method=method, view=view, incidents=len(ids),
                                 incident_window_pairs=len(g), evaluated_pairs=len(h), evaluated_incidents=h.fault_id.nunique(),
                                 coverage=len(h) / len(g), **{k: h[k].mean() for k in ['A@1', 'A@2', 'A@3', 'AvgR']}))
            # end to end: mean per incident; not detected / abstention / incomplete = 0 in A@k
            e = g.copy(); okd = ranked & g.detected.eq(True)
            for k in ['A@1', 'A@2', 'A@3']: e[k] = np.where(okd, e[k], 0.0)
            e['AvgR'] = np.where(okd, e['AvgR'], np.nan)
            mi = e.groupby('fault_id').agg(**{k: (k, 'mean') for k in ['A@1', 'A@2', 'A@3', 'AvgR']})
            mi = mi.reindex(sorted(ids)).fillna({'A@1': 0, 'A@2': 0, 'A@3': 0})
            summ.append(dict(incident_set=iset, method=method, view='end_to_end_incident_macro_abstention_zero',
                             incidents=len(ids), incident_window_pairs=len(g), evaluated_pairs=int(okd.sum()),
                             evaluated_incidents=int(mi.AvgR.notna().sum()), coverage=okd.mean(),
                             **{k: mi[k].mean() for k in ['A@1', 'A@2', 'A@3']}, AvgR=mi.AvgR.mean()))
    s = pd.DataFrame(summ); s.to_csv(out / 'summary.csv', index=False)
    status = d.groupby(['method', 'status']).size().unstack(fill_value=0); status.to_csv(out / 'status_counts.csv')
    span = (cnt.index.max() - cnt.index.min()) // m + 1
    cfg = vars(a) | dict(players=players, n_players=len(players), clock_windows_in_span=int(span),
                         observed_windows=int(len(cnt)), complete_windows=int(len(phi)),
                         detected_complete_windows=int(det.sum()), elapsed_seconds=time.perf_counter() - t0)
    (out / 'run_config.json').write_text(json.dumps(cfg, indent=2))
    pd.set_option('display.width', 250)
    print(s.round(3).to_string(index=False)); print(status)

if __name__ == '__main__':
    main()
