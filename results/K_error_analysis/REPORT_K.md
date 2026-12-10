# Stage K — Error analysis of GambitRCA and corrections (calibration only)

**Rule followed:** the error analysis and the choice of corrections use only the calibration cases (TraceRCA 16, ShapleyIQ 143). Nothing was computed on the held-out cases.
- The gains below are estimated with leave-one-out (LOO) over the calibration set. In each case, the configuration is chosen on the other cases.
- Starting configurations (window chosen in Stage J):
  - base Δ: TraceRCA 3 min, ShapleyIQ 20 s;
  - frozen: TraceRCA only5 with τ=100 and 3 min; ShapleyIQ +1+2+3 with τ=20 and 3 s.

## 1. Error categories
Relation between the service ranked 1st and the root in the call graph (no labels). Files: calibration_cases.csv and categories.csv.

| Dataset | Configuration | Correct | Upstream (caller) | Downstream (callee) | Sibling | Unrelated | Multiple roots | A@1 calib. |
|---|---|---|---|---|---|---|---|---|
| TraceRCA | base Δ | 2 | 6 | 2 | 1 | 5 | — | 0.33 |
| TraceRCA | frozen | 2 | 5 | 2 | 1 | 6 | — | 0.33 |
| ShapleyIQ | base Δ | 46 | 44 | 5 | 3 | 36 | 9 | 0.55 |
| ShapleyIQ | frozen | 67 | 11 | 15 | 2 | 41 | 7 | 0.79 |

(The error columns count cases with A@1 < 1 in the mean over the incident windows.)

## 2. Mechanisms behind the categories
- **(A) The root has more slow calls during the incident, but loses on Δ.**
  - On TraceRCA this happens in 100% of the "upstream" and "sibling" errors.
  - Cause: Δ compares with the previous window, which, in the middle of the incident, is already contaminated.
- **(B) High-traffic services win on raw counts.**
  - This is the case for "unrelated" on TraceRCA and for 71% of "unrelated" in the frozen ShapleyIQ version. Here the root has fewer slow calls than the service ranked 1st.
- **(C) Callers inherit the child's latency.**
  - This is the case for "upstream" on ShapleyIQ: 44 cases with the base, the largest category.

## 3. Corrections
- **A — anchor to the incident onset:** Δ against the window before the onset, or sum since the onset.
- **B — normalise by the service's own history:** robust z of the slow-call count.
- **C — penalise callers explained by their child:** s_i' = s_i − γ·max_{children c} max(s_c, 0), with γ ∈ {0; 0.25; 0.5; 1}.

Grid: loc × acc × excl × τ {20, 50, 100} × 3 windows × γ = 432 configurations per dataset.

## 4. Gain estimated by LOO (calibration A@1)

| Dataset | Start | Current | A only | B only | C only | A+B | A+B+C | LOO gain of the best family [paired 95% CI] | Cases improved / worsened |
|---|---|---|---|---|---|---|---|---|---|
| TraceRCA | frozen | 0.33 | **0.50** | 0.34 | 0.33 | 0.50 | 0.50 | +0.17 [+0.02; +0.31] (A only) | 6 / 1 |
| TraceRCA | base Δ | 0.33 | **0.50** | 0.34 | 0.33 | 0.50 | 0.50 | — | — |
| ShapleyIQ | frozen | 0.79 | 0.78 | 0.78 | **0.86** | 0.78 | **0.88** | +0.07 [+0.04; +0.10] (C only); +0.09 [+0.05; +0.13] (A+B+C) | 32 / 5; 64 / 12 |
| ShapleyIQ | base Δ | 0.55 | 0.58 | 0.74 | 0.65 | 0.78 | **0.88** | — | — |

The configurations most often chosen under LOO:
- **TraceRCA:** anchored Δ (acc), exclusive latency, τ=20, 5 min window, γ=0.
- **ShapleyIQ:** static accumulated since the onset (static+acc), τ=20, 3 s window, γ=1, i.e. full penalty of the caller by its most suspicious child.

## 5. Reading
- **ShapleyIQ:** correction C (penalising callers explained by their child) helps the most, and consistently: it improves 32 cases and worsens 5. Combined with A, it takes calibration from 0.79 to 0.88 under LOO.
- **TraceRCA:** the correction that helps is A (anchoring to the onset). C does not help, because here the "upstream" errors come from the contaminated Δ and not from inherited latency. With 16 cases, the gain (+0.17) is uncertain, with a CI from +0.02 to +0.31.
- **Next step:** freeze these configurations and evaluate them once on the held-out cases, to confirm the gains. This needs your confirmation.

## Files
- **Scripts:** src/gambitrca/k_graphs.py, k_error_analysis.py and k_loo.py.
- **Results:** loo_results.csv and loo_matrix_*.csv.
