#!/usr/bin/env python3
"""Stage K: service→service call graphs (no labels), with the number of calls per edge.
TraceRCA: source→target pairs of the file (rows extracted in Stage F2), without self-calls or entry calls.
ShapleyIQ: parent span → child span over all traces (scenarios + pool) of the published dataset."""
import os
import json, sys
from collections import Counter
from pathlib import Path
import pandas as pd
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
X = pd.read_pickle('results/F2_sanity/tracerca/extract_full.pkl')
X = X[X.source.notna() & (X.source != X.target)]
X.groupby(['source', 'target']).size().rename('calls').reset_index().to_csv(out / 'graph_tracerca.csv', index=False)
D = Path(os.environ.get('SHAPLEYIQ_DATA', str(Path.home() / 'GambitRCA-dados/ShapleyIQ/data')))
E = Counter()
def add(trace):
    sv = {s['spanId']: s['serviceName'] for s in trace}
    for s in trace:
        p = sv.get(s.get('parentSpanId'))
        if p and p != s['serviceName']: E[(p, s['serviceName'])] += 1
for f in list(D.glob('*.json')) + list((D / '20220415').glob('*.json')):
    for x in json.load(open(f)): add(json.loads(x['trace']))
for f in (D / 'traces').glob('*.json'): add(json.load(open(f)))
pd.DataFrame([(a, b, n) for (a, b), n in E.items()], columns=['source', 'target', 'calls']).to_csv(out / 'graph_shapleyiq.csv', index=False)
print(len(E))
