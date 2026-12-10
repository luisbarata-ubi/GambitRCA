# Stage C — calibration/evaluation protocol (commits 8e38967 + 7f4d37f)

## Protocol
- **Split.** ShapleyIQ uses the same split as ADMXGB: 143 calibration and 148 evaluation scenarios. TraceRCA splits its 33 cases 50/50, stratified by root (seed 20261208): 16 calibration and 17 evaluation. See split_*/split.csv.
- **Grid, on calibration only.**
  - Window {1,2,3,5,7,9,11,13,15,20,30,60} ticks, in minutes on TraceRCA and in seconds on ShapleyIQ.
  - Construction {product, max, count, sum}; τ {0,20,50,100,200}; α {0, 0.25, 0.5, 0.75, 1}.
  - H_ref/minimum: TraceRCA {60/30, 120/60} min; ShapleyIQ {30/5, 60/10, 120/60} s.
  - Coverage: TraceRCA "complete"; ShapleyIQ "any", because the ~36 s scenarios do not cover complete windows.
- **Selection criterion.** Highest end-to-end A@1 on calibration. Ties broken, in this order, by: A@3, AvgR, smaller window, smaller τ, construction, smaller α.
- **Common configuration.** The same (window in ticks, construction, τ, α) on both datasets, maximising the mean calibration A@1 of the two. H_ref is the one chosen for each dataset.
- **Evaluation.** Each choice is evaluated once on the held-out cases, with a 95% CI by bootstrap over cases (1000 resamples).
- **Selections.** "trace" uses admxgb_trace on both datasets (main). "admxgb" uses the admxgb selection on TraceRCA, which contains label leakage (see Stage A).

## Results on the held-out cases (end-to-end A@1 [95% CI], A@3, AvgR)
Full values in eval_trace/evaluation_summary.csv and eval_admxgb/evaluation_summary.csv.

### Main: admxgb_trace

| Set | Method | Dataset-specific choice | A@1 | A@3 | AvgR | Common | A@1 | A@3 | AvgR |
|---|---|---|---|---|---|---|---|---|---|
| TraceRCA (17) | Δ | 15 min, count, τ50 | 0.65 [0.44–0.85] | 0.88 | 2.50 | 15, count, τ50 | 0.65 | 0.88 | 2.50 |
| TraceRCA | P | 15 min, count, τ20, α0 | 0.68 [0.47–0.88] | 0.85 | 3.24 | 1, count, τ50, α0 | 0.68 | 0.88 | 2.25 |
| TraceRCA | Static | 20 min, count, τ50 | 0.71 [0.47–0.94] | 1.00 | 1.41 | 20, count, τ50 | 0.71 | 1.00 | 1.41 |
| ShapleyIQ (148) | Δ | 5 s, product, τ100 | 0.25 [0.23–0.28] | 0.39 | 10.73 | 15, count, τ50 | 0.23 | 0.30 | 12.12 |
| ShapleyIQ | P | 1 s, count, τ50, α0 | 0.15 [0.13–0.18] | 0.20 | 14.46 | 1, count, τ50, α0 | 0.15 | 0.20 | 14.46 |
| ShapleyIQ | Static | 60 s, count, τ50 | 0.77 [0.72–0.82] | 0.97 | 1.48 | 20, count, τ50 | 0.76 | 0.96 | 1.70 |

Change-positive is close to Δ (TraceRCA 0.65; ShapleyIQ 0.27). RobustZ gives the same end-to-end A@1 as P with α=0.

### With the admxgb selection on TraceRCA (with leakage)

| Method | Dataset-specific choice | A@1 [95% CI] | Common | A@1 [95% CI] |
|---|---|---|---|---|
| Δ | 15 min, sum, τ0 | 0.91 [0.82–1.00] | 15, count, τ200 | 0.88 [0.79–0.97] |
| P | 2 min, count, τ0, α0 | 0.94 [0.82–1.00] | — | 0.94 |
| Static | — | 1.00 | — | 1.00 |

## Observations
- In every choice, calibration selects α=0. P is then reduced to the robust level L, without the Δ term, and coincides with RobustZ. The paper's α=0.5 is not the one chosen.
- In every set and selection, the static attribution φ is ≥ Δ and P on the held-out cases.
- The construction chosen is almost always "count" (|C_i|), not the paper's product.
- Costs: each calibration grid takes 57–133 s and uses 220–500 MB, 1,200 combinations each. Selection and evaluation take a few seconds.
