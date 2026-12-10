#!/usr/bin/env python3
"""Stage K2: SINGLE evaluation on the held-out cases of the configurations frozen in frozen/FROZEN_CONFIG_K.json
(second use of the held-out cases). Also recomputes calibration as a check, and the frozen Stage I version
(with the window of 3 chosen in Stage J and with the original window) for comparison. Bootstrap 95% CI (1000, seed 20261208)."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import improvements as I
from pipeline import rank_metrics
from baselines_common import summarize
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); commit = I.git_commit()
K = json.loads((HERE / 'frozen/FROZEN_CONFIG_K.json').read_text()); F = json.loads((HERE / 'frozen/FROZEN_CONFIG_stage_I.json').read_text())
rows, per_case = [], []
for ds in ['tracerca', 'shapleyiq']:
    spec = F['datasets'][ds]; D = I.Data(spec['prep'], spec['split'], True, spec['ticks_per_hour'])
    G = pd.read_csv(f'results/K_error_analysis/graph_{ds}.csv'); kids = {i: [D.idx[t] for t in G[G.source == p].target if t in D.idx] for p, i in D.idx.items()}
    fin = spec['configs']['final']; vI = I.VARIANTS[fin['variant']]
    cfgs = {'K per dataset': K['configs']['per_dataset'][ds], 'single K': K['configs']['single'][ds],
            'frozen Stage I (window J=3)': dict(loc=vI[0], acc=vI[1], slide=vI[2], excl=vI[3], tau=float(fin['tau']), window=3, gamma=0.0),
            'frozen Stage I (original window)': dict(loc=vI[0], acc=vI[1], slide=vI[2], excl=vI[3], tau=float(fin['tau']), window=fin['window'], gamma=0.0)}
    for name, c in cfgs.items():
        res = {'calibration': [], 'evaluation': []}; w = c['window']; g = c['gamma']
        for s, S in D.S.items():
            cs = D.cases[D.cases.series == s]
            st, alarm, score, det, full = I.run_variant(S, list(cs.itertuples()), w, c['tau'], (c['loc'], c['acc'], c['slide'], c['excl']), None, spec['href'], spec['min_ref'], True)
            for cc in cs.itertuples():
                js = np.where((st + w > cc.start_tick - S.t0) & (st < cc.end_tick - S.t0))[0]
                ri = [D.idx[r] for r in str(cc.root).split('|') if r in D.idx]; v = []
                for j in js:
                    if not alarm[j] or np.isnan(score[j]).any(): v.append([0., 0., 0., D.n + 1.]); continue
                    sc = score[j].copy()
                    if g:
                        pos = np.maximum(score[j], 0)
                        for i, ch in kids.items():
                            if ch: sc[i] = score[j][i] - g * pos[ch].max()
                    v.append(list(np.mean([rank_metrics(sc, i) for i in ri], 0)))
                m = list(np.mean(v, 0)) if v else [0., 0., 0., D.n + 1.]
                res[cc.split].append(m); per_case.append(dict(dataset=ds, config=name, case_id=cc.case_id, split=cc.split, **dict(zip(['A@1', 'A@2', 'A@3', 'AvgR'], m))))
        for sp, X in res.items(): rows.append(dict(dataset=ds, config=name, split=sp, **{k: v for k, v in c.items()}, **summarize(X)))
R = pd.DataFrame(rows); R.to_csv(OUT / 'heldout_summary.csv', index=False); pd.DataFrame(per_case).to_csv(OUT / 'heldout_cases.csv', index=False)
(OUT / 'heldout_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, doc=__doc__), indent=2, ensure_ascii=False))
pd.set_option('display.width', 250)
print(R[['dataset', 'config', 'split', 'cases', 'A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'A@3_lo', 'A@3_hi', 'AvgR', 'AvgR_lo', 'AvgR_hi']].round(3).to_string())
