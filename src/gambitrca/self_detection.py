#!/usr/bin/env python3
"""Stage G: GambitRCA as detector and localizer, without ADMXGB.
- selection = all calls, fixed tau, product construction; the external detector is switched off (det = False on every window),
  so the P/RobustZ reference uses all earlier windows in H_ref (robust median/MAD).
- detection score per window:
    Delta      : max_i max(Delta_i, 0)
    P          : max_i [alpha * max(Delta_i,0)/(MAD_i+eps) + (1-alpha) * L_i]   (max_i R_P,i is always 1 because of the unit normalisation, so it cannot be used)
    RobustZ    : max_i L_i,  L_i = max(0, (a_i - med_i)/(MAD_i+eps))
    Static-norm: (sum_i a_i - med)/(MAD+eps) of the total, same reference; ranking by the raw a_i
  no score (abstention) = no alarm.
- labels in the evaluation only: a window is positive if it intersects an injection; negative if it intersects none.
  calibration/evaluation: positives by the case split (Stage C); negatives by alternating 1 h blocks.
- threshold = maximum F1 over the calibration windows; end to end on the evaluation cases: an A@k hit only if some window
  of the case passes the threshold and the root is in the top-k at the first window that passes; otherwise A@k=0 and rank n+1.
  _incmean: mean over all incident windows (window without alarm or without score = failure).
  delay = end of the first alarmed window - injection start (seconds). False alarms per hour on the evaluation negatives.
"""
import argparse, json, subprocess, sys, time, resource
from collections import deque
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score, average_precision_score
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline import window_phi, rank_metrics, load_prep

METH = ['GambitRCA-Delta', 'GambitRCA-P', 'RobustZ', 'Static-norm']

def scores(phi, full, w, href, min_ref, eps, alpha):
    W, n = phi.shape
    det = {m: np.full(W, np.nan) for m in METH}; rank = {m: np.full((W, n), np.nan) for m in METH}
    hist = deque(); prev = None; last = None
    for j in range(W):
        t = full[j]; x = phi[j]
        if last is not None and t - last != w: hist.clear(); prev = None
        while hist and hist[0][0] < t - href: hist.popleft()
        C = np.maximum(x - prev, 0) if prev is not None else None
        if C is not None:
            det['GambitRCA-Delta'][j] = C.max(); rank['GambitRCA-Delta'][j] = x - prev
        if len(hist) * w >= min_ref:
            h = np.vstack([z for _, z in hist]); b = np.median(h, 0); mad = np.median(np.abs(h - b), 0)
            L = np.maximum((x - b) / (mad + eps), 0)
            det['RobustZ'][j] = L.max(); rank['RobustZ'][j] = L
            tot = h.sum(1); bt = np.median(tot); mt = np.median(np.abs(tot - bt))
            det['Static-norm'][j] = (x.sum() - bt) / (mt + eps); rank['Static-norm'][j] = x
            if C is not None:
                Cs = C / (mad + eps)
                det['GambitRCA-P'][j] = (alpha * Cs + (1 - alpha) * L).max()
                u = lambda v: v / v.max() if v.max() > 0 else np.zeros_like(v)
                rank['GambitRCA-P'][j] = alpha * u(C) + (1 - alpha) * u(L)
        hist.append((t, x.copy())); prev = x; last = t
    return det, rank

