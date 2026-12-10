#!/usr/bin/env python3
"""Stage F2 (diagnostic): MicroRank on the ShapleyIQ dataset as close as possible to the protocol of the ShapleyIQ repository
(experiment_jaeger.get_evaluator -> Evaluator -> RunRCA.run_MicroRank, with RCADataJaeger.get_traces).
Their protocol (code read in third_party/ShapleyIQ @ 8d964f6):
  - abnormal traces = Jaeger traces through the injected service with duration >= injected delay (minDuration);
  - normal traces   = Jaeger traces through the injected service with duration < delay (maxDuration), in the same window
    (look_back = 15+20+30·n+60 s); i.e. the normal/abnormal split uses the injected service (label);
  - root statistics (MaxDuration): mean/std of the 5 s series of the root operation in that window (Prometheus/Trace2Metric);
  - root_id = root of the first abnormal trace; n_sigma = 1; evaluation: ranked list of operations, deduplicated by service
    (operation_to_service), top-k hit if the root is among the first k services.
What the published dataset lacks: the normal traces of the window (only the abnormal ones were recorded, filtered by
minDuration) and the 5 s series. Approximation:
  normal = pool traces (no scenario) through the injected service with every span of that service < delay;
  1:1 sample with the abnormal ones (seed 1) or all; statistics = mean/std of the durations of the root root_id over
  normal ∪ abnormal traces (their series also includes the abnormal period).
"""
import os
import json, sys, time, subprocess
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / 'shims'), str(ROOT / 'third_party/ShapleyIQ'), str(HERE)]
from rca4tracing.rca.baselines.MicroRank import MicroRank
def operation_to_service(rca_result):  # verbatim copy from rca4tracing/rca/experiment/evaluator.py (which imports matplotlib)
    rca_services = [item.split(':')[0] for item in rca_result]
    dedup_result = []
    for service in rca_services:
        if service not in dedup_result:
            dedup_result.append(service)
    return dedup_result
from rca4tracing.datasources.logstore.log_service_client import LogServiceClient
from baselines_common import case_row, summarize
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); t00 = time.perf_counter()
if subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', 'src'], capture_output=True, text=True).stdout.strip(): sys.exit('commit first')
commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
D = Path(os.environ.get('SHAPLEYIQ_DATA', str(Path.home() / 'GambitRCA-dados/ShapleyIQ/data')))
players = json.loads(Path('results/prep/shapleyiq/players.json').read_text())['shapleyiq']
cases = pd.read_csv('results/prep/shapleyiq/cases.csv'); cases = cases[cases.evaluation.astype(bool)]
sc = pd.read_csv('results/prep/shapleyiq_raw/scenarios.csv').set_index('scenario')
tr = pd.read_csv('results/prep/shapleyiq_raw/traces.csv.gz', dtype={'scenario': str})
lsc = LogServiceClient()
def root_of(t):
    roots, sd = lsc.build_span_tree(t)
    if not roots: return None, None
    r = sd[roots[0]]; return f"{r['ServiceName']}:{r['OperationName']}", int(r['Duration'])
pool = {}
for tid in tr[tr.scenario.isna()].trace_id:
    f = D / 'traces' / f'{tid}.json'
    if f.exists(): pool[tid] = json.load(open(f))
pool_root = {k: root_of(t) for k, t in pool.items()}
pool_svc_max = {k: {} for k in pool}
for k, t in pool.items():
    for s in t: pool_svc_max[k][s['serviceName']] = max(pool_svc_max[k].get(s['serviceName'], 0), s['elapsed'])
rng = np.random.default_rng(1); V = ['oracle_1to1', 'oracle_all']; rows = {v: [] for v in V}; theirs = {v: [] for v in V}; det = []
for c in cases.itertuples():
    row = sc.loc[c.case_id]; f = D / row.file if (D / row.file).exists() else D / '20220415' / row.file
    ab = [json.loads(x['trace']) for x in json.load(open(f))]
    roots = [str(x) for x in str(c.root).split('|')]; delay_us = min(float(x) for x in str(row.delay_ms).split('|')) * 1000
    R = next((root_of(t)[0] for t in ab if root_of(t)[0]), None)
    normal = [k for k in pool if all(k2 in pool_svc_max[k] and pool_svc_max[k][k2] < delay_us for k2 in roots)]
    r = dict(case_id=c.case_id, root=c.root, n_abnormal=len(ab), normal_available=len(normal), root_id=R)
    for v in V:
        pick = normal if v == 'oracle_all' else list(rng.choice(normal, size=min(len(ab), len(normal)), replace=False)) if normal else []
        td = {f'a{i}': t for i, t in enumerate(ab)}; td.update({f'n_{k}': pool[k] for k in pick})
        durs = [d for t in td.values() for (rr, d) in [root_of(t)] if rr == R]
        res = {}
        if R and len(durs) >= 2 and pick:
            mr = MicroRank(R, None, n_sigma=1); mr.get_data(td, {R: {'MaxDuration': [np.mean(durs), np.std(durs), len(durs)]}}); res = mr.run() or {}
        st = 'ok' if res else ('no_normal' if not pick else 'one_class_empty')
        loc = operation_to_service(res) if res else []
        theirs[v].append([float(set(roots).issubset(set(loc[:k]))) for k in (1, 2, 3)])
        sc_ = np.array([0.0] * len(players))
        if res:
            for i, p in enumerate(players):
                if p in loc: sc_[i] = len(loc) - loc.index(p)
        rows[v].append(case_row(sc_ if res else None, c.root, players, ok=bool(res)))
        r[f'{v}_status'] = st; r[f'{v}_n_normal'] = len(pick)
    det.append(r)
Dd = pd.DataFrame(det); Dd.to_csv(out / 'detail.csv', index=False); res = []
for v in V:
    s = summarize(rows[v]); T = np.array(theirs[v]).mean(0)
    res.append(dict(variant=v, **s, theirs_top1=T[0], theirs_top2=T[1], theirs_top3=T[2], ran=int((Dd[f'{v}_status'] == 'ok').sum())))
Rr = pd.DataFrame(res); Rr.to_csv(out / 'summary.csv', index=False)
(out / 'run_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, seconds=time.perf_counter() - t00, doc=__doc__), indent=2, ensure_ascii=False))
print(Rr[['variant', 'cases', 'ran', 'A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'theirs_top1', 'theirs_top3']].round(3).to_string())
for v in V: print(Dd[f'{v}_status'].value_counts().to_dict())
