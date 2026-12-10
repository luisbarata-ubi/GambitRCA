#!/usr/bin/env python3
"""Stage L: merges the test results (180 cases) and breaks them down by system, suite and fault type."""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rcaeval_common import summarize, COLS
d = Path(sys.argv[1])
G = pd.read_csv(d / 'gambit_test_cases.csv').assign(method='GambitRCA', status='ok')
B = pd.read_csv(d / 'baselines_test_cases.csv'); T = pd.read_csv(d / 'tracerca_test_cases.csv')
A = pd.concat([G, B, T], ignore_index=True); A.to_csv(d / 'test_all_cases.csv', index=False)
order = ['GambitRCA', 'ShapleyIQ', 'TraceRCA', 'MicroRank']; out = []
for by in [None, 'system', 'suite', 'fault']:
    keys = ['method'] + ([by] if by else [])
    for k, g in A.groupby(keys):
        k = k if isinstance(k, tuple) else (k,)
        out.append(dict(group=by or 'all', method=k[0], level=(k[1] if by else 'all'), **summarize(g[COLS].values)))
R = pd.DataFrame(out); R.to_csv(d / 'test_summary.csv', index=False)
pd.set_option('display.width', 250)
for by in ['all', 'system', 'suite', 'fault']:
    q = R[R.group == by]
    print(q.pivot_table(index='level', columns='method', values='A@1').reindex(columns=order).round(2).to_string(), '\n')
q = R[R.group == 'all'].set_index('method').loc[order]
print(q[['cases', 'A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'A@3_lo', 'A@3_hi', 'AvgR', 'AvgR_lo', 'AvgR_hi', 'Avg@5']].round(3).to_string())
print(A.groupby('method').status.value_counts().to_string())
