#!/usr/bin/env python3
"""Stage F, ShapleyIQ dataset: the ShapleyIQ (ShapleyValueRCA) and MicroRank methods from the official ShapleyIQ repository
(third_party/ShapleyIQ, github.com/lonyle/ShapleyIQ @ 8d964f6), plus count-based GambitRCA, on the 148 held-out scenarios.

Common protocol (no ADMXGB, no labels in the inputs):
  case = injection scenario; input = every trace in the scenario file (as the authors collected them);
  candidates = the 17 services in results/prep/shapleyiq/players.json; service score = maximum over its operations.
  ShapleyIQ: ShapleyValueRCA(using_cache=False).analyze_traces(traces, strategy='ave_by_prob') + contribution_to_prob
             (exactly the parameters of experiment_jaeger.get_evaluator).
  MicroRank (n_sigma=1, as in get_evaluator): root operation = the most frequent one in the scenario's traces;
             normal reference (mean/std of the root duration) = traces in traces/ without a scenario and with the same root
             (the same "normal" assumption as Stage B); trace_dict = scenario traces with that root + an equal number
             of normal traces with that root, sampled with a fixed seed. No normal traces with that root -> does not run
             (counts as a failure, rank n+1).
  GambitRCA-count: a_i = number of calls with latency > tau (50 ms) to service i over the whole scenario.
  Metrics: expected A@k with ties; multiple causes = mean per cause; bootstrap 95% CI over cases (1000).
"""
import os
import argparse, json, sys, time, resource, subprocess
from collections import Counter
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / 'shims'), str(ROOT / 'third_party/ShapleyIQ'), str(HERE)]
from rca4tracing.rca.shapley_value_rca import ShapleyValueRCA
from rca4tracing.rca.baselines.MicroRank import MicroRank
from rca4tracing.rca.utils import contribution_to_prob
from rca4tracing.datasources.logstore.log_service_client import LogServiceClient
from baselines_common import service_scores, case_row, summarize

p = argparse.ArgumentParser()
p.add_argument('--data', default=os.environ.get('SHAPLEYIQ_DATA', str(Path.home() / 'GambitRCA-dados/ShapleyIQ/data')))
p.add_argument('--prep', default='results/prep/shapleyiq'); p.add_argument('--raw', default='results/prep/shapleyiq_raw')
p.add_argument('--output', required=True); p.add_argument('--tau', type=float, default=50); p.add_argument('--seed', type=int, default=1)
p.add_argument('--which', default='evaluation', choices=['evaluation', 'calibration'])
SEL = set(os.environ['GAMBIT_METHODS'].split(',')) if os.environ.get('GAMBIT_METHODS') else None  # Stage T: run only these methods (memory per method)
def on(m): return SEL is None or m in SEL
a = p.parse_args(); out = Path(a.output); out.mkdir(parents=True, exist_ok=True); t00 = time.perf_counter()
commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
if subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', 'src'], capture_output=True, text=True).stdout.strip():
    sys.exit('There are uncommitted changes in src/: git commit before running.')
players = json.loads((Path(a.prep) / 'players.json').read_text())['shapleyiq']
cases = pd.read_csv(Path(a.prep) / 'cases.csv'); cases = cases[cases[a.which].astype(bool)]
sc = pd.read_csv(Path(a.raw) / 'scenarios.csv').set_index('scenario')
tr = pd.read_csv(Path(a.raw) / 'traces.csv.gz', dtype={'scenario': str})
pool_ids = tr[tr.scenario.isna()].trace_id.tolist()
D = Path(a.data); lsc = LogServiceClient()

def root_op(trace):
    roots, sd = lsc.build_span_tree(trace)
    if not roots: return None, None
    r = sd[roots[0]]; return f"{r['ServiceName']}:{r['OperationName']}", int(r['Duration'])

print('reading normal traces...', flush=True)
pool = {}
for tid in (pool_ids if on('MicroRank') else []):  # normal pool: MicroRank input only
    f = D / 'traces' / f'{tid}.json'
    if f.exists(): pool[tid] = json.load(open(f))
