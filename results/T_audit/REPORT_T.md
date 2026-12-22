# Stage T: audit analyses (2026-12-12)

Frozen configurations of the paper; held-out splits TraceRCA 17, ShapleyIQ 148, RCAEval 180; ties in expectation; abstention = rank n+1; bootstrap 1000 resamples, seed 20261208 (percentile 95% CI). Scripts: src/gambitrca/t_*.py, t_memory.sh; s_sensitivity.py --exps=alpha,alpha2,rq3.

# 1. Paired bootstrap
## (a) Paired bootstrap, GambitRCA − baseline (held-out / test cases)

| Dataset | GambitRCA | Baseline | N | ΔA@1 [95% CI] | P(ΔA@1>0) | ΔA@3 [95% CI] | P(ΔA@3>0) | ΔAvgR [95% CI] (neg. = better) | P(ΔAvgR>0) | A@1 wins/losses |
|---|---|---|---|---|---|---|---|---|---|---|
| tracerca | GambitRCA-P | ShapleyIQ | 17 | -0.03 [-0.09, 0.00] | 0.000 | -0.06 [-0.18, 0.00] | 0.000 | 0.59 [-0.71, 2.15] | 0.774 | 0/1 |
| tracerca | GambitRCA-P | TraceRCA | 17 | 0.09 [-0.06, 0.26] | 0.799 | 0.06 [-0.12, 0.24] | 0.619 | -0.24 [-1.88, 1.38] | 0.367 | 2/1 |
| tracerca | GambitRCA-P | MicroRank | 17 | 0.68 [0.47, 0.88] | 1.000 | 0.71 [0.47, 0.94] | 1.000 | -7.24 [-8.85, -5.47] | 0.000 | 12/0 |
| tracerca | GambitRCA-Δ | ShapleyIQ | 17 | -0.03 [-0.09, 0.00] | 0.000 | -0.06 [-0.18, 0.00] | 0.000 | 0.91 [-0.18, 2.41] | 0.897 | 0/1 |
| tracerca | GambitRCA-Δ | TraceRCA | 17 | 0.09 [-0.06, 0.26] | 0.799 | 0.06 [-0.12, 0.24] | 0.619 | 0.09 [-1.32, 1.62] | 0.503 | 2/1 |
| tracerca | GambitRCA-Δ | MicroRank | 17 | 0.68 [0.47, 0.88] | 1.000 | 0.71 [0.47, 0.94] | 1.000 | -6.91 [-8.74, -4.82] | 0.000 | 12/0 |
| tracerca | GambitRCA-Δ | GambitRCA-P | 17 | 0.00 [0.00, 0.00] | 0.000 | 0.00 [0.00, 0.00] | 0.000 | 0.32 [0.00, 0.82] | 0.957 | 0/0 |
| shapleyiq | GambitRCA-P | ShapleyIQ | 148 | -0.04 [-0.05, -0.02] | 0.000 | -0.03 [-0.05, -0.01] | 0.000 | 0.25 [0.09, 0.48] | 1.000 | 0/32 |
| shapleyiq | GambitRCA-P | TraceRCA | 148 | 0.80 [0.75, 0.85] | 1.000 | 0.84 [0.77, 0.89] | 1.000 | -13.56 [-14.50, -12.43] | 0.000 | 135/3 |
| shapleyiq | GambitRCA-P | MicroRank | 148 | 0.72 [0.66, 0.79] | 1.000 | 0.64 [0.57, 0.71] | 1.000 | -8.28 [-9.54, -7.06] | 0.000 | 121/3 |
| rcaeval | GambitRCA-P | ShapleyIQ | 180 | 0.04 [-0.00, 0.08] | 0.974 | 0.02 [-0.03, 0.08] | 0.805 | -0.24 [-0.41, -0.06] | 0.003 | 13/9 |
| rcaeval | GambitRCA-P | TraceRCA | 180 | -0.16 [-0.26, -0.07] | 0.000 | 0.07 [-0.02, 0.16] | 0.935 | -3.57 [-4.78, -2.45] | 0.000 | 27/57 |
| rcaeval | GambitRCA-P | MicroRank | 180 | 0.00 [-0.05, 0.06] | 0.553 | 0.21 [0.13, 0.30] | 1.000 | -3.72 [-4.52, -2.93] | 0.000 | 19/21 |
| rcaeval | GambitRCA-Δ | ShapleyIQ | 180 | 0.31 [0.25, 0.37] | 1.000 | 0.18 [0.12, 0.24] | 1.000 | -0.49 [-0.86, -0.09] | 0.009 | 80/5 |
| rcaeval | GambitRCA-Δ | TraceRCA | 180 | 0.11 [0.03, 0.18] | 0.997 | 0.23 [0.16, 0.30] | 1.000 | -3.82 [-4.87, -2.76] | 0.000 | 57/28 |
| rcaeval | GambitRCA-Δ | MicroRank | 180 | 0.27 [0.19, 0.35] | 1.000 | 0.37 [0.29, 0.45] | 1.000 | -3.97 [-4.86, -3.11] | 0.000 | 85/19 |
| rcaeval | GambitRCA-Δ | GambitRCA-P | 180 | 0.27 [0.22, 0.33] | 1.000 | 0.16 [0.11, 0.21] | 1.000 | -0.25 [-0.55, 0.09] | 0.070 | 79/3 |

