#!/usr/bin/env python3
"""Stage F: GambitRCA rows under the common protocol (case = given incident/scenario; no ADMXGB; localization).
  base: Δ (Algorithm 1), product, tau=50, 5-tick window (5 min on TraceRCA, 5 s on ShapleyIQ);
  final: frozen Stage I configuration (FROZEN_CONFIG_stage_I.json), without its own detection (alarm = incident).
Metric: mean over the incident windows (as in Stage I), bootstrap 95% CI over the held-out cases.
ShapleyIQ: uses the Stage I semi-synthetic series (120 s normal block, seed 1) because Δ and z need history."""
import json, sys, time, subprocess
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import improvements as I
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
commit = I.git_commit()
F = json.loads((HERE / 'frozen/FROZEN_CONFIG_stage_I.json').read_text()); rows = []
for ds, spec in F['datasets'].items():
    D = I.Data(spec['prep'], spec['split'], True, spec['ticks_per_hour'])
    fin = spec['configs']['final']
    for role, var, w, tau in [('base', 'base', 5, 50.0), ('final', fin['variant'], fin['window'], fin['tau'])]:
        t = time.perf_counter()
        X = D.evaluate('evaluation', w, tau, I.VARIANTS[var], None, spec['href'], spec['min_ref'])
        rows.append(dict(dataset=ds, role=role, variant=var, window=w, tau=tau, seconds=time.perf_counter() - t, **I.summarize(X, 1000, 20261208)))
R = pd.DataFrame(rows); R.to_csv(out / 'gambit_lines.csv', index=False)
(out / 'run_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, doc=__doc__), indent=2, ensure_ascii=False))
print(R[['dataset', 'role', 'variant', 'window', 'tau', 'A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'A@3_lo', 'A@3_hi', 'AvgR', 'AvgR_lo', 'AvgR_hi', 'cases']].round(3).to_string())
