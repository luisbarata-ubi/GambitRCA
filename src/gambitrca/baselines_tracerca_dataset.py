#!/usr/bin/env python3
"""Stage F, TraceRCA dataset: ShapleyIQ (ShapleyValueRCA) and MicroRank from the official ShapleyIQ repository
(third_party/ShapleyIQ @ 8d964f6) and count-based GambitRCA, on the 17 held-out incidents (Stage C split).

Adaptation (the TraceRCA file has no span_id/parent_id and no operation name):
  each row (call source->target) becomes a span with serviceName = rpc = target, timestamp/elapsed in µs;
  parent = the most recent call of the same trace whose target = the call's source, source != target, whose interval
  [ts, ts+latency] contains it (the same reconstruction as Stage I improvement 5); the entry call (empty source)
  is the root; calls with no parent found hang from the trace root. Latency has 1 ms resolution and there are
  0 ms calls: to avoid dividing by zero in ShapleyValueRCA (split_timelines), the minimum duration is 1 µs.
Common protocol: case = incident; input = every trace starting in [onset, end) of the incident (no ADMXGB,
  no labels); candidates = 13 services; service score = maximum over its operations.
  ShapleyIQ: analyze_traces(traces, strategy='ave_by_prob') + contribution_to_prob.
  MicroRank (n_sigma=1): root = most frequent entry operation in the incident; normal reference = traces with that root
    in the hour before the incident, up to 5 min before the onset ([onset-60, onset-5) min, no labels used);
    trace_dict = incident traces + an equal number of reference traces (fixed seed).
  GambitRCA-count: a_i = number of calls to i with latency > tau during the incident.
Read-only access to ~/GambitRCA-dados.
"""
import argparse, os, json, sys, time, resource, subprocess
from collections import Counter
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / 'shims'), str(ROOT / 'third_party/ShapleyIQ'), str(HERE)]
from rca4tracing.rca.shapley_value_rca import ShapleyValueRCA
from rca4tracing.rca.baselines.MicroRank import MicroRank
from rca4tracing.rca.utils import contribution_to_prob
from baselines_common import service_scores, case_row, summarize

p = argparse.ArgumentParser()
p.add_argument('--input', default=str(Path.home() / 'GambitRCA-dados/art3_rca_all_datase.csv'))
p.add_argument('--prep', default='results/prep/tracerca'); p.add_argument('--split', default='results/C_protocol/split_tracerca/split.csv')
p.add_argument('--output', required=True); p.add_argument('--tau', type=float, default=50); p.add_argument('--seed', type=int, default=1)
p.add_argument('--ref-before', type=int, default=60); p.add_argument('--ref-gap', type=int, default=5)
p.add_argument('--chunksize', type=int, default=5_000_000); p.add_argument('--which', default='evaluation', choices=['evaluation', 'calibration'])
SEL = set(os.environ['GAMBIT_METHODS'].split(',')) if os.environ.get('GAMBIT_METHODS') else None  # Stage T: run only these methods (memory per method)
def on(m): return SEL is None or m in SEL
a = p.parse_args(); out = Path(a.output); out.mkdir(parents=True, exist_ok=True); t00 = time.perf_counter()
commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
if subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', 'src'], capture_output=True, text=True).stdout.strip():
    sys.exit('There are uncommitted changes in src/: git commit before running.')
players = json.loads((Path(a.prep) / 'players.json').read_text())['tracerca']
sp = pd.read_csv(a.split, dtype={'case_id': str}); ev = set(sp.case_id[sp.split == a.which])
cases = pd.read_csv(Path(a.prep) / 'cases.csv', dtype={'case_id': str}); cases = cases[cases.case_id.isin(ev)]
# minutes needed
need = set()
for c in cases.itertuples():
    need.update(range(c.start_tick - a.ref_before, c.end_tick))
