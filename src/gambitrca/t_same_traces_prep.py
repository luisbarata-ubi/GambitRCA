#!/usr/bin/env python3
"""Stage T (audit), analysis 3 (same_traces): builds a capped copy of the converted RCAEval test cases in which the incident
traffic is EXACTLY the set of at most 2000 incident traces given to ShapleyIQ and MicroRank in Stage L (rcaeval_baselines.py:
incident traces = trace_start_us >= injection time; np.random.default_rng(0).choice(unique incident trace ids, min(2000, n),
replace=False)). Pre-onset traces (trace_start_us < injection time) are all kept, as before; their spans after the injection
time are kept too (unchanged from Stage L). Then rcaeval_gambit.py, rcaeval_m_test.py and rcaeval_tracerca.py are run with
GAMBIT_CONV=<OUT>/converted.
Usage: t_same_traces_prep.py OUT"""
import json, shutil, sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
from rcaeval_common import CONV
OUT = Path(sys.argv[1]); C = OUT / 'converted'; C.mkdir(parents=True, exist_ok=True); CAP = 2000
T = pd.read_csv(CONV.parent / 'cases.csv'); shutil.copy(CONV.parent / 'cases.csv', OUT / 'cases.csv'); rows = []
for c in T[T.split == 'test'].itertuples():
    d = pd.read_pickle(CONV / f'{c.case}.pkl'); inj = c.inject_s * 1_000_000
    inc_ids = d.loc[d.trace_start_us >= inj, 'trace_id'].unique(); pre = d.trace_start_us < inj
    rng0 = np.random.default_rng(0); pick = rng0.choice(inc_ids, size=min(CAP, len(inc_ids)), replace=False) if len(inc_ids) else []
    keep = pre | d.trace_id.isin(set(pick)); d[keep].reset_index(drop=True).to_pickle(C / f'{c.case}.pkl')
    rows.append(dict(case=c.case, inc_traces=len(inc_ids), inc_kept=len(pick), pre_traces=d.loc[pre, 'trace_id'].nunique(),
                     spans=len(d), spans_kept=int(keep.sum())))
R = pd.DataFrame(rows); R.to_csv(OUT / 'capping.csv', index=False)
print(R.describe().round(1).to_string()); print('capped cases:', int((R.inc_traces > CAP).sum()), 'of', len(R))
