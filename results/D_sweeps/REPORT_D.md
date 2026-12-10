# Stage D — baselines and sweeps (commit bd6fdd6)

## Configuration
- TraceRCA: 33 cases, "complete" coverage, H_ref 120/60 min, windows 1, 2, 5, 15 and 60 min.
- ShapleyIQ: 148 evaluation scenarios, "any" coverage, H_ref 30/5 s, windows 1, 5, 10 and 60 s.
- Grid: τ {0,20,50,100,200} × construction {product, max, count, sum} × α {0, 0.25, 0.5, 0.75, 1}.
- 95% CI by bootstrap over cases (1000 resamples). Full values in */summary.csv, for the all/onset/sustained phases.
- Baselines: Static-phi (φ of the window, no temporal layer), max-only and count-only constructions, Change-positive (max(Δ,0)) and RobustZ (level L only).

## End-to-end A@1 at τ=50 and α=0.5

| Set | Window | Construction | Δ | P | Change+ | RobustZ | Static |
|---|---|---|---|---|---|---|---|
| TraceRCA, admxgb_trace | 2 min | product | 0.56 | 0.49 | 0.56 | 0.58 | 0.72 |
|  |  | count | 0.46 | 0.45 | 0.46 | 0.59 | 0.73 |
|  |  | max | 0.47 | 0.39 | 0.47 | 0.49 | 0.61 |
|  | 5 min | product | 0.56 | 0.50 | 0.57 | 0.61 | 0.76 |
|  |  | count | 0.53 | 0.58 | 0.55 | 0.62 | 0.77 |
| TraceRCA, admxgb (with leakage) | 2 min | product | 0.80 | 0.80 | 0.81 | 0.80 | 0.98 |
|  | 5 min | product | 0.71 | 0.80 | 0.73 | 0.80 | 0.99 |
|  | 5 min | max | 0.83 | 0.80 | 0.85 | 0.80 | 0.99 |
| ShapleyIQ | 1 s | product | 0.19 | 0.11 | 0.19 | 0.12 | 0.30 |
|  |  | count | 0.21 | 0.15 | 0.21 | 0.15 | 0.42 |
|  | 5 s | product | 0.25 | 0.04 | 0.26 | 0.04 | 0.56 |
|  |  | count | 0.22 | 0.04 | 0.23 | 0.05 | 0.72 |

## τ sweep (product, α=0.5; Δ / P / Static)

| τ | TraceRCA trace, 5 min | ShapleyIQ, 5 s |
|---|---|---|
| 0 | 0.41 / 0.36 / 0.55 | 0.22 / 0.03 / 0.53 |
| 20 | 0.56 / 0.55 / 0.77 | 0.25 / 0.04 / 0.56 |
| 50 | 0.56 / 0.50 / 0.76 | 0.25 / 0.04 / 0.56 |
| 100 | 0.61 / 0.53 / 0.76 | 0.25 / 0.04 / 0.55 |
| 200 | 0.65 / 0.56 / 0.76 | 0.24 / 0.04 / 0.51 |

## α sweep for P (product, τ=50; A@1 [95% CI], conditional value in parentheses)
- **TraceRCA trace, 2 min:** α=0: 0.58 [0.41–0.72] (0.70); α=0.25: 0.59 (0.72); α=0.5: 0.49 [0.36–0.63] (0.60); α=0.75: 0.49; α=1: 0.43 (0.57).
- **TraceRCA trace, 5 min:** α=0: 0.61; α=0.25: 0.61; α=0.5: 0.50; α=0.75: 0.50; α=1: 0.44.
- **TraceRCA admxgb, 2 and 5 min:** 0.80 for α ≤ 0.75; α=1: 0.64 at 2 min and 0.56 at 5 min.
- **ShapleyIQ:** practically insensitive to α (0.10–0.12 at 1 s; 0.03–0.04 at 5 s), because P abstains in most windows.

## Reading
- In every set, window and construction, the static attribution is the best.
- Change-positive ≈ Δ. The negative part of Δ hardly changes the ranking.
- RobustZ (P with α=0) ≥ P with α=0.5 on TraceRCA. The Δ term inside P makes the result worse.
- τ=0 is clearly worse on TraceRCA; between 20 and 200 ms the effect is small.
- max-only is the worst construction. count-only is as good as the product, or better.

## Costs
- TraceRCA grid: 43 s and 165 MB per selection, with 500 configurations.
- ShapleyIQ grid: 77 s and 251 MB, with 400 configurations.