## Check: means recomputed from the per-case files (should match Table 3)

| Dataset | Method | N | A@1 [95% CI] | A@3 | AvgR |
|---|---|---|---|---|---|
| tracerca | GambitRCA-P | 17 | 0.68 [0.47, 0.88] | 0.71 | 3.29 |
| tracerca | GambitRCA-Δ | 17 | 0.68 [0.47, 0.88] | 0.71 | 3.62 |
| tracerca | ShapleyIQ | 17 | 0.71 [0.47, 0.94] | 0.76 | 2.71 |
| tracerca | MicroRank | 17 | 0.00 [0.00, 0.00] | 0.00 | 10.53 |
| tracerca | TraceRCA | 17 | 0.59 [0.35, 0.82] | 0.65 | 3.53 |
| shapleyiq | GambitRCA-P | 148 | 0.87 [0.84, 0.91] | 0.97 | 1.35 |
| shapleyiq | GambitRCA-Δ | 148 | 0.87 [0.84, 0.91] | 0.97 | 1.35 |
| shapleyiq | ShapleyIQ | 148 | 0.91 [0.87, 0.94] | 1.00 | 1.10 |
| shapleyiq | MicroRank | 148 | 0.15 [0.10, 0.20] | 0.33 | 9.63 |
| shapleyiq | TraceRCA | 148 | 0.07 [0.03, 0.12] | 0.14 | 14.92 |
| rcaeval | GambitRCA-P | 180 | 0.23 [0.18, 0.29] | 0.58 | 3.32 |
| rcaeval | GambitRCA-Δ | 180 | 0.50 [0.43, 0.57] | 0.74 | 3.08 |
| rcaeval | ShapleyIQ | 180 | 0.19 [0.14, 0.26] | 0.56 | 3.56 |
| rcaeval | TraceRCA | 180 | 0.39 [0.33, 0.47] | 0.51 | 6.89 |
| rcaeval | MicroRank | 180 | 0.23 [0.17, 0.29] | 0.37 | 7.04 |

Sensitivity CIs: paired_bootstrap/sensitivity_ci.md

# 2. Alpha sweep and RQ3 isolation

## (a) GambitRCA-P0 (P_orig) alpha sweep — reference horizon H = 20 normal windows, ranking only once >= 10 are available (Table 5 horizon), eps = 1e-6, gamma = 0, tau = 50 ms, 5-tick windows, offset 0

