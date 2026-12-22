#!/usr/bin/env python3
"""Stage T (audit), analysis 4: table of peak RSS ('maximum resident set size' of /usr/bin/time -l, macOS, bytes) and wall time
('real') per dataset and method, one method per process (t_memory.sh). Usage: t_memory_table.py DIR"""
import re, sys
from pathlib import Path
import pandas as pd
D = Path(sys.argv[1]); rows = []
for f in sorted(D.glob('*__*.time')):
    t = f.read_text(); ds, m = f.stem.split('__'); r = re.search(r'([\d.]+) real', t); k = re.search(r'(\d+)\s+maximum resident set size', t)
    rows.append(dict(dataset=ds, method=m.replace('GambitRCA-D', 'GambitRCA-Δ'), wall_s=float(r.group(1)) if r else None, peak_rss_mib=int(k.group(1)) / 2**20 if k else None))
R = pd.DataFrame(rows); R.to_csv(D / 'memory_summary.csv', index=False)
O = ['GambitRCA-P', 'GambitRCA-Δ', 'GambitRCA-prep', 'ShapleyIQ', 'TraceRCA', 'MicroRank']
L = ['| Dataset | Method | Peak RSS (MiB) | Wall time (s) |', '|---|---|---|---|']
for ds in ['tracerca', 'shapleyiq', 'rcaeval']:
    for m in O:
        g = R[(R.dataset == ds) & (R.method == m)]
        if len(g): L.append(f"| {ds} | {m} | {g.peak_rss_mib.iloc[0]:,.0f} | {g.wall_s.iloc[0]:,.1f} |")
(D / 'memory.md').write_text('\n'.join(L) + '\n'); print('\n'.join(L))
