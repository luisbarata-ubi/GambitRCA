#!/usr/bin/env python3
"""Splits the cases into calibration/evaluation (50/50), stratified by root cause, with a fixed seed.
Writes <out>/calibration_ids.txt, evaluation_ids.txt and split.csv. Does not modify the preparation directory.
If cases.csv already has calibration/evaluation columns (ShapleyIQ, ADMXGB split), uses them."""
import argparse
from pathlib import Path
import numpy as np, pandas as pd
p = argparse.ArgumentParser(); p.add_argument('--prep', required=True); p.add_argument('--output', required=True)
p.add_argument('--seed', type=int, default=20261208); p.add_argument('--case-filter')
a = p.parse_args()
c = pd.read_csv(Path(a.prep) / 'cases.csv', dtype={'case_id': str})
if a.case_filter: c = c[c[a.case_filter].astype(bool)]
if 'calibration' in c.columns:
    c['split'] = np.where(c.calibration.astype(bool), 'calibration', 'evaluation')
else:
    rng = np.random.default_rng(a.seed); c['split'] = ''
    flip = 0
    for root, g in sorted(c.groupby('root'), key=lambda x: x[0]):
        idx = rng.permutation(g.index.to_numpy()); n = len(idx); k = n // 2
        if n % 2: k += flip; flip ^= 1          # odd-sized groups alternate the extra case between the two halves
        c.loc[idx[:k], 'split'] = 'calibration'; c.loc[idx[k:], 'split'] = 'evaluation'
out = Path(a.output); out.mkdir(parents=True, exist_ok=True)
c[['case_id', 'root', 'split']].to_csv(out / 'split.csv', index=False)
for s in ['calibration', 'evaluation']:
    (out / f'{s}_ids.txt').write_text('\n'.join(c.case_id[c.split == s]) + '\n')
print(c.split.value_counts().to_dict())
