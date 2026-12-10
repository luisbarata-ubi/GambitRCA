#!/usr/bin/env python3
"""Stage Q: service→service call graphs from normal traffic only (incident intervals removed).
TraceRCA: calls of the file whose minute falls in no incident [start_tick, end_tick) of the 33 cases.
ShapleyIQ: only the traces of the normal pool (traces/ folder), without the scenario files. Usage: q_graphs_normal.py OUT"""
import os, json, sys
from collections import Counter
from pathlib import Path
import numpy as np, pandas as pd
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
X = pd.read_pickle('results/F2_sanity/tracerca/extract_full.pkl'); X = X[X.source.notna() & (X.source != X.target)]
C = pd.read_csv('results/prep/tracerca/cases.csv'); minute = (X.timestamp // 60000).to_numpy(); inc = np.zeros(len(X), bool)
for c in C.itertuples(): inc |= (minute >= c.start_tick) & (minute < c.end_tick)
N = X[~inc]; N.groupby(['source', 'target']).size().rename('calls').reset_index().to_csv(out / 'graph_normal_tracerca.csv', index=False)
print('tracerca: rows', len(X), 'excluded (incident)', int(inc.sum()))
D = Path(os.environ.get('SHAPLEYIQ_DATA', str(Path.home() / 'GambitRCA-dados/ShapleyIQ/data'))); E = Counter(); nt = 0
for f in (D / 'traces').glob('*.json'):
    t = json.load(open(f)); sv = {s['spanId']: s['serviceName'] for s in t}; nt += 1
    for s in t:
        p = sv.get(s.get('parentSpanId'))
        if p and p != s['serviceName']: E[(p, s['serviceName'])] += 1
pd.DataFrame([(a, b, n) for (a, b), n in E.items()], columns=['source', 'target', 'calls']).to_csv(out / 'graph_normal_shapleyiq.csv', index=False)
print('shapleyiq: normal traces', nt)
for ds in ['tracerca', 'shapleyiq']:
    A = pd.read_csv(f'results/K_error_analysis/graph_{ds}.csv'); A = A[A.source != A.target]; B = pd.read_csv(out / f'graph_normal_{ds}.csv')
    ea, eb = set(zip(A.source, A.target)), set(zip(B.source, B.target))
    print(ds, 'edges all', len(ea), 'normal', len(eb), 'incident only', len(ea - eb), 'normal only', len(eb - ea))
