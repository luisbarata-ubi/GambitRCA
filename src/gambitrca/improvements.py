#!/usr/bin/env python3
"""Stage I: five improvements to GambitRCA, without ADMXGB, with choices made on calibration only.

Variant = (loc, acc, slide, excl):
  loc   'delta'  : Δ_i(t) = a_i(t) - a_i(t-w)                       (base, Algorithm 1)
        'static' : a_i(t)                                            (improvement 1: static localization in the alarmed window)
        'zcount' : (n_i(t) - med_i)/(MAD_i + 1), n_i = number of calls with latency > tau, median/MAD of the normal history
                   (earlier windows without alarm in H_ref, minimum min_ref ticks)          (improvement 2)
        'dzcount': z_i(t) - z_i(t-w)                                 (improvement 2 alone, keeping the Δ structure)
  acc   evidence anchored at the onset of the alarm episode (improvement 3):
        delta -> a_i(t) - a_i(window before the onset); static -> Σ a_i since the onset; zcount -> Σ max(z_i,0) since the onset
  slide K shifted grids = sliding window with step max(1, w//5)  (improvement 4)
  excl  own (exclusive) latency instead of the call latency (improvement 5)
a_i(t) = max. latency × number of calls with latency > tau (product). Selection = all calls.
Detection (TraceRCA): alarm in the window if max_i max(Δ_i,0) >= threshold (maximum F1 over the calibration windows;
  negatives in alternating 1 h blocks). Episode = consecutive alarmed windows of the grid.
Detection (ShapleyIQ, --oracle-onset): localization only; every window intersecting the scenario is "alarmed",
  episode = the incident; normal history = semi-synthetic normal block before the scenario.
Per-case metrics: 'inc' = mean over the incident windows (no alarm, incomplete or no score = failure, rank n+1);
  'first' = first alarmed incident window with a score. 95% CI by bootstrap over cases.
"""
import argparse, itertools, json, subprocess, sys, time, resource
from collections import deque
from pathlib import Path
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline import rank_metrics, load_prep

VARIANTS = {   # name: (loc, acc, slide, excl)
    'base':           ('delta', False, False, False),
    '+1':             ('static', False, False, False),
    '+1+2':           ('zcount', False, False, False),
    '+1+2+3':         ('zcount', True, False, False),
    '+1+2+3+4':       ('zcount', True, True, False),
    '+1+2+3+4+5':     ('zcount', True, True, True),
    'only2':          ('dzcount', False, False, False),
    'only3':          ('delta', True, False, False),
    'only4':          ('delta', False, True, False),
    'only5':          ('delta', False, False, True),
}

class Series:
    def __init__(self, tt, ticks, series, players):
        self.pl = players; n = len(players); col = {s: i for i, s in enumerate(players)}
        tk = ticks[ticks.series == series].tick.to_numpy()
        self.t0 = int(tk.min()); T = int(tk.max()) - self.t0 + 1; self.T = T
        self.obs = np.zeros(T, int); self.obs[tk - self.t0] = 1
        self.data = {}
        q = tt[tt.series == series]
        for (sel, tau), g in q.groupby(['selection', 'tau']):
            g = g[g.service.isin(col)]
            ti = g.tick.to_numpy() - self.t0; si = g.service.map(col).to_numpy(); ok = (ti >= 0) & (ti < T)
            C = np.zeros((T, n)); M = np.zeros((T, n))
            np.add.at(C, (ti[ok], si[ok]), g.calls.to_numpy()[ok]); np.maximum.at(M, (ti[ok], si[ok]), g.lat_max.to_numpy()[ok])
            self.data[(sel, float(tau))] = (C, M)

    def windows(self, w, step, sel, tau, offset=0):
        C, M = self.data[(sel, tau)]; T = self.T
        starts = np.arange(-(self.t0 % step) + offset % step, T - w + 1, step); starts = starts[starts >= 0]
        cs = np.vstack([np.zeros((1, C.shape[1])), np.cumsum(C, 0)]); co = np.concatenate([[0], np.cumsum(self.obs)])
        cnt = cs[starts + w] - cs[starts]; full = (co[starts + w] - co[starts]) == w
        mx = sliding_window_view(M, w, axis=0).max(-1)[starts] if w > 1 else M[starts]
        return starts, cnt, mx * cnt, full