| Dataset | Split | alpha | N | A@1 [95% CI] | A@3 | AvgR | Coverage | Onset A@1 | Sust. A@1 (N_s) |
|---|---|---|---|---|---|---|---|---|---|
| tracerca | calibration | 0 | 16 | 0.25 [0.06, 0.45] | 0.42 | 6.94 | 0.75 | 0.25 | 0.27 (15) |
| tracerca | calibration | 0.25 | 16 | 0.25 [0.06, 0.44] | 0.38 | 7.30 | 0.75 | 0.25 | 0.27 (15) |
| tracerca | calibration | 0.5 | 16 | 0.28 [0.09, 0.50] | 0.38 | 7.30 | 0.75 | 0.31 | 0.27 (15) |
| tracerca | calibration | 0.75 | 16 | 0.25 [0.06, 0.47] | 0.41 | 7.33 | 0.75 | 0.31 | 0.20 (15) |
| tracerca | calibration | 1 | 16 | 0.25 [0.06, 0.47] | 0.38 | 7.47 | 0.75 | 0.31 | 0.20 (15) |
| tracerca | evaluation | 0 | 17 | 0.59 [0.35, 0.82] | 0.71 | 4.10 | 0.88 | 0.59 | 0.46 (13) |
| tracerca | evaluation | 0.25 | 17 | 0.59 [0.35, 0.82] | 0.71 | 4.03 | 0.88 | 0.59 | 0.46 (13) |
| tracerca | evaluation | 0.5 | 17 | 0.62 [0.41, 0.82] | 0.71 | 4.00 | 0.88 | 0.65 | 0.46 (13) |
| tracerca | evaluation | 0.75 | 17 | 0.59 [0.35, 0.79] | 0.71 | 4.00 | 0.88 | 0.65 | 0.38 (13) |
| tracerca | evaluation | 1 | 17 | 0.59 [0.35, 0.79] | 0.71 | 3.93 | 0.88 | 0.65 | 0.38 (13) |
| shapleyiq | calibration | 0 | 143 | 0.57 [0.51, 0.63] | 0.89 | 2.14 | 1.00 | 0.42 | 0.59 (143) |
| shapleyiq | calibration | 0.25 | 143 | 0.58 [0.53, 0.64] | 0.88 | 2.12 | 1.00 | 0.44 | 0.60 (143) |
| shapleyiq | calibration | 0.5 | 143 | 0.53 [0.48, 0.58] | 0.88 | 2.20 | 1.00 | 0.50 | 0.53 (143) |
| shapleyiq | calibration | 0.75 | 143 | 0.50 [0.45, 0.55] | 0.86 | 2.29 | 1.00 | 0.53 | 0.49 (143) |
| shapleyiq | calibration | 1 | 143 | 0.36 [0.33, 0.39] | 0.60 | 4.95 | 1.00 | 0.49 | 0.33 (143) |
| shapleyiq | evaluation | 0 | 148 | 0.63 [0.57, 0.69] | 0.91 | 2.02 | 0.99 | 0.53 | 0.65 (147) |
| shapleyiq | evaluation | 0.25 | 148 | 0.64 [0.59, 0.70] | 0.90 | 2.04 | 0.99 | 0.56 | 0.66 (147) |
| shapleyiq | evaluation | 0.5 | 148 | 0.57 [0.53, 0.62] | 0.90 | 2.12 | 0.99 | 0.56 | 0.58 (147) |
| shapleyiq | evaluation | 0.75 | 148 | 0.53 [0.49, 0.58] | 0.89 | 2.21 | 0.99 | 0.59 | 0.53 (147) |
| shapleyiq | evaluation | 1 | 148 | 0.35 [0.32, 0.38] | 0.59 | 5.12 | 0.99 | 0.55 | 0.32 (147) |
| rcaeval | calibration | 0 | 60 | 0.00 [0.00, 0.00] | 0.00 | 17.88 | 0.00 | 0.00 | 0.00 (60) |
| rcaeval | calibration | 0.25 | 60 | 0.00 [0.00, 0.00] | 0.00 | 17.88 | 0.00 | 0.00 | 0.00 (60) |
| rcaeval | calibration | 0.5 | 60 | 0.00 [0.00, 0.00] | 0.00 | 17.88 | 0.00 | 0.00 | 0.00 (60) |
| rcaeval | calibration | 0.75 | 60 | 0.00 [0.00, 0.00] | 0.00 | 17.88 | 0.00 | 0.00 | 0.00 (60) |
| rcaeval | calibration | 1 | 60 | 0.00 [0.00, 0.00] | 0.00 | 17.88 | 0.00 | 0.00 | 0.00 (60) |
| rcaeval | evaluation | 0 | 180 | 0.00 [0.00, 0.00] | 0.00 | 17.47 | 0.00 | 0.00 | 0.00 (178) |
| rcaeval | evaluation | 0.25 | 180 | 0.00 [0.00, 0.00] | 0.00 | 17.47 | 0.00 | 0.00 | 0.00 (178) |
| rcaeval | evaluation | 0.5 | 180 | 0.00 [0.00, 0.00] | 0.00 | 17.47 | 0.00 | 0.00 | 0.00 (178) |
| rcaeval | evaluation | 0.75 | 180 | 0.00 [0.00, 0.00] | 0.00 | 17.47 | 0.00 | 0.00 | 0.00 (178) |
| rcaeval | evaluation | 1 | 180 | 0.00 [0.00, 0.00] | 0.00 | 17.47 | 0.00 | 0.00 | 0.00 (178) |

