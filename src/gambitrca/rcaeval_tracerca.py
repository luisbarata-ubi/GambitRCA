#!/usr/bin/env python3
"""Stage L: TraceRCA (NetManAIOps/TraceRCA@b9087c7) on RCAEval, following frozen/PROTOCOL_L_RCAEval.md.
Runs in the third_party/.venv-tracerca venv. Usage: rcaeval_tracerca.py OUT SPLIT"""
import json, sys, time, subprocess
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'third_party/TraceRCA'), str(HERE)]
from loguru import logger; logger.remove()
from run_selecting_features import stderr_criteria
from run_anomaly_detection_invo import anomaly_detection_3sigma
from run_localization_association_rule_mining_20210516 import TraceRCA
from rcaeval_common import CONV, metrics, summarize, COLS
out = Path(sys.argv[1]); split = sys.argv[2]; out.mkdir(parents=True, exist_ok=True); t00 = time.perf_counter()
if subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', 'src'], capture_output=True, text=True).stdout.strip(): sys.exit('commit first')
commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
FEATS = ['latency', 'http_status']; FORBID = frozenset({'gateway', '<entry>'})
def invocations(d):
    par = d.drop_duplicates('span_id').set_index('span_id').service  # some cases have repeated span_id values
    src = d.parent_id.map(par).fillna('<entry>')
    st = np.where((d.status == 0) | ((d.status >= 200) & (d.status < 300)), 2, 5)
    x = pd.DataFrame({'trace_id': d.trace_id.values, 'source': src.values, 'target': d.service.values, 'latency': d.dur_us.values / 1000.0, 'http_status': st})
    return x[x.source != x.target]
T = pd.read_csv(CONV.parent / 'cases.csv'); T = T[T.split == split]; rows = []
for c in T.itertuples():
    d = pd.read_pickle(CONV / f'{c.case}.pkl'); inj = c.inject_s * 1_000_000; players = sorted(d.service.unique())
    X = invocations(d)
    m = (d.loc[X.index, "trace_start_us"] >= inj).values; inc, hist = X[m], X[~m]
    t = time.perf_counter(); status = 'ok'; s = None
    try:
        a = inc.set_index(['source', 'target'], drop=False).sort_index(); h = hist.set_index(['source', 'target'], drop=False).sort_index()
        hg = {k: g for k, g in h.groupby(level=[0, 1])}; ig = {k: g for k, g in a.groupby(level=[0, 1])}; useful, cache = {}, {}
        for k in set(hg) & set(ig):
            for f in FEATS:
                ref = hg[k][f].values.astype(float)
                cache[f"reference-{k[0]}-{k[1]}-{f}-mean-variance"] = {'mean': ref.mean(), 'std': max(ref.std(), 0.1)}
                if stderr_criteria(np.sort(ig[k][f].values.astype(float)), np.sort(ref), 3): useful.setdefault(k, []).append(f)
        df = anomaly_detection_3sigma(a.copy(), 'predict', None, useful, cache).reset_index(drop=True)
        if int(df.groupby('trace_id').predict.max().sum()) == 0: status = 'no_abnormal_trace'
        else:
            ret = TraceRCA()(df, min_support_rate=0.1, k=100, predict_column='predict', quiet=True, forbidden_names=FORBID, enable_PRFL=False)
            if not ret: status = 'no_frequent_pattern'
            else:
                pos = {p: i for i, p in enumerate(ret)}; s = np.array([len(ret) - pos[p] if p in pos else 0 for p in players], float)
    except Exception as e: status = f'error:{type(e).__name__}'
    rows.append(dict(case=c.case, suite=c.suite, system=c.system, fault=c.fault, root=c.root, method='TraceRCA', status=status,
                     seconds=time.perf_counter() - t, **dict(zip(COLS, metrics(s, players, c.root)))))
    print(c.case, rows[-1]['A@1'], status, flush=True)
R_ = pd.DataFrame(rows); R_.to_csv(out / f'tracerca_{split}_cases.csv', index=False)
S = pd.DataFrame([dict(method='TraceRCA', **summarize(R_[COLS].values))]); S.to_csv(out / f'tracerca_{split}_summary.csv', index=False)
(out / f'tracerca_{split}_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, seconds=time.perf_counter() - t00), indent=2))
print(R_.status.value_counts().to_string()); print(S[['cases', 'A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'AvgR', 'Avg@5']].round(3).to_string())
