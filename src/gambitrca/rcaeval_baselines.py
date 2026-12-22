#!/usr/bin/env python3
"""Stage L: ShapleyIQ and MicroRank (lonyle/ShapleyIQ@8d964f6) on RCAEval, following frozen/PROTOCOL_L_RCAEval.md.
Usage: rcaeval_baselines.py OUT SPLIT (calibration|test)"""
import os, json, sys, time
from collections import Counter
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / 'shims'), str(ROOT / 'third_party/ShapleyIQ'), str(HERE)]
from rca4tracing.rca.shapley_value_rca import ShapleyValueRCA
from rca4tracing.rca.baselines.MicroRank import MicroRank
from rca4tracing.rca.utils import contribution_to_prob
from rca4tracing.datasources.logstore.log_service_client import LogServiceClient
from rcaeval_common import CONV, metrics, summarize, COLS
import improvements as I
out = Path(sys.argv[1]); split = sys.argv[2]; out.mkdir(parents=True, exist_ok=True); commit = I.git_commit(); t00 = time.perf_counter()
lsc = LogServiceClient(); CAP = 2000
SEL = set(os.environ['GAMBIT_METHODS'].split(',')) if os.environ.get('GAMBIT_METHODS') else None  # Stage T: run only these methods (memory per method)
def on(m): return SEL is None or m in SEL


def traces_of(df):
    out = {}
    for tid, g in df.groupby('trace_id', sort=False):
        out[tid] = [dict(spanId=r.span_id, parentSpanId=r.parent_id, serviceName=r.service, rpc=r.op or r.service,
                         timestamp=int(r.start_us), elapsed=max(int(r.dur_us), 1)) for r in g.itertuples()]
    return out
def root_of(tr):
    try:
        roots, sd = lsc.build_span_tree(tr)
    except Exception: return None, None
    if not roots: return None, None
    r = sd[roots[0]]; return f"{r['ServiceName']}:{r['OperationName']}", int(r['Duration'])
def svc_scores(op, players):
    s = {p: 0.0 for p in players}
    for k, v in (op or {}).items():
        p = str(k).split(':')[0]
        if p in s and v is not None and np.isfinite(v): s[p] = max(s[p], float(v))
    return np.array([s[p] for p in players])

T = pd.read_csv(CONV.parent / 'cases.csv'); T = T[T.split == split]; rows = []
for c in T.itertuples():
    d = pd.read_pickle(CONV / f'{c.case}.pkl'); inj = c.inject_s * 1_000_000; players = sorted(d.service.unique())
    inc_ids = d.loc[d.trace_start_us >= inj, 'trace_id'].unique(); pre_ids = d.loc[d.trace_start_us < inj, 'trace_id'].unique()
    rng0 = np.random.default_rng(0); pick = rng0.choice(inc_ids, size=min(CAP, len(inc_ids)), replace=False) if len(inc_ids) else []
    TI = traces_of(d[d.trace_id.isin(set(pick))])
    if on('ShapleyIQ'):
        t = time.perf_counter(); status = 'ok'
        try:
            contrib = ShapleyValueRCA(using_cache=False).analyze_traces(list(TI.values()), strategy='ave_by_prob')
            s = svc_scores(contribution_to_prob(contrib) if contrib and sum(contrib.values()) > 0 else {}, players)
        except Exception as e:
            s = None; status = f'error:{type(e).__name__}'
        rows.append(dict(case=c.case, suite=c.suite, system=c.system, fault=c.fault, root=c.root, method='ShapleyIQ', status=status,
                         seconds=time.perf_counter() - t, **dict(zip(COLS, metrics(s, players, c.root)))))
    if on('MicroRank'):
        t = time.perf_counter(); status = 'ok'; s = None
        ro = {k: root_of(v) for k, v in TI.items()}; cnt = Counter(r for r, _ in ro.values() if r); R = cnt.most_common(1)[0][0] if cnt else None
        rng1 = np.random.default_rng(1)
        pre_pick = rng1.choice(pre_ids, size=min(4 * CAP, len(pre_ids)), replace=False) if len(pre_ids) else []
        TN = traces_of(d[d.trace_id.isin(set(pre_pick))]); rn = {k: root_of(v) for k, v in TN.items()}
        normal = [k for k, (r, _) in rn.items() if r == R]
        if R is None or len(normal) < 2: status = 'no_normal_reference'
        else:
            durs = np.array([rn[k][1] for k in normal], float)
            ab = {f'a_{k}': v for k, v in TI.items() if ro[k][0] == R}
            nk = rng1.choice(normal, size=min(len(ab), len(normal), CAP), replace=False)
            td = dict(ab); td.update({f'n_{k}': TN[k] for k in nk})
            try:
                mr = MicroRank(R, None, n_sigma=1); mr.get_data(td, {R: {'MaxDuration': [durs.mean(), durs.std(), len(durs)]}}); res = mr.run()
                if res: s = svc_scores(res, players)
                else: status = 'one_class_empty'
            except Exception as e: status = f'error:{type(e).__name__}'
        rows.append(dict(case=c.case, suite=c.suite, system=c.system, fault=c.fault, root=c.root, method='MicroRank', status=status,
                         seconds=time.perf_counter() - t, **dict(zip(COLS, metrics(s, players, c.root)))))
    print(c.case, [(r['method'], r['A@1'], r['status']) for r in rows if r['case'] == c.case], flush=True)
R_ = pd.DataFrame(rows); R_.to_csv(out / f'baselines_{split}_cases.csv', index=False)
S = pd.DataFrame([dict(method=m, **summarize(g[COLS].values)) for m, g in R_.groupby('method')]); S.to_csv(out / f'baselines_{split}_summary.csv', index=False)
(out / f'baselines_{split}_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, seconds=time.perf_counter() - t00), indent=2))
print(S[['method', 'cases', 'A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'AvgR', 'Avg@5']].round(3).to_string())