## (a2) GambitRCA-P0 (P_orig) alpha sweep — reference horizon H = 20 normal windows, ranking once >= 2 are available (additional), eps = 1e-6, gamma = 0, tau = 50 ms, 5-tick windows, offset 0

| Dataset | Split | alpha | N | A@1 [95% CI] | A@3 | AvgR | Coverage | Onset A@1 | Sust. A@1 (N_s) |
|---|---|---|---|---|---|---|---|---|---|
| tracerca | calibration | 0 | 16 | 0.35 [0.13, 0.56] | 0.55 | 5.11 | 0.94 | 0.38 | 0.33 (15) |
| tracerca | calibration | 0.25 | 16 | 0.34 [0.12, 0.56] | 0.50 | 5.41 | 0.94 | 0.38 | 0.33 (15) |
| tracerca | calibration | 0.5 | 16 | 0.38 [0.19, 0.59] | 0.50 | 5.31 | 0.94 | 0.44 | 0.33 (15) |
| tracerca | calibration | 0.75 | 16 | 0.31 [0.12, 0.50] | 0.53 | 5.34 | 0.94 | 0.44 | 0.20 (15) |
| tracerca | calibration | 1 | 16 | 0.31 [0.12, 0.50] | 0.50 | 5.75 | 0.94 | 0.44 | 0.20 (15) |
| tracerca | evaluation | 0 | 17 | 0.59 [0.35, 0.82] | 0.74 | 3.22 | 1.00 | 0.59 | 0.46 (13) |
| tracerca | evaluation | 0.25 | 17 | 0.59 [0.35, 0.82] | 0.76 | 3.07 | 1.00 | 0.59 | 0.46 (13) |
| tracerca | evaluation | 0.5 | 17 | 0.62 [0.41, 0.82] | 0.76 | 3.04 | 1.00 | 0.65 | 0.46 (13) |
| tracerca | evaluation | 0.75 | 17 | 0.62 [0.41, 0.82] | 0.76 | 3.01 | 1.00 | 0.65 | 0.46 (13) |
| tracerca | evaluation | 1 | 17 | 0.62 [0.41, 0.82] | 0.76 | 2.90 | 1.00 | 0.65 | 0.46 (13) |
| shapleyiq | calibration | 0 | 143 | 0.57 [0.51, 0.63] | 0.89 | 2.14 | 1.00 | 0.42 | 0.59 (143) |
| shapleyiq | calibration | 0.25 | 143 | 0.58 [0.53, 0.64] | 0.88 | 2.12 | 1.00 | 0.44 | 0.60 (143) |
| shapleyiq | calibration | 0.5 | 143 | 0.53 [0.48, 0.58] | 0.88 | 2.20 | 1.00 | 0.50 | 0.53 (143) |
| shapleyiq | calibration | 0.75 | 143 | 0.50 [0.45, 0.55] | 0.86 | 2.29 | 1.00 | 0.53 | 0.49 (143) |
| shapleyiq | calibration | 1 | 143 | 0.36 [0.33, 0.39] | 0.60 | 4.95 | 1.00 | 0.49 | 0.33 (143) |
| shapleyiq | evaluation | 0 | 148 | 0.63 [0.57, 0.69] | 0.91 | 2.02 | 0.99 | 0.53 | 0.65 (147) |
| shapleyiq | evaluation | 0.25 | 148 | 0.64 [0.59, 0.70] | 0.90 | 2.04 | 0.99 | 0.56 | 0.66 (147) |
| shapleyiq | evaluation | 0.5 | 148 | 0.57 [0.53, 0.62] | 0.90 | 2.12 | 0.99 | 0.56 | 0.58 (147) |
| shapleyiq | evaluation | 0.75 | 148 | 0.53 [0.49, 0.58] | 0.89 | 2.21 | 0.99 | 0.59 | 0.53 (147) |
| shapleyiq | evaluation | 1 | 148 | 0.35 [0.32, 0.38] | 0.59 | 5.12 | 0.99 | 0.55 | 0.32 (147) |
| rcaeval | calibration | 0 | 60 | 0.41 [0.29, 0.53] | 0.53 | 7.34 | 0.65 | 0.42 | 0.41 (60) |
| rcaeval | calibration | 0.25 | 60 | 0.39 [0.28, 0.51] | 0.54 | 7.40 | 0.65 | 0.40 | 0.38 (60) |
| rcaeval | calibration | 0.5 | 60 | 0.29 [0.20, 0.40] | 0.54 | 7.47 | 0.65 | 0.37 | 0.23 (60) |
| rcaeval | calibration | 0.75 | 60 | 0.19 [0.12, 0.27] | 0.51 | 7.65 | 0.65 | 0.23 | 0.16 (60) |
| rcaeval | calibration | 1 | 60 | 0.14 [0.08, 0.21] | 0.37 | 9.07 | 0.65 | 0.17 | 0.12 (60) |
| rcaeval | evaluation | 0 | 180 | 0.35 [0.29, 0.41] | 0.50 | 6.89 | 0.69 | 0.32 | 0.36 (178) |
| rcaeval | evaluation | 0.25 | 180 | 0.35 [0.29, 0.41] | 0.51 | 6.86 | 0.69 | 0.32 | 0.36 (178) |
| rcaeval | evaluation | 0.5 | 180 | 0.33 [0.27, 0.38] | 0.52 | 6.88 | 0.69 | 0.32 | 0.32 (178) |
| rcaeval | evaluation | 0.75 | 180 | 0.22 [0.17, 0.27] | 0.51 | 7.02 | 0.69 | 0.17 | 0.25 (178) |
| rcaeval | evaluation | 1 | 180 | 0.17 [0.13, 0.21] | 0.40 | 8.45 | 0.69 | 0.17 | 0.18 (178) |

