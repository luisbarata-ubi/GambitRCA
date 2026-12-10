# Stage I — five improvements to GambitRCA (commits e1399bc, 412a110)

## Rules
- No ADMXGB.
  - TraceRCA: own detection. There is an alarm when max_i Δ⁺ ≥ threshold, with the threshold chosen by maximum F1 over the calibration windows; localization in the alarmed windows.
  - ShapleyIQ: localization only. All windows of the scenario are considered alarmed. The normal history is the 120 s semi-synthetic block, seed 1, from Stage H.
- All choices (variant, window, τ, threshold) were made on the calibration cases only: 16 on TraceRCA and 143 on ShapleyIQ, with the Stage C split.
- The configuration was frozen in FROZEN_CONFIG.json (src/gambitrca/frozen/, commit 412a110) before any evaluation on the held-out cases.
- Single evaluation on the held-out cases (17 / 148), with a 95% CI by bootstrap over cases.
- Main metric: A@k as the mean over the incident windows; a window without an alarm or without a score counts as a failure. I also report the metric at the 1st alarmed window.
- Calibration grid: TraceRCA windows {2, 5, 10, 15} min and ShapleyIQ {1, 2, 5, 10} s; τ ∈ {20, 50, 100}. H_ref/minimum: 120/60 min (TraceRCA) and 60/20 s (ShapleyIQ).

## Definitions
- **(1) Two phases:** alarm by Δ and localization by the static attribution a_i (product) in the alarmed window.
- **(2) Normalised count:** z_i = (n_i − median_i)/(MAD_i + 1). n_i is the number of calls with latency > τ. The history is the earlier windows without alarm within H_ref.
- **(3) Evidence anchored at the onset:**
  - for Δ: a_i(t) − a_i(window before the onset of the episode);
  - for static: Σ a_i since the onset;
  - for z: Σ max(z_i, 0) since the onset, with the history frozen at the onset of the alarm.