pool_root = {tid: root_op(t) for tid, t in pool.items()}
rng = np.random.default_rng(a.seed); rows = {m: [] for m in ['ShapleyIQ', 'MicroRank', 'GambitRCA-count']}; detail = []
timing = {m: 0.0 for m in rows}
for c in cases.itertuples():
    fname = sc.loc[c.case_id, 'file']; f = D / fname if (D / fname).exists() else D / '20220415' / fname
    tl = time.perf_counter(); traces = [json.loads(x['trace']) for x in json.load(open(f))]; tc = {'load': time.perf_counter() - tl}
    if on('ShapleyIQ'):
        # ShapleyIQ
        t = time.perf_counter()
        contrib = ShapleyValueRCA(using_cache=False).analyze_traces(traces, strategy='ave_by_prob')
        s_sv = service_scores(contribution_to_prob(contrib) if contrib and sum(contrib.values()) > 0 else {}, players)
        tc['ShapleyIQ'] = time.perf_counter() - t; timing['ShapleyIQ'] += tc['ShapleyIQ']
        rows['ShapleyIQ'].append(case_row(s_sv, c.root, players))
    # MicroRank
    R = None; status = 'skipped'; normal = []
    if on('MicroRank'):
        t = time.perf_counter(); status = 'ok'
        ro = [root_op(x) for x in traces]; cnt = Counter(r for r, _ in ro if r)
        R = cnt.most_common(1)[0][0] if cnt else None
        normal = [tid for tid, (r, _) in pool_root.items() if r == R]
        if R is None or len(normal) < 2:
            status = 'no_normal_reference'; s_mr = None
        else:
            durs = np.array([pool_root[tid][1] for tid in normal], float)
            stats = {R: {'MaxDuration': [durs.mean(), durs.std(), len(durs)]}}
            ab = {f'a{i}': x for i, (x, (r, _)) in enumerate(zip(traces, ro)) if r == R}
            pick = rng.choice(normal, size=min(len(ab), len(normal)), replace=False)
            td = dict(ab); td.update({f'n_{tid}': pool[tid] for tid in pick})
            mr = MicroRank(R, None, n_sigma=1); mr.get_data(td, stats); res = mr.run()
            if not res: status = 'one_class_empty'; s_mr = None
            else: s_mr = service_scores(res, players)
        tc['MicroRank'] = time.perf_counter() - t; timing['MicroRank'] += tc['MicroRank']
        rows['MicroRank'].append(case_row(s_mr, c.root, players, ok=s_mr is not None))
    # GambitRCA count
    if on('GambitRCA-count'):
        t = time.perf_counter(); cntv = {p_: 0 for p_ in players}
        for x in traces:
            for s in x:
                if s['serviceName'] in cntv and s['elapsed'] / 1000.0 > a.tau: cntv[s['serviceName']] += 1
        s_gc = np.array([cntv[p_] for p_ in players], float); tc['GambitRCA-count'] = time.perf_counter() - t; timing['GambitRCA-count'] += tc['GambitRCA-count']
        rows['GambitRCA-count'].append(case_row(s_gc, c.root, players))
    detail.append(dict(case_id=c.case_id, root=c.root, n_traces=len(traces), microrank_root=R, microrank_status=status,
                       microrank_normal_available=len(normal), **{f'sec_{k}': v for k, v in tc.items()}))
res = []
for m, r in rows.items():
    if not on(m): continue
    res.append(dict(dataset='shapleyiq', method=m, seconds_total=timing[m], **summarize(r)))
    pd.DataFrame(r, columns=['A@1', 'A@2', 'A@3', 'AvgR']).assign(case_id=cases.case_id.values, method=m).to_csv(out / f'cases_{m}.csv', index=False)
R_ = pd.DataFrame(res); R_.to_csv(out / 'summary.csv', index=False); pd.DataFrame(detail).to_csv(out / 'detail.csv', index=False)
(out / 'run_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, upstream='lonyle/ShapleyIQ@8d964f6',
    seconds=time.perf_counter() - t00, peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, doc=__doc__), indent=2, ensure_ascii=False))
print(R_.round(3).to_string())