def run_variant(S, cases_s, w, tau, var, thr, href, min_ref, oracle, offset=0):
    loc, acc, slide, excl = var
    step = max(1, w // 5) if slide else w
    sel = 'all_excl' if excl else 'all'
    st, cnt, a, full = S.windows(w, step, sel, tau, offset)
    pos = {s: j for j, s in enumerate(st)}; W, n = a.shape
    prev = np.array([pos.get(s - w, -1) for s in st])
    havep = (prev >= 0) & full & np.where(prev >= 0, full[np.maximum(prev, 0)], False)
    d = np.where(havep[:, None], a - a[np.maximum(prev, 0)], np.nan)
    det = np.where(havep, np.nanmax(np.maximum(d, 0), 1, initial=0), np.nan)
    if oracle:
        inc = np.zeros(W, bool)
        for c in cases_s: inc |= (st + w > c.start_tick - S.t0) & (st < c.end_tick - S.t0)
        alarm = inc & full
    else:
        alarm = np.nan_to_num(det, nan=-np.inf) >= thr
        alarm &= full
    # normal history (z on counts)
    z = np.full((W, n), np.nan)
    if loc in ('zcount', 'dzcount'):
        hist = deque(); order = np.argsort(st, kind='stable')
        for j in order:
            s = st[j]
            while hist and hist[0][0] < s - href: hist.popleft()
            usable = [v for (s2, v) in hist if s2 + w <= s]
            if len(usable) * step >= min_ref and full[j]:
                h = np.vstack(usable); b = np.median(h, 0); mad = np.median(np.abs(h - b), 0)
                z[j] = (cnt[j] - b) / (mad + 1.0)
            if full[j] and not alarm[j]: hist.append((s, cnt[j].copy()))
    # episodes
    onset = np.full(W, -1)
    for j in range(W):
        if alarm[j]:
            pj = pos.get(st[j] - step, -1)
            onset[j] = onset[pj] if (pj >= 0 and alarm[pj] and onset[pj] >= 0) else j
    score = np.full((W, n), np.nan)
    if loc == 'static': base = np.where(full[:, None], a, np.nan)
    elif loc == 'delta': base = d
    elif loc == 'zcount': base = z
    else:
        zp = np.array([pos.get(s - w, -1) for s in st]); base = np.where((zp >= 0)[:, None], z - z[np.maximum(zp, 0)], np.nan)
    if not acc:
        score = base
    else:
        cum = {}
        for j in np.argsort(st, kind='stable'):
            if not alarm[j]: continue
            o = onset[j]
            if loc == 'delta':
                pj = pos.get(st[o] - w, -1)
                score[j] = a[j] - a[pj] if (pj >= 0 and full[pj]) else np.nan
            else:
                v = np.maximum(base[j], 0) if loc == 'zcount' else base[j]
                cum[o] = cum.get(o, 0) + v; score[j] = cum[o]
    return st, alarm, score, det, full

def case_metrics(st, alarm, score, w, c, t0, idx, n):
    js = np.where((st + w > c.start_tick - t0) & (st < c.end_tick - t0))[0]
    def met(j):
        if not alarm[j] or np.isnan(score[j]).any(): return [0., 0., 0., n + 1.]
        ms = [rank_metrics(score[j], idx[x]) if x in idx else [0., 0., 0., n + 1.] for x in str(c.root).split('|')]
        return list(np.mean(ms, 0))
    first = next((j for j in js if alarm[j] and not np.isnan(score[j]).any()), None)
    f = met(first) if first is not None else [0., 0., 0., n + 1.]
    m = list(np.mean([met(j) for j in js], 0)) if len(js) else [0., 0., 0., n + 1.]
    return f + m + [float(first is not None)]

NAMES = ['A@1_first', 'A@2_first', 'A@3_first', 'AvgR_first', 'A@1', 'A@2', 'A@3', 'AvgR', 'detected']

def best_threshold(s, y):
    s = np.where(np.isnan(s), -np.inf, s); cand = np.unique(s[np.isfinite(s)])
    if len(cand) > 2000: cand = np.unique(np.quantile(cand, np.linspace(0, 1, 2001)))
    best = (-1.0, np.inf)
    for th in cand:
        p = s >= th; tp = (p & y).sum(); fp = (p & ~y).sum(); fn = (~p & y).sum()
        f1 = 2 * tp / (2 * tp + fp + fn) if tp else 0.0
        if f1 > best[0]: best = (f1, th)
    return best[1], best[0]

class Data:
    def __init__(self, prep, split, oracle, tph):
        P = load_prep(prep); sp = pd.read_csv(split, dtype={'case_id': str}).set_index('case_id').split
        self.cases = P['cases'][P['cases'].case_id.isin(sp.index)].copy(); self.cases['split'] = self.cases.case_id.map(sp)
        self.oracle = oracle; self.tph = tph
        tt = P['tt']; self.S = {}
        for s in self.cases.series.unique(): self.S[s] = Series(tt, P['ticks'], s, P['players'][s])
        self.pl = next(iter(P['players'].values())); self.idx = {s: i for i, s in enumerate(self.pl)}; self.n = len(self.pl)
        self.thr_cache = {}

    def threshold(self, w, tau, var, href, min_ref, offset=0):
        """Detection threshold (TraceRCA only): depends only on (w, tau, slide, excl, offset). Calibration only."""
        if self.oracle: return None, None
        key = (w, tau, var[2], var[3]) + ((offset,) if offset else ())
        if key in self.thr_cache: return self.thr_cache[key]
        sc, yy = [], []
        for s, S in self.S.items():
            cs = self.cases[self.cases.series == s]
            st, _, _, det, full = run_variant(S, [], w, tau, ('delta', False) + key[2:4], np.inf, href, min_ref, False, offset)
            pos = np.zeros(len(st), bool); calp = np.zeros(len(st), bool); evp = np.zeros(len(st), bool)
            for c in cs.itertuples():
                m = (st + w > c.start_tick - S.t0) & (st < c.end_tick - S.t0); pos |= m
                (calp if c.split == 'calibration' else evp).__ior__(m)
            neg_cal = ~pos & (((st + S.t0) // self.tph) % 2 == 0)
            use = full & (calp & ~evp | neg_cal)
            sc.append(det[use]); yy.append(calp[use])
        th, f1 = best_threshold(np.concatenate(sc), np.concatenate(yy))
        self.thr_cache[key] = (th, f1); return th, f1

    def evaluate(self, split, w, tau, var, thr, href, min_ref, offset=0):
        rows = self.evaluate_splits(w, tau, var, thr, href, min_ref, offset)
        return rows[split]

    def evaluate_splits(self, w, tau, var, thr, href, min_ref, offset=0):
        rows = {'calibration': [], 'evaluation': []}
        for s, S in self.S.items():
            cs = self.cases[self.cases.series == s]
            st, alarm, score, det, full = run_variant(S, list(cs.itertuples()), w, tau, var, thr, href, min_ref, self.oracle, offset)
            for c in cs.itertuples():
                rows[c.split].append(case_metrics(st, alarm, score, w, c, S.t0, self.idx, self.n))
        return {k: np.array(v) for k, v in rows.items()}

def summarize(X, n_boot, seed):
    r = {k: X[:, i].mean() for i, k in enumerate(NAMES)}
    if n_boot:
        rng = np.random.default_rng(seed); B = rng.integers(0, len(X), (n_boot, len(X))); bm = X[B].mean(1)
        lo, hi = np.percentile(bm, [2.5, 97.5], 0)
        for i, k in enumerate(NAMES): r[k + '_lo'] = lo[i]; r[k + '_hi'] = hi[i]
    r['cases'] = len(X); return r

def git_commit(check_clean=True):
    root = Path(__file__).resolve().parents[2]
    c = subprocess.run(['git', '-C', str(root), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', '-C', str(root), 'status', '--porcelain', 'src'], capture_output=True, text=True).stdout.strip()
    if check_clean and dirty: sys.exit('There are uncommitted changes in src/: git commit before running.')
    return c

def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    c1 = sub.add_parser('calibrate'); c2 = sub.add_parser('evaluate')
    for c in (c1, c2):
        c.add_argument('--output', required=True); c.add_argument('--seed', type=int, default=20261208)
    c1.add_argument('--dataset', required=True); c1.add_argument('--prep', required=True); c1.add_argument('--split', required=True)
    c1.add_argument('--oracle-onset', action='store_true'); c1.add_argument('--ticks-per-hour', type=int, required=True)
    c1.add_argument('--windows', type=int, nargs='+', required=True); c1.add_argument('--taus', type=float, nargs='+', required=True)
    c1.add_argument('--href', type=int, required=True); c1.add_argument('--min-ref', type=int, required=True)
    c2.add_argument('--frozen', required=True); c2.add_argument('--n-boot', type=int, default=1000)
    a = ap.parse_args(); commit = git_commit(); t0 = time.perf_counter(); out = Path(a.output); out.mkdir(parents=True, exist_ok=True)
    if a.cmd == 'calibrate':
        D = Data(a.prep, a.split, a.oracle_onset, a.ticks_per_hour); rows = []
        for name, var in VARIANTS.items():
            for w, tau in itertools.product(a.windows, a.taus):
                t1 = time.perf_counter()
                thr, f1 = D.threshold(w, tau, var, a.href, a.min_ref)
                X = D.evaluate('calibration', w, tau, var, thr, a.href, a.min_ref)
                r = dict(dataset=a.dataset, variant=name, loc=var[0], acc=var[1], slide=var[2], excl=var[3], window=w, tau=tau,
                         threshold=thr, F1_calibration=f1, seconds=time.perf_counter() - t1, **summarize(X, 0, a.seed))
                rows.append(r); print(f"{name} w={w} tau={tau:g}: A@1={r['A@1']:.3f} first={r['A@1_first']:.3f} ({r['seconds']:.1f}s)", flush=True)
        R = pd.DataFrame(rows); R.to_csv(out / 'calibration_grid.csv', index=False)
        best = (R.sort_values(['A@1', 'A@3', 'AvgR', 'window', 'tau'], ascending=[False, False, True, True, True])
                 .groupby('variant', sort=False).head(1))
        best.to_csv(out / 'calibration_best_per_variant.csv', index=False)
        meta = dict(command=' '.join(sys.argv), commit=commit, config=vars(a), seconds=time.perf_counter() - t0,
                    peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, docstring=__doc__)
        (out / 'run_meta.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str))
    else:
        F = json.loads(Path(a.frozen).read_text()); rows = []
        for ds, spec in F['datasets'].items():
            D = Data(spec['prep'], spec['split'], spec['oracle_onset'], spec['ticks_per_hour'])
            for role, cfg in spec['configs'].items():
                var = tuple(VARIANTS[cfg['variant']]); t1 = time.perf_counter()
                X = D.evaluate('evaluation', cfg['window'], cfg['tau'], var, cfg['threshold'], spec['href'], spec['min_ref'])
                rows.append(dict(dataset=ds, role=role, **cfg, seconds=time.perf_counter() - t1, **summarize(X, a.n_boot, a.seed)))
                print(ds, role, cfg['variant'], f"A@1={rows[-1]['A@1']:.3f}", flush=True)
        pd.DataFrame(rows).to_csv(out / 'heldout_results.csv', index=False)
        meta = dict(command=' '.join(sys.argv), commit=commit, frozen=F, seconds=time.perf_counter() - t0,
                    peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20)
        (out / 'run_meta.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str))

if __name__ == '__main__':
    main()
