#!/usr/bin/env python3
"""Stage F2 (diagnostic): why TraceRCA (NetManAIOps/TraceRCA@b9087c7) scores below its published value
(A@1 0.88 on subject B of Table II of the IWQoS'21 paper, which GambitRCA cites) on the TraceRCA dataset.
Runs in the third_party/.venv-tracerca venv. Variants (all with the authors' code; only the input/thresholds change):
  F      : Stage F protocol (history [onset-60, onset-5) min; FISHER=3 from the Makefile; own detection).
  delta01: F with delta_fs = 0.1 (the paper's default, Sec. III-B) instead of FISHER=3 from the Makefile.
  slot   : history as in the paper: last slot of equal length [onset-5, onset) min + the same slot of the previous day,
           excluding the windows of all known incidents (the paper excludes "known previous faulty durations").
  slot01 : slot + delta_fs = 0.1 (closest to the paper's protocol).
  oracle_trace : predict = trace label (maximum of the anomaly column in the trace) on every invocation of the trace.
  oracle : perfect invocation-level detection: predict = the row's anomaly column (the authors' label).
  oracle_test80: oracle, only on the 80% test traces (the paper uses 20% to train the supervised methods), seed 0.
Cases: the 33 incidents (and the subset of the 17 held-out ones). Metrics as in Stage F.
TraceRCA does not use span_id or the call tree (only source->target pairs and the sets of services per trace),
so the Stage F tree reconstruction does not affect it."""
import json, sys, time, subprocess
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'third_party/TraceRCA'), str(HERE)]
from loguru import logger; logger.remove()
from run_selecting_features import stderr_criteria
from run_anomaly_detection_invo import anomaly_detection_3sigma
from run_localization_association_rule_mining_20210516 import TraceRCA
from baselines_common import case_row, summarize
FEATS = ['latency', 'http_status']; FORBID = frozenset({'gateway', '<entry>'})
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); t00 = time.perf_counter()
if subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', 'src'], capture_output=True, text=True).stdout.strip():
    sys.exit('commit first')
commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()

def localize(df, players):
    df = df.reset_index(drop=True)
    if int(df.groupby('trace_id').predict.max().sum()) == 0: return None, 'no_abnormal_trace'
    try: ret = TraceRCA()(df, min_support_rate=0.1, k=100, predict_column='predict', quiet=True, forbidden_names=FORBID, enable_PRFL=False)
    except Exception as e: return None, f'error:{type(e).__name__}'
    if not ret: return None, 'no_frequent_pattern'
    pos = {s: i for i, s in enumerate(ret)}
    return np.array([len(ret) - pos[p] if p in pos else 0 for p in players], float), 'ok'

def detect(inc, hist, delta):
    inc = inc.set_index(['source', 'target'], drop=False).sort_index(); hist = hist.set_index(['source', 'target'], drop=False).sort_index()
    hg = {k: g for k, g in hist.groupby(level=[0, 1])}; ig = {k: g for k, g in inc.groupby(level=[0, 1])}
    useful, cache = {}, {}
    for k in set(hg) & set(ig):
        for f in FEATS:
            ref = hg[k][f].values.astype(float)
            cache[f"reference-{k[0]}-{k[1]}-{f}-mean-variance"] = {'mean': ref.mean(), 'std': max(ref.std(), 0.1)}
            if stderr_criteria(np.sort(ig[k][f].values.astype(float)), np.sort(ref), delta): useful.setdefault(k, []).append(f)
    return anomaly_detection_3sigma(inc.copy(), 'predict', None, useful, cache)

players = json.loads(Path('results/prep/tracerca/players.json').read_text())['tracerca']
sp = pd.read_csv('results/C_protocol/split_tracerca/split.csv', dtype={'case_id': str}); ev = set(sp.case_id[sp.split == 'evaluation'])
cases = pd.read_csv('results/prep/tracerca/cases.csv', dtype={'case_id': str})
need = set()
for c in cases.itertuples():
    need.update(range(c.start_tick - 60, c.end_tick)); need.update(range(c.start_tick - 1440 - 5, c.start_tick - 1440))
