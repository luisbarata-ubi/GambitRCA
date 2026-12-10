# Stage B — ShapleyIQ with ADMXGB (commit 26a8cd0)

## ADMXGB detector (results/B_shapleyiq/admxgb/detector_metrics.json)
- 50/50 split by scenario, stratified by the injected service: 143 calibration/training scenarios and 148 evaluation scenarios (291 non-empty scenarios).
- On the evaluation half: precision 0.823, recall 0.984, F1 0.896, AP 0.953 and ROC-AUC 0.844 (threshold 0.1667, chosen by maximum out-of-fold F1 on calibration).
- **Assumption:** the 3,584 traces that exist only in traces/ (without a scenario) were treated as normal. Every scenario trace touches the injected root, so there are no negatives inside the scenarios.
- Training time 24.5 s; memory 428 MB.

## Construction
- Calls derived from the spans, with parent→child edges between different services and `<entry>`→service edges for root spans (6 services appear only as roots).
- Latency = span duration; tick = 1 s; 17 candidates.
- Files: 407 scenario files, of which 116 are empty and 291 are valid cases (44 with several roots).

## Results (148 evaluation scenarios, admxgb_trace selection, τ=50, product, α=0.5, "any" coverage)
End-to-end metrics: abstentions and failures count as failures. Values in parentheses are conditional on the evaluated windows. See summary.csv.

| Window | Δ A@1 [95% CI] | Δ A@3 | Δ AvgR | Static A@1 | Static A@3 | Static AvgR |
|---|---|---|---|---|---|---|
| 1 s | 0.19 [0.17–0.21] (0.22) | 0.34 | 11.65 | 0.30 | 0.53 | 8.65 |
| 5 s | 0.25 [0.22–0.27] (0.28) | 0.39 | 10.68 | 0.56 | 0.89 | 2.72 |
| 10 s | 0.23 (0.30) | 0.36 | 11.27 | 0.58 | 0.92 | 2.26 |
| 60 s | 0.10 (0.35) | 0.14 | 15.39 | 0.64 [0.58–0.71] | 0.97 | 1.67 |
| 600 s | 0.45 (0.55) | 0.62 | 7.05 | 0.61 | 0.94 | 1.69 |
| 6000 s | 0.21 | 0.51 | 5.58 | 0.22 | 0.48 | 4.61 |

### GambitRCA-P
- With H_ref=120 s and a minimum of 60 s (units = 1 s ticks), P abstains in every case: each scenario lasts about 36 s and there is no earlier normal reference.
- With H_ref=30 s and a minimum of 5 s:

| Window | Cases evaluated | End-to-end A@1 | Conditional A@1 | Conditional A@3 |
|---|---|---|---|---|
| 1 s | 117/148 | 0.11 | 0.50 | 0.88 |
| 5 s | 30/148 | 0.04 | 0.58 | 0.94 |

  From 60 s on, P cannot be evaluated.
- RobustZ behaves the same way.

### Other results
- Change-positive is close to Δ.
- With the "all" selection the results are practically the same as with admxgb_trace.
- With "complete" coverage, Δ and static degrade from 5 s on, because the scenarios do not cover complete windows.

## Reading
- On ShapleyIQ, the temporal layer (Δ, P) stays below the static attribution.
- The scenarios are isolated and short and have no normal period before the fault. Δ always abstains in the first window, and P has no reference.
- The paper's 0.91 values are not reproduced with this protocol.

## Costs
- Each run of the grid takes 3–4 s and uses about 190 MB.
- Evaluating one window takes 0.05–0.27 s.
