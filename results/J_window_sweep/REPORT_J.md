# Stage J — Effect of the window size on GambitRCA

**Protocol:** the same as Stage F.
- Localization given the incident, without ADMXGB. The metric is the mean over the windows intersecting the incident.
- Two configurations; in each one only the window varies:
  - base Δ (product, τ=50);
  - frozen Stage I configuration (TraceRCA: only5, τ=100; ShapleyIQ: +1+2+3, τ=20).
- For each window I use 5 grid offsets (0; 0.2; 0.4; 0.6; 0.8 of w).
- 95% CI by bootstrap at offset 0.
- The window is chosen on calibration only: highest mean A@1 over the offsets.

**Files:**
- Script: src/gambitrca/stage_J_window_sweep.py
- Figure: A1_vs_window.png
- Tables: summary.csv, selection.csv and all_offsets.csv

## Choice on calibration → result on the held-out cases

| Dataset | Configuration | Chosen window (calib.) | A@1 calib. | A@1 held-out, mean over offsets | A@1 held-out, offset 0 [95% CI] | A@3 held-out | AvgR held-out | Best window a posteriori on held-out (OPTIMISTIC) | Spearman calib. vs held-out |
|---|---|---|---|---|---|---|---|---|---|
| TraceRCA | base Δ | 3 min | 0.41 | 0.54 | 0.51 [0.33–0.71] | 0.68 | 4.01 | 3 min → 0.54 | 0.73 (p=0.016) |
| TraceRCA | frozen | 3 min | 0.43 | 0.56 | 0.51 [0.33–0.70] | 0.66 | 4.37 | 7 min → 0.59 | 0.60 (p=0.067) |
| ShapleyIQ | base Δ | 20 s | 0.54 | 0.56 | 0.57 [0.51–0.63] | 0.78 | 3.69 | 20 s → 0.56 | 1.00 |
| ShapleyIQ | frozen | 3 s | 0.80 | 0.79 | 0.79 [0.74–0.83] | 0.94 | 1.96 | 3 s → 0.79 | 0.98 |

## Reading

### ShapleyIQ
- The window matters a lot for base Δ: A@1 goes from 0.23 at 1 s to 0.56 at 20 s and drops to 0.22 at 60 s.
- With the best window, base Δ goes from 0.34 (5 s window, the one in Stage F) to 0.56.
- The frozen version is not very sensitive between 1 and 10 s (0.75–0.79) and only drops from 30 s on.
- The ranking of the windows on calibration transfers almost perfectly to the held-out cases (ρ = 0.98–1.00).

### TraceRCA
- Short to medium windows (3–10 min) are the best.
- From 15–20 min on, A@1 drops, and at 60 min it is 0.38.
- With 16/17 cases, the 95% CIs (±0.2) and the variation across offsets (up to 0.2) are larger than the differences between windows of 3 to 10 min. No window in that range is statistically better than another.
- Transfer from calibration to held-out is moderate (ρ = 0.60–0.73).
- The window chosen on calibration (3 min) gives 0.54–0.56 on the held-out cases. The best one a posteriori (7 min, 0.59) would be an optimistic choice.

### Note
- On TraceRCA, calibration has systematically lower A@1 than the held-out cases. The calibration cases are harder, but the shape of the curve is the same.
