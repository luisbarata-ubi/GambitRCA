# Stage E — window offsets, onset/sustained, time and memory (commit e87766b)

## Configuration
- Paper configuration: product, τ=50, α=0.5. I also ran count; the results are in summary.csv.
- Onset offsets: 0, 0.2, 0.4, 0.6 and 0.8 of the window. The distinct offsets are min(5, w), so the 1-tick window has a single effective alignment.
- Phases: "onset" is the first window intersecting the injection; "sustained" are the following ones.
- TraceRCA: 33 cases, "complete" coverage, H_ref 120/60 min.
- ShapleyIQ: 148 evaluation scenarios, "any" coverage, H_ref 30/5 s.

## End-to-end A@1: mean [min–max] over the offsets

| Window | Δ | P | Static |
|---|---|---|---|
| TraceRCA trace, 2 min | 0.53 [0.48–0.56] | 0.49 [0.48–0.49] | 0.73 [0.72–0.74] |
| TraceRCA trace, 5 min | 0.59 [0.45–0.67] | 0.55 [0.50–0.59] | 0.73 [0.67–0.76] |
| TraceRCA trace, 15 min | 0.55 [0.36–0.68] | 0.52 [0.42–0.59] | 0.70 [0.62–0.76] |
| TraceRCA trace, 60 min | 0.38 [0.30–0.42] | 0.20 [0.15–0.24] | 0.46 [0.39–0.55] |
| TraceRCA admxgb, 2 min | 0.74 [0.64–0.80] | 0.79 [0.79–0.80] | 0.98 [0.97–0.98] |
| TraceRCA admxgb, 5 min | 0.78 [0.58–0.92] | 0.79 [0.79–0.80] | 0.98 [0.97–0.99] |
| ShapleyIQ, 5 s | 0.25 [0.23–0.25] | 0.04 [0.03–0.04] | 0.57 [0.56–0.57] |
| ShapleyIQ, 60 s | 0.10 [0.09–0.11] | 0.00 | 0.63 [0.62–0.64] |

- On TraceRCA the window alignment changes Δ by up to 0.34 in A@1: at 15 min it ranges from 0.36 to 0.68, and with the admxgb selection at 5 min from 0.58 to 0.92.
- Static is much more stable.

## Onset vs. sustained (offset 0, end-to-end A@1)

| Set and window | Phase | Δ | P | Static |
|---|---|---|---|---|
| TraceRCA trace, 5 min | onset | 0.76 | 0.61 | 0.76 |
|  | sustained | 0.25 | 0.32 | 0.72 |
| TraceRCA admxgb, 5 min | onset | 1.00 | 0.82 | 1.00 |
|  | sustained | 0.32 | 0.79 (conditional 1.00) | 0.97 |
| ShapleyIQ, 5 s | onset | 0.00 | 0.00 | 0.55 |
|  | sustained | 0.28 | 0.04 | 0.56 |

- On ShapleyIQ, Δ and P always abstain in the onset window, because there is no window before the scenario.
- Δ is only competitive with static in the TraceRCA onset window. In the sustained phase it drops a lot, because Δ≈0 while the fault persists.

## Time and memory (Mac mini, 1 core)
- Evaluating one configuration over all windows and cases:
  - TraceRCA: median 0.038 s, maximum 0.21 s.
  - ShapleyIQ: median 0.10 s, maximum 0.48 s.
- Full run of this stage: 5.2 s and 131 MB per selection on TraceRCA; 13.0 s and 207 MB on ShapleyIQ.
- The dominant cost is preparation:
  - TraceRCA (prepare_minutes, all τ and selections): 53 s and 2.2 GB. The original pipeline took 311–325 s and 15.9–18.2 GB.
  - ShapleyIQ: reading the JSON files in 1,102 s (mostly the OneDrive download), adaptation and ADMXGB in 24.5 s and 428 MB.
