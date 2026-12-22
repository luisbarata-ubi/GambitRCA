# Stage U — ADMXGB labels on TraceRCA

Script: `src/gambitrca/u_admxgb_check.py`. Inputs: the TraceRCA calls file (`anomaly` = ADMXGB prediction, `anomaly_injected` = label built from the published fault-injection records), `results/A_tracerca/all33_complete/case_metrics.csv` (Stage A) and `results/C_protocol/split_tracerca/split.csv` (Stage C split).

## (a) ADMXGB flags against the fault-injection labels

| anomaly (ADMXGB) | anomaly_injected | calls |
|---|---|---|
| 0 | 0 | 82,668,335 |
| 0 | 1 | 2,893,054 |
| 1 | 0 | 0 |
| 1 | 1 | 41,532 |

- Calls flagged by ADMXGB: 41,532. Inside an injection period: 41,532; outside: 0.
- Target of the flagged calls: injected service 41,532; any other service 0.
- ADMXGB is a supervised classifier trained on labels built from these same fault-injection records. Used as a call filter, its output therefore points to the root-cause service, which the baselines do not receive.

## (b) GambitRCA-P0 with the ADMXGB call filter, 17 held-out cases

GambitRCA-P0 is the rule of the submitted version (`GambitRCA-P` in the Stage A files). "Evaluated windows" averages only over the windows where a ranking was produced, as in the submitted paper; "end to end" scores abstentions as failures.

| Window (min) | Cases | Cases with a ranking | A@1, evaluated windows | A@1, end to end |
|---|---|---|---|---|
| 1 | 17 | 15 | 1.00 | 0.88 |
| 2 | 17 | 15 | 1.00 | 0.88 |
| 3 | 17 | 15 | 1.00 | 0.88 |
| 5 | 17 | 15 | 1.00 | 0.88 |
| 7 | 17 | 15 | 1.00 | 0.85 |
| 9 | 17 | 14 | 1.00 | 0.82 |
| 11 | 17 | 13 | 1.00 | 0.76 |
| 13 | 17 | 13 | 1.00 | 0.76 |
| 15 | 17 | 14 | 1.00 | 0.79 |
| 30 | 17 | 11 | 1.00 | 0.65 |
| 60 | 17 | 7 | 0.71 | 0.29 |
| 600 | 17 | 0 | nan | 0.00 |
| 6000 | 17 | 0 | nan | 0.00 |
| 10000 | 17 | 0 | nan | 0.00 |

Under the revised protocol (incident interval given, no ADMXGB labels), GambitRCA-P reaches A@1 = 0.68 on the same 17 cases (Table 3 of the paper).