cache_f = out / 'extract_full.pkl'
if cache_f.exists(): X = pd.read_pickle(cache_f)
else:
    parts = []
    for d in pd.read_csv(str(Path.home() / 'GambitRCA-dados/art3_rca_all_datase.csv'), usecols=['trace_id', 'timestamp', 'latency', 'succ', 'source', 'target', 'anomaly'],
                         dtype={'trace_id': str, 'source': str, 'target': str}, chunksize=5_000_000):
        parts.append(d[(d.timestamp // 60000).isin(need)])
    X = pd.concat(parts, ignore_index=True); X.to_pickle(cache_f)
X = X[X.latency >= 0].copy(); X['source'] = X.source.fillna('<entry>'); X = X[X.source != X.target]
X['tstart'] = X.trace_id.map(X.groupby('trace_id').timestamp.min())
X['http_status'] = np.where(X.succ.astype(str).str.lower().isin(['true', '1', '1.0']), 2, 5)
X['trace_anom'] = X.trace_id.map(X.groupby('trace_id').anomaly.max())
faulty = [(c.start_tick * 60000, c.end_tick * 60000) for c in cases.itertuples()]
def not_faulty(df):
    m = np.ones(len(df), bool)
    for a, b in faulty: m &= ~((df.tstart >= a) & (df.tstart < b)).values
    return df[m]
cols = ['trace_id', 'source', 'target', 'latency', 'http_status']
rng = np.random.default_rng(0)
V = ['F', 'delta01', 'slot', 'slot01', 'oracle_trace', 'oracle', 'oracle_test80']; rows = {v: [] for v in V}; det = []
for c in cases.itertuples():
    s0, s1 = c.start_tick * 60000, c.end_tick * 60000
    inc = X[(X.tstart >= s0) & (X.tstart < s1)]
    hF = X[(X.tstart >= s0 - 3600000) & (X.tstart < s0 - 300000)]
    hS = not_faulty(X[((X.tstart >= s0 - 300000) & (X.tstart < s0)) | ((X.tstart >= s0 - 86400000 - 300000) & (X.tstart < s0 - 86400000))])
    r = dict(case_id=c.case_id, root=c.root, evaluation=c.case_id in ev, n_traces=inc.trace_id.nunique(),
             label_abnormal_traces=int(inc.groupby('trace_id').trace_anom.max().sum()), hist_slot_traces=hS.trace_id.nunique())
    for v, h, dl in [('F', hF, 3), ('delta01', hF, 0.1), ('slot', hS, 3), ('slot01', hS, 0.1)]:
        df = detect(inc[cols], h[cols], dl); s, st = localize(df, players)
        r[f'{v}_status'] = st; r[f'{v}_det_abnormal'] = int(df.groupby('trace_id').predict.max().sum())
        rows[v].append(case_row(s, c.root, players, ok=s is not None))
    o = inc[cols + ['trace_anom']].rename(columns={'trace_anom': 'predict'})
    s, st = localize(o, players); r['oracle_trace_status'] = st; rows['oracle_trace'].append(case_row(s, c.root, players, ok=s is not None))
    o = inc[cols + ['anomaly']].rename(columns={'anomaly': 'predict'})
    s, st = localize(o, players); r['oracle_status'] = st; rows['oracle'].append(case_row(s, c.root, players, ok=s is not None))
    tids = o.trace_id.unique(); keep = set(rng.choice(tids, size=int(round(0.8 * len(tids))), replace=False))
    s, st = localize(o[o.trace_id.isin(keep)], players); r['oracle_test80_status'] = st
    rows['oracle_test80'].append(case_row(s, c.root, players, ok=s is not None))
    det.append(r); print(r, flush=True)
D = pd.DataFrame(det); D.to_csv(out / 'detail.csv', index=False); res = []
evm = D.evaluation.values
for v in V:
    A = np.array(rows[v])
    res.append(dict(variant=v, subset='all33', **summarize(A)))
    res.append(dict(variant=v, subset='eval17', **summarize(A[evm])))
    pd.DataFrame(A, columns=['A@1', 'A@2', 'A@3', 'AvgR']).assign(case_id=D.case_id).to_csv(out / f'cases_{v}.csv', index=False)
R = pd.DataFrame(res); R.to_csv(out / 'summary.csv', index=False)
(out / 'run_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, seconds=time.perf_counter() - t00, doc=__doc__), indent=2, ensure_ascii=False))
print(R[['variant', 'subset', 'cases', 'A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'AvgR']].round(3).to_string())