## (b) RQ3 isolation by phase — held-out / test cases, A@1 [95% CI]

| Variant | tracerca onset | tracerca sust. | shapleyiq onset | shapleyiq sust. | rcaeval onset | rcaeval sust. |
|---|---|---|---|---|---|---|
| Î0 (window-to-window Δ, γ=0) | 0.65 [0.41, 0.88] | 0.46 [0.23, 0.69] | 0.55 [0.48, 0.62] | 0.31 [0.28, 0.34] | 0.22 [0.16, 0.29] | 0.22 [0.17, 0.28] |
| Î0 + caller penalty (γ=1) | 0.65 [0.41, 0.88] | 0.46 [0.23, 0.69] | 0.71 [0.63, 0.77] | 0.42 [0.39, 0.45] | 0.27 [0.21, 0.33] | 0.26 [0.20, 0.31] |
| static per-window a (γ=0) | 0.65 [0.41, 0.88] | 0.62 [0.38, 0.85] | 0.50 [0.42, 0.57] | 0.58 [0.51, 0.64] | 0.18 [0.13, 0.24] | 0.22 [0.16, 0.28] |
| static + caller penalty (γ=1) | 0.65 [0.41, 0.88] | 0.62 [0.38, 0.85] | 0.72 [0.65, 0.78] | 0.87 [0.83, 0.90] | 0.20 [0.14, 0.26] | 0.25 [0.19, 0.31] |
| P with γ=0 (persistence only) | 0.65 [0.41, 0.88] | 0.62 [0.38, 0.85] | 0.50 [0.42, 0.57] | 0.60 [0.52, 0.67] | 0.18 [0.13, 0.24] | 0.21 [0.16, 0.28] |
| P (persistence + penalty, γ=1) | 0.65 [0.41, 0.88] | 0.62 [0.38, 0.85] | 0.72 [0.65, 0.78] | 0.91 [0.87, 0.94] | 0.20 [0.14, 0.26] | 0.25 [0.19, 0.31] |
| N / N_s | 17 | 13 | 148 | 147 | 180 | 178 |