- **(4) Robustness to alignment:** sliding window with step max(1, w//5), equivalent to K = 5 shifted grids (K = w when w < 5).
- **(5) Own latency:**
  - ShapleyIQ: span duration minus the sum of the durations of the child spans (real parent-child relation).
  - TraceRCA: the file has no span_id. The nesting was reconstructed per trace_id: the parent of a call with source = s is the most recent call of the same trace with target = s whose interval [ts, ts + latency] contains it.
  - I assigned 31.2 M of the 85.6 M calls to a parent; the rest subtract nothing.
  - This is an approximation.

## TraceRCA calibration (16 cases; best window and τ per variant)

| Variant | Window | τ | A@1 incident | A@3 | AvgR | A@1 1st window | A@3 1st window | Detected |
|---|---|---|---|---|---|---|---|---|
| base (Δ, Algorithm 1) | 5 | 20 | 0.38 | 0.47 | 7.12 | 0.50 | 0.56 | 0.94 |
| +1 static localization (= 1 alone) | 5 | 20 | 0.41 | 0.53 | 6.25 | 0.50 | 0.69 | 0.94 |
| +2 count normalised per service | 15 | 100 | 0.31 | 0.31 | 9.22 | 0.31 | 0.31 | 0.69 |
| +3 evidence anchored at the onset | 15 | 100 | 0.31 | 0.33 | 8.44 | 0.32 | 0.34 | 0.69 |
| +4 K grids (step w/5) | 10 | 100 | 0.22 | 0.24 | 9.64 | 0.25 | 0.32 | 0.69 |
| +5 own latency | 10 | 100 | 0.22 | 0.22 | 9.88 | 0.31 | 0.32 | 0.69 |
| only 2 (Δ of the normalised count) | 15 | 100 | 0.25 | 0.31 | 8.75 | 0.25 | 0.31 | 0.62 |
| only 3 (Δ anchored at the onset) | 5 | 20 | 0.44 | 0.50 | 6.81 | 0.50 | 0.62 | 0.94 |
| only 4 (Δ with K grids) | 5 | 20 | 0.33 | 0.42 | 7.60 | 0.50 | 0.69 | 1.00 |
| only 5 (Δ with own latency) | 15 | 100 | 0.44 | 0.56 | 6.16 | 0.44 | 0.56 | 0.81 |

## ShapleyIQ calibration (143 cases; best window and τ per variant)

| Variant | Window | τ | A@1 incident | A@3 | AvgR | A@1 1st window | A@3 1st window | Detected |
|---|---|---|---|---|---|---|---|---|
| base (Δ, Algorithm 1) | 10 | 50 | 0.43 | 0.62 | 6.41 | 0.48 | 0.73 | 1.00 |
| +1 static localization (= 1 alone) | 5 | 50 | 0.56 | 0.92 | 1.98 | 0.47 | 0.79 | 1.00 |
| +2 count normalised per service | 10 | 20 | 0.76 | 0.91 | 1.90 | 0.63 | 0.85 | 1.00 |
| +3 evidence anchored at the onset | 5 | 20 | 0.79 | 0.93 | 1.87 | 0.61 | 0.85 | 1.00 |
| +4 K grids (step w/5) | 2 | 20 | 0.78 | 0.92 | 2.10 | 0.59 | 0.80 | 1.00 |
| +5 own latency | 1 | 50 | 0.64 | 0.72 | 4.08 | 0.61 | 0.68 | 1.00 |
| only 2 (Δ of the normalised count) | 10 | 50 | 0.48 | 0.65 | 5.79 | 0.59 | 0.84 | 1.00 |
| only 3 (Δ anchored at the onset) | 10 | 50 | 0.59 | 0.83 | 2.96 | 0.48 | 0.73 | 1.00 |
| only 4 (Δ with K grids) | 10 | 100 | 0.43 | 0.62 | 6.42 | 0.32 | 0.56 | 1.00 |
| only 5 (Δ with own latency) | 10 | 50 | 0.44 | 0.54 | 6.66 | 0.46 | 0.63 | 1.00 |

## Frozen configuration (FROZEN_CONFIG.json)

- tracerca / final: only5, window 15, τ 100, threshold 6664552 (calibration A@1 0.44)
- tracerca / base: base, window 5, τ 20, threshold 5274225 (calibration A@1 0.38)
- tracerca / full: +1+2+3+4+5, window 10, τ 100, threshold 5045894 (calibration A@1 0.22)
- shapleyiq / final: +1+2+3, window 5, τ 20 (calibration A@1 0.79)
- shapleyiq / base: base, window 10, τ 50 (calibration A@1 0.43)
- shapleyiq / full: +1+2+3+4+5, window 1, τ 50 (calibration A@1 0.64)

'final' = the variant with the highest calibration A@1. 'base' and 'full' are references declared before the evaluation.

## Single evaluation on the held-out cases

| Set | Role | Variant | Window | τ | Detected | A@1 incident [95% CI] | A@3 [95% CI] | AvgR | A@1 1st window [95% CI] | A@3 1st | AvgR 1st |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tracerca (17) | final | only5 | 15 | 100 | 0.76 | 0.50 [0.29–0.74] | 0.62 [0.38–0.82] | 5.74 | 0.53 [0.29–0.76] | 0.71 | 4.88 |
| tracerca (17) | base | base | 5 | 20 | 0.82 | 0.47 [0.26–0.71] | 0.56 [0.32–0.79] | 6.12 | 0.53 [0.29–0.76] | 0.59 | 5.18 |
| tracerca (17) | full | +1+2+3+4+5 | 10 | 100 | 0.76 | 0.29 [0.13–0.47] | 0.38 [0.20–0.55] | 8.61 | 0.47 [0.24–0.71] | 0.47 | 6.06 |
| shapleyiq (148) | final | +1+2+3 | 5 | 20 | 0.99 | 0.78 [0.74–0.82] | 0.94 [0.91–0.96] | 1.94 | 0.66 [0.60–0.72] | 0.89 | 2.10 |
| shapleyiq (148) | base | base | 10 | 50 | 0.99 | 0.42 [0.38–0.46] | 0.64 [0.61–0.67] | 6.25 | 0.53 [0.46–0.62] | 0.79 | 3.07 |
| shapleyiq (148) | full | +1+2+3+4+5 | 1 | 50 | 1.00 | 0.64 [0.57–0.70] | 0.71 [0.66–0.77] | 4.16 | 0.63 [0.56–0.70] | 0.69 | 4.07 |

## Reading
- **ShapleyIQ (localization on the semi-synthetic series)**
  - The big improvement is (2), the count of calls > τ normalised per service: on calibration A@1 goes from 0.56 (static) to 0.76. (3) adds little (0.79).
  - (4) and (5) do not help: the full chain drops to 0.64.
  - On the held-out cases, the final configuration (+1+2+3, 5 s, τ=20) gives A@1 0.78 [0.74–0.82] and A@3 0.94, against 0.42 [0.38–0.46] for the base.
  - The gain depends on the normal history per service, which on ShapleyIQ comes from the Stage H semi-synthetic block.
- **TraceRCA (detection + localization, 16/17 cases)**
  - No improvement stands out.
  - The differences on calibration are of 1 case, i.e. 0.06 in A@1. The chosen final, only 5 (Δ with own latency, 15 min, τ=100), gives 0.50 [0.29–0.74] on the held-out cases, against 0.47 [0.26–0.71] for the base.
  - The intervals overlap almost completely.
  - (2) and (3) make TraceRCA worse: the injected faults are latency faults and the count of calls > τ barely changes. Detection also drops (0.69 of cases detected against 0.94), because there is less complete history.
- **Conclusion:** the improvement with a clear and consistent effect between calibration and held-out cases is (2) on ShapleyIQ. On TraceRCA, with 17 cases, there is no evidence of improvement.

## Costs
- TraceRCA exclusive latency: 58 s (85.6 M rows).
- ShapleyIQ construction: about 2 s.
- Calibration: 4 s and 140 MB (TraceRCA); 78 s and 292 MB (ShapleyIQ).
- Evaluation on the held-out cases: 5.7 s and 322 MB.