def best_threshold(s, y):
    s = np.where(np.isnan(s), -np.inf, s); cand = np.unique(s[np.isfinite(s)])
    if len(cand) > 2000: cand = np.unique(np.quantile(cand, np.linspace(0, 1, 2001)))
    best = (-1, np.inf)
    for th in cand:
        p = s >= th; tp = (p & y).sum(); fp = (p & ~y).sum(); fn = (~p & y).sum()
        f1 = 2 * tp / (2 * tp + fp + fn) if tp else 0
        if f1 > best[0]: best = (f1, th)
    return best[1], best[0]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prep', required=True); ap.add_argument('--split', required=True, help='split.csv (case_id, root, split)')
    ap.add_argument('--output', required=True); ap.add_argument('--windows', type=int, nargs='+', required=True)
    ap.add_argument('--tau', type=float, default=50); ap.add_argument('--alpha', type=float, default=0.5)
    ap.add_argument('--href', type=int, required=True); ap.add_argument('--min-ref', type=int, required=True)
    ap.add_argument('--coverage', default='complete'); ap.add_argument('--eps', type=float, default=1e-6)
    ap.add_argument('--ticks-per-hour', type=int, required=True); ap.add_argument('--construction', default='product')
    ap.add_argument('--neg-split', default='hour', choices=['hour', 'case'],
                    help="hour: negatives in alternating 1 h blocks; case: negatives inherit the split of the series' case")
    ap.add_argument('--seed', type=int, default=20261208); ap.add_argument('--n-boot', type=int, default=1000)
    a = ap.parse_args()
    root = Path(__file__).resolve().parents[2]
    commit = subprocess.run(['git', '-C', str(root), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    if subprocess.run(['git', '-C', str(root), 'status', '--porcelain', 'src'], capture_output=True, text=True).stdout.strip():
        sys.exit('There are uncommitted changes in src/: git commit before running.')
    out = Path(a.output); out.mkdir(parents=True, exist_ok=True); t0 = time.perf_counter()
    prep = load_prep(a.prep); split = pd.read_csv(a.split, dtype={'case_id': str}).set_index('case_id').split
    cases = prep['cases'][prep['cases'].case_id.isin(split.index)].copy(); cases['split'] = cases.case_id.map(split)
    tt = prep['tt'][(prep['tt'].selection == 'all') & (prep['tt'].tau == a.tau)]
    sec = 3600 / a.ticks_per_hour
    summ, win_rows = [], []
    for w in a.windows:
        t1 = time.perf_counter(); rng = np.random.default_rng(a.seed)
        T = []; R = {m: [] for m in METH}; D = {m: [] for m in METH}; inc = {}   # inc: case_id -> global indices
        off = 0
        for series, cs in cases.groupby('series'):
            pl = prep['players'][series]
            tk = prep['ticks'][prep['ticks'].series == series]
            A, full, _ = window_phi(tt, prep['ticks'], series, w, 0, a.construction, a.coverage)
            phi = A.unstack().reindex(index=full, columns=pl).fillna(0.0).to_numpy() if len(full) else np.zeros((0, len(pl)))
            det, rank = scores(phi, full, w, a.href, a.min_ref, a.eps, a.alpha)
            obs = ((tk.tick // w) * w).value_counts().reindex(full).fillna(0).to_numpy()
            lab = np.zeros(len(full), bool); spl = np.empty(len(full), dtype=object)
            for c in cs.itertuples():
                m = (full + w > c.start_tick) & (full < c.end_tick); lab |= m
                inc[c.case_id] = (off + np.where(m)[0], c.root, c.start_tick, c.split, series)
            for j in range(len(full)):
                if lab[j]:
                    ss = {split[c.case_id] for c in cs.itertuples() if full[j] + w > c.start_tick and full[j] < c.end_tick}
                    spl[j] = ss.pop() if len(ss) == 1 else 'mixed'
                elif a.neg_split == 'case':
                    spl[j] = cs.split.iloc[0] if cs.split.nunique() == 1 else 'mixed'
                else:
                    spl[j] = 'calibration' if (full[j] // a.ticks_per_hour) % 2 == 0 else 'evaluation'
            T.append(pd.DataFrame({'series': series, 'window': w, 'start': full, 'positive': lab, 'split': spl, 'observed_ticks': obs,
                                   **{f'score_{m}': det[m] for m in METH}}))
            for m in METH: R[m].append(rank[m]); D[m].append(det[m])
            off += len(full)
        T = pd.concat(T, ignore_index=True); y = T.positive.to_numpy(); spl = T.split.to_numpy(); obs = T.observed_ticks.to_numpy()
        start = T.start.to_numpy(); win_rows.append(T)
        pl0 = next(iter(prep['players'].values())); idx = {s: i for i, s in enumerate(pl0)}; n = len(pl0)
        cal = spl == 'calibration'; ev = spl == 'evaluation'; negev = ev & ~y
        for m in METH:
            s = np.concatenate(D[m]); rk = np.vstack(R[m])
            th, f1c = best_threshold(s[cal], y[cal])
            se = np.where(np.isnan(s), -np.inf, s); fin = se[np.isfinite(se)]
            sf = np.where(np.isfinite(se), se, (fin.min() - 1) if len(fin) else 0)
            auc = roc_auc_score(y[ev], sf[ev]) if y[ev].any() and (~y[ev]).any() else np.nan
            apv = average_precision_score(y[ev], sf[ev]) if y[ev].any() else np.nan
            alarm = se >= th
            tp = (alarm & y & ev).sum(); fp = (alarm & ~y & ev).sum(); fn = (~alarm & y & ev).sum()
            neg_hours = obs[negev].sum() / a.ticks_per_hour
            rows = []
            for cid, (js, croot, s0, csplit, series) in inc.items():
                if csplit != 'evaluation': continue
                def met(j):
                    if not alarm[j] or np.isnan(rk[j]).any(): return [0., 0., 0., n + 1.]
                    ms = [rank_metrics(rk[j], idx[x]) if x in idx else [0., 0., 0., n + 1.] for x in str(croot).split('|')]
                    return list(np.mean(ms, 0))
                hit = next((j for j in js if alarm[j] and not np.isnan(rk[j]).any()), None)
                first = met(hit) if hit is not None else [0., 0., 0., n + 1.]
                mean = list(np.mean([met(j) for j in js], 0)) if len(js) else [0., 0., 0., n + 1.]
                delay = (start[hit] + w - s0) * sec if hit is not None else np.nan
                rows.append(first + mean + [float(hit is not None), delay])
            X = np.array(rows); B = rng.integers(0, len(X), (a.n_boot, len(X)))
            r = dict(window=w, method=m, threshold=th, F1_calibration=f1c, ROC_AUC=auc, AP=apv,
                     eval_pos_windows=int((y & ev).sum()), eval_neg_windows=int(negev.sum()),
                     precision=tp / (tp + fp) if tp + fp else np.nan, recall=tp / (tp + fn) if tp + fn else np.nan,
                     false_alarms_per_hour=alarm[negev].sum() / neg_hours if neg_hours else np.nan,
                     abstain_pos=float(np.isnan(s[y & ev]).mean()), abstain_neg=float(np.isnan(s[negev]).mean()) if negev.any() else np.nan,
                     eval_cases=len(X), delay_s_median=np.nanmedian(X[:, 9]) if np.isfinite(X[:, 9]).any() else np.nan,
                     delay_s_mean=np.nanmean(X[:, 9]) if np.isfinite(X[:, 9]).any() else np.nan)
                     
            names = ['A@1', 'A@2', 'A@3', 'AvgR', 'A@1_incmean', 'A@2_incmean', 'A@3_incmean', 'AvgR_incmean', 'detected']
            bm = X[B][:, :, :9].mean(1); lo, hi = np.percentile(bm, [2.5, 97.5], 0)
            for i, k in enumerate(names):
                r[k] = X[:, i].mean(); r[k + '_lo'] = lo[i]; r[k + '_hi'] = hi[i]
            summ.append(r)
        print(f'w={w}: {time.perf_counter() - t1:.1f}s', flush=True)
    S = pd.DataFrame(summ); S.to_csv(out / 'summary.csv', index=False)
    pd.concat(win_rows).to_csv(out / 'window_scores.csv.gz', index=False)
    meta = dict(command=' '.join(sys.argv), commit=commit, seed=a.seed, config=vars(a), total_seconds=time.perf_counter() - t0,
                peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, docstring=__doc__)
    (out / 'run_meta.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False))

if __name__ == '__main__':
    main()