cache = out / 'extract.pkl'
if cache.exists(): X = pd.read_pickle(cache)
else:
    parts = []
    for d in pd.read_csv(a.input, usecols=['trace_id', 'timestamp', 'latency', 'source', 'target'], chunksize=a.chunksize,
                         dtype={'trace_id': str, 'source': str, 'target': str}):
        m = (d.timestamp // 60000).isin(need); parts.append(d[m])
    X = pd.concat(parts, ignore_index=True); X.to_pickle(cache)
t_extract = time.perf_counter() - t00
X = X[X.latency >= 0].reset_index(drop=True); X['rid'] = np.arange(len(X))
# parent reconstruction (as in Stage I)
par = X[(X.source != X.target) & X.target.notna()][['trace_id', 'timestamp', 'latency', 'target', 'rid']]
par = par.rename(columns={'target': 'svc', 'timestamp': 'ts_p', 'latency': 'lat_p', 'rid': 'pid'}).sort_values('ts_p')
ch = X[X.source.notna()][['trace_id', 'timestamp', 'source', 'rid']].rename(columns={'source': 'svc'}).sort_values('timestamp')
mm = pd.merge_asof(ch, par, left_on='timestamp', right_on='ts_p', by=['trace_id', 'svc'], direction='backward')
mm = mm[mm.pid.notna() & (mm.timestamp <= mm.ts_p + mm.lat_p) & (mm.pid != mm.rid)]
X['parent'] = X.rid.map(mm.set_index('rid').pid)
entry = X[X.source.isna()].groupby('trace_id').rid.min()
X['entry'] = X.trace_id.map(entry)
X['parent'] = np.where(X.source.isna(), -1, np.where(X.parent.notna(), X.parent, X.entry.fillna(-1))).astype(np.int64)
X['tstart'] = X.trace_id.map(X.groupby('trace_id').timestamp.min())
link_stats = dict(rows=len(X), matched_parent=int(len(mm)), entry_rows=int(X.source.isna().sum()))

def to_traces(df):
    tr = {}
    for tid, g in df.groupby('trace_id', sort=False):
        tr[tid] = [dict(spanId=str(r.rid), parentSpanId=(str(r.parent) if r.parent >= 0 else f'root-{tid}'),
                        serviceName=r.target, rpc=r.target, timestamp=int(r.timestamp * 1000), elapsed=max(int(r.latency * 1000), 1))
                   for r in g.itertuples()]
    return tr
def root_of(trace):
    for s in trace:
        if s['parentSpanId'].startswith('root-'): return f"{s['serviceName']}:{s['rpc']}", s['elapsed']
    return None, None

rng = np.random.default_rng(a.seed); rows = {m: [] for m in ['ShapleyIQ', 'MicroRank', 'GambitRCA-count']}
timing = {m: 0.0 for m in rows}; detail = []
for c in cases.itertuples():
    s0, s1 = c.start_tick * 60000, c.end_tick * 60000
    inc = X[(X.tstart >= s0) & (X.tstart < s1)]
    ref = X[(X.tstart >= s0 - a.ref_before * 60000) & (X.tstart < s0 - a.ref_gap * 60000)]
    tl = time.perf_counter(); T = to_traces(inc); traces = list(T.values()); tc = {'load': time.perf_counter() - tl}
    if on('ShapleyIQ'):
        t = time.perf_counter()
        contrib = ShapleyValueRCA(using_cache=False).analyze_traces(traces, strategy='ave_by_prob')
        s_sv = service_scores(contribution_to_prob(contrib) if contrib and sum(contrib.values()) > 0 else {}, players)
        tc['ShapleyIQ'] = time.perf_counter() - t; timing['ShapleyIQ'] += tc['ShapleyIQ']; rows['ShapleyIQ'].append(case_row(s_sv, c.root, players))
    R = None; status = 'skipped'; Tn = {}
    if on('MicroRank'):
        t = time.perf_counter(); status = 'ok'
        ro = {tid: root_of(tr) for tid, tr in T.items()}; cnt = Counter(r for r, _ in ro.values() if r)
        R = cnt.most_common(1)[0][0] if cnt else None
        Tn = to_traces(ref); rn = {tid: root_of(tr) for tid, tr in Tn.items()}; normal = [tid for tid, (r, _) in rn.items() if r == R]
        if R is None or len(normal) < 2: status = 'no_normal_reference'; s_mr = None
        else:
            durs = np.array([rn[tid][1] for tid in normal], float)
            stats = {R: {'MaxDuration': [durs.mean(), durs.std(), len(durs)]}}
            ab = {f'a_{tid}': tr for tid, tr in T.items() if ro[tid][0] == R}
            pick = rng.choice(normal, size=min(len(ab), len(normal)), replace=False)
            td = dict(ab); td.update({f'n_{tid}': Tn[tid] for tid in pick})
            res = MicroRank(R, None, n_sigma=1); res.get_data(td, stats); res = res.run()
            if not res: status = 'one_class_empty'; s_mr = None
            else: s_mr = service_scores(res, players)
        tc['MicroRank'] = time.perf_counter() - t; timing['MicroRank'] += tc['MicroRank']; rows['MicroRank'].append(case_row(s_mr, c.root, players, ok=s_mr is not None))
    t = time.perf_counter()
    if on('GambitRCA-count'):
        v = inc[inc.latency > a.tau].target.value_counts(); s_gc = np.array([v.get(p_, 0) for p_ in players], float)
        tc['GambitRCA-count'] = time.perf_counter() - t; timing['GambitRCA-count'] += tc['GambitRCA-count']; rows['GambitRCA-count'].append(case_row(s_gc, c.root, players))
    detail.append(dict(case_id=c.case_id, root=c.root, n_traces=len(T), n_ref_traces=len(Tn), microrank_root=R, microrank_status=status, **{f'sec_{k}': v for k, v in tc.items()}))
    print(c.case_id, c.root, len(T), status, flush=True)
res = []
for m, r in rows.items():
    if not on(m): continue
    res.append(dict(dataset='tracerca', method=m, seconds_total=timing[m], **summarize(r)))
    pd.DataFrame(r, columns=['A@1', 'A@2', 'A@3', 'AvgR']).assign(case_id=cases.case_id.values, method=m).to_csv(out / f'cases_{m}.csv', index=False)
R_ = pd.DataFrame(res); R_.to_csv(out / 'summary.csv', index=False); pd.DataFrame(detail).to_csv(out / 'detail.csv', index=False)
(out / 'run_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, upstream='lonyle/ShapleyIQ@8d964f6',
    extract_seconds=t_extract, link_stats=link_stats, seconds=time.perf_counter() - t00,
    peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, doc=__doc__), indent=2, ensure_ascii=False))
print(R_.round(3).to_string())