### Paired bootstrap of sustained-phase A@1 differences (held-out; cases with a sustained phase; resampling cases jointly)

| Dataset | Difference | N_s | mean diff [95% CI] | P(diff > 0) | wins/losses |
|---|---|---|---|---|---|
| tracerca | P (γ=0) − static (γ=0) | 13 | 0.00 [0.00, 0.00] | 0.000 | 0/0 |
| tracerca | P (γ=0) − Î0 (γ=0) | 13 | 0.15 [0.00, 0.38] | 0.897 | 2/0 |
| tracerca | P (γ=1) − static + penalty (γ=1) | 13 | 0.00 [0.00, 0.00] | 0.000 | 0/0 |
| shapleyiq | P (γ=0) − static (γ=0) | 147 | 0.02 [-0.01, 0.04] | 0.889 | 32/20 |
| shapleyiq | P (γ=0) − Î0 (γ=0) | 147 | 0.29 [0.23, 0.35] | 1.000 | 98/33 |
| shapleyiq | P (γ=1) − static + penalty (γ=1) | 147 | 0.04 [0.02, 0.06] | 1.000 | 32/4 |
| rcaeval | P (γ=0) − static (γ=0) | 178 | -0.00 [-0.01, 0.00] | 0.000 | 0/1 |
| rcaeval | P (γ=0) − Î0 (γ=0) | 178 | -0.01 [-0.07, 0.04] | 0.319 | 25/33 |
| rcaeval | P (γ=1) − static + penalty (γ=1) | 178 | -0.00 [-0.02, 0.01] | 0.284 | 1/2 |

# 3. Same capped traces on RCAEval (test, 180)

Incident traffic for every method = the <=2000 incident traces (trace start >= injection) drawn with default_rng(0) for ShapleyIQ/MicroRank in Stage L (149 of 180 cases capped). GambitRCA-P/Δ and TraceRCA keep all pre-onset traces (and their spans after the injection), as before; MicroRank keeps its own normal reference (<=8000 pre-onset traces, default_rng(1)); ShapleyIQ uses no normal traffic. ShapleyIQ/MicroRank rows are the unchanged Stage L runs.

