"""Stage U: why the ADMXGB labels are no longer used on TraceRCA.

(a) Compares the `anomaly` column of the TraceRCA calls file (ADMXGB predictions) with
    `anomaly_injected` (built from the published fault-injection records), and checks the
    target of every flagged call against `injected_microservice`.
(b) Reads the Stage A per-case results (GambitRCA-P0, i.e. the submitted rule, with the calls
    flagged by ADMXGB as the call selection) and summarises them on the 17 held-out cases of
    the Stage C split: A@1 over the evaluated windows only, as in the submitted paper, and
    end to end, with abstentions scored as failures.

Usage: u_admxgb_check.py CALLS_CSV OUT
  CALLS_CSV  art3_rca_all_datase.csv (see the Data section of README.md)
  OUT        output folder, e.g. results/U_admxgb_check
"""
import hashlib, json, sys
from pathlib import Path
import pandas as pd

CALLS, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
STAGE_A = Path('results/A_tracerca/all33_complete/case_metrics.csv')
SPLIT = Path('results/C_protocol/split_tracerca/split.csv')

# (a) ADMXGB flags against the fault-injection labels, read in chunks
cross = pd.Series(0, index=pd.MultiIndex.from_product([[0, 1], [0, 1]], names=['anomaly', 'anomaly_injected']))
flag_on_injected = flag_other = 0
for ch in pd.read_csv(CALLS, usecols=['target', 'anomaly', 'injected_microservice', 'anomaly_injected'],
                      chunksize=5_000_000, low_memory=False):
    cross = cross.add(ch.groupby(['anomaly', 'anomaly_injected']).size(), fill_value=0)
    f = ch[ch.anomaly == 1]
    on = (f.target.astype(str) == f.injected_microservice.astype(str))
    flag_on_injected += int(on.sum()); flag_other += int((~on).sum())
cross = cross.astype(int)
ca = cross.reset_index(name='calls')
ca.to_csv(OUT / 'admxgb_vs_injection.csv', index=False)
flagged = int(cross.loc[1].sum())

# (b) GambitRCA-P0 with the ADMXGB call filter, held-out cases
m = pd.read_csv(STAGE_A)
s = pd.read_csv(SPLIT)[['case_id', 'split']]
m = m[(m.method == 'GambitRCA-P') & (m.selection == 'admxgb')].merge(s, on='case_id')
g = (m.groupby(['split', 'window'])
       .agg(cases=('case_id', 'size'), cases_evaluated=('A@1_cond', 'count'),
            A1_evaluated_windows=('A@1_cond', 'mean'), A1_end_to_end=('A@1_e2e', 'mean'))
       .reset_index())
g.to_csv(OUT / 'p0_admxgb_filter.csv', index=False)
ev = g[g.split == 'evaluation']

rep = ['# Stage U — ADMXGB labels on TraceRCA', '',
       'Script: `src/gambitrca/u_admxgb_check.py`. Inputs: the TraceRCA calls file (`anomaly` = ADMXGB prediction, '
       '`anomaly_injected` = label built from the published fault-injection records), '
       f'`{STAGE_A}` (Stage A) and `{SPLIT}` (Stage C split).', '',
       '## (a) ADMXGB flags against the fault-injection labels', '',
       '| anomaly (ADMXGB) | anomaly_injected | calls |', '|---|---|---|']
rep += [f'| {r.anomaly} | {r.anomaly_injected} | {r.calls:,} |' for r in ca.itertuples()]
rep += ['', f'- Calls flagged by ADMXGB: {flagged:,}. Inside an injection period: {int(cross.loc[(1, 1)]):,}; '
        f'outside: {int(cross.loc[(1, 0)]):,}.',
        f'- Target of the flagged calls: injected service {flag_on_injected:,}; any other service {flag_other:,}.',
        '- ADMXGB is a supervised classifier trained on labels built from these same fault-injection records. '
        'Used as a call filter, its output therefore points to the root-cause service, which the baselines do not receive.',
        '', '## (b) GambitRCA-P0 with the ADMXGB call filter, 17 held-out cases', '',
        'GambitRCA-P0 is the rule of the submitted version (`GambitRCA-P` in the Stage A files). '
        '"Evaluated windows" averages only over the windows where a ranking was produced, as in the submitted paper; '
        '"end to end" scores abstentions as failures.', '',
        '| Window (min) | Cases | Cases with a ranking | A@1, evaluated windows | A@1, end to end |', '|---|---|---|---|---|']
rep += [f'| {r.window} | {r.cases} | {r.cases_evaluated} | {r.A1_evaluated_windows:.2f} | {r.A1_end_to_end:.2f} |'
        for r in ev.itertuples()]
rep += ['', 'Under the revised protocol (incident interval given, no ADMXGB labels), GambitRCA-P reaches A@1 = 0.68 on the same 17 cases (Table 3 of the paper).', '']
(OUT / 'REPORT_U.md').write_text('\n'.join(rep), encoding='utf-8')
blob = hashlib.sha1(b'blob %d\0' % len(Path(__file__).read_bytes()) + Path(__file__).read_bytes()).hexdigest()
(OUT / 'meta.json').write_text(json.dumps(dict(command='python src/gambitrca/u_admxgb_check.py CALLS_CSV ' + str(OUT),
                                               script_git_blob=blob, inputs=[CALLS.name, str(STAGE_A), str(SPLIT)]), indent=2))
print('\n'.join(rep))
