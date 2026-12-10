#!/usr/bin/env python3
"""Stage L: converts RCAEval traces.parquet (read-only) into pandas pickles with simple types, readable in all
three venvs. Runs in the third_party/.venv-rcaeval venv (pyarrow). Columns: trace_id, span_id, parent_id, service, op,
start_us, dur_us, status, trace_start_us; plus the case index results/L_rcaeval/cases.csv."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rcaeval_common import RAW, CONV, case_table
CONV.mkdir(parents=True, exist_ok=True); T = case_table(); T.to_csv(CONV.parent / 'cases.csv', index=False)
for c in T.itertuples():
    out = CONV / f'{c.case}.pkl'
    if out.exists(): continue
    t = pd.read_parquet(RAW / c.case / 'traces.parquet', columns=['traceID', 'spanID', 'parentSpanID', 'serviceName', 'operationName', 'startTime', 'duration', 'statusCode'])
    d = pd.DataFrame({'trace_id': t.traceID.astype(str).to_numpy(), 'span_id': t.spanID.astype(str).to_numpy(),
                      'parent_id': t.parentSpanID.fillna('').astype(str).to_numpy(), 'service': t.serviceName.astype(str).to_numpy(),
                      'op': t.operationName.fillna('').astype(str).to_numpy(), 'start_us': t.startTime.fillna(-1).astype('int64').to_numpy(),
                      'dur_us': t.duration.fillna(0).astype('int64').to_numpy(), 'status': t.statusCode.fillna(0).astype('int64').to_numpy()})
    d = d[d.start_us >= 0]; d['trace_start_us'] = d.groupby('trace_id').start_us.transform('min')
    d.to_pickle(out); print(c.case, len(d), flush=True)
print(T.groupby(['suite', 'system', 'split']).size())