| Method | Input (incident traffic) | A@1 [95% CI] | A@3 | AvgR | uncapped A@1 [95% CI] | A@3 | AvgR | capped − uncapped A@1 [95% CI] | cases changed |
|---|---|---|---|---|---|---|---|---|---|
| GambitRCA-P | same ≤2000 traces | 0.21 [0.16, 0.28] | 0.56 | 3.44 | 0.23 [0.18, 0.29] | 0.58 | 3.32 | -0.02 [-0.04, +0.00] | 4 |
| GambitRCA-Δ | same ≤2000 traces | 0.54 [0.48, 0.60] | 0.73 | 3.41 | 0.50 [0.43, 0.57] | 0.74 | 3.08 | +0.04 [+0.00, +0.07] | 47 |
| GambitRCA-P (rcaeval_m_test path) | same ≤2000 traces | 0.21 [0.16, 0.28] | 0.56 | 3.44 | 0.23 [0.18, 0.29] | 0.58 | 3.32 | -0.02 [-0.04, +0.00] | 4 |
| TraceRCA | same ≤2000 traces | 0.39 [0.32, 0.47] | 0.48 | 7.16 | 0.39 [0.33, 0.47] | 0.51 | 6.89 | +0.00 [-0.02, +0.02] | 4 |
| ShapleyIQ | same ≤2000 traces (unchanged run) | 0.19 [0.14, 0.26] | 0.56 | 3.56 | 0.19 [0.14, 0.26] | 0.56 | 3.56 | +0.00 [+0.00, +0.00] | 0 |
| MicroRank | same ≤2000 traces (unchanged run) | 0.23 [0.17, 0.29] | 0.37 | 7.04 | 0.23 [0.17, 0.29] | 0.37 | 7.04 | +0.00 [+0.00, +0.00] | 0 |

| Comparison (same capped input) | ΔA@1 [95% CI] | P(Δ>0) | ΔAvgR [95% CI] |
|---|---|---|---|
| GambitRCA-P − ShapleyIQ | +0.02 [-0.01, +0.06] | 0.857 | -0.12 [-0.31, +0.05] |
| GambitRCA-P − TraceRCA | -0.18 [-0.28, -0.09] | 0.000 | -3.72 [-4.98, -2.61] |
| GambitRCA-P − MicroRank | -0.01 [-0.07, +0.04] | 0.333 | -3.61 [-4.41, -2.82] |
| GambitRCA-Δ − ShapleyIQ | +0.34 [+0.28, +0.41] | 1.000 | -0.15 [-0.71, +0.49] |
| GambitRCA-Δ − TraceRCA | +0.14 [+0.08, +0.21] | 1.000 | -3.75 [-4.77, -2.73] |
| GambitRCA-Δ − MicroRank | +0.31 [+0.23, +0.40] | 1.000 | -3.64 [-4.71, -2.62] |

# 4. Peak memory and wall time (one method per process, /usr/bin/time -l, Mac mini M4 24 GB)

| Dataset | Method | Peak RSS (MiB) | Wall time (s) |
|---|---|---|---|
| tracerca | GambitRCA-P | 130 | 0.4 |
| tracerca | GambitRCA-Δ | 131 | 0.3 |
| tracerca | GambitRCA-prep | 1,894 | 61.0 |
| tracerca | ShapleyIQ | 8,321 | 66.3 |
| tracerca | TraceRCA | 6,964 | 62.7 |
| tracerca | MicroRank | 8,716 | 157.3 |
| shapleyiq | GambitRCA-P | 241 | 3.5 |
| shapleyiq | GambitRCA-Δ | 241 | 3.5 |
| shapleyiq | ShapleyIQ | 220 | 3.2 |
| shapleyiq | TraceRCA | 385 | 9.6 |
| shapleyiq | MicroRank | 794 | 5.2 |
| rcaeval | GambitRCA-P | 1,587 | 35.5 |
| rcaeval | GambitRCA-Δ | 1,934 | 105.1 |
| rcaeval | ShapleyIQ | 1,502 | 3,142.7 |
| rcaeval | TraceRCA | 7,434 | 279.4 |
| rcaeval | MicroRank | 1,831 | 434.9 |
