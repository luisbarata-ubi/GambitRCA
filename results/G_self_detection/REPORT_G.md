# Stage G — GambitRCA as a detector, without ADMXGB (commit 816ded1)

## Configuration
- Code: src/gambitrca/self_detection.py. The full definition is in the docstring and in run_meta.json.
- Selection = all calls; τ=50; product construction; α=0.5.
- P/RobustZ reference: median/MAD of all earlier windows in H_ref, with no external detector. H_ref = 120/60 min on TraceRCA and 30/5 s on ShapleyIQ.
- Detection score per window:
  - Δ: max_i max(Δ_i, 0).
  - P: max_i [α·Δ⁺_i/(MAD_i+ε) + (1−α)·L_i]. I do not use max R_P because, with the unit normalisation, it is always 1.
  - RobustZ: max_i L_i.
  - Normalised static: robust z of the total Σa_i; the ranking uses the raw a_i.
  - A window without a score (abstention) raises no alarm.
- Labels used only for evaluation: a window is positive if it intersects an injection. Positives follow the Stage C split. Negatives are split into alternating 1 h blocks between calibration and evaluation. On ShapleyIQ, the negatives are the seconds of the traces without a scenario.
- Threshold: maximum F1 over the calibration windows.
- End to end on the evaluation cases: a hit requires some window of the case to pass the threshold and the root to be in the top-k at the first window that passes. Otherwise A@k=0 and the rank is n+1. 95% CI by bootstrap over cases (1000 resamples).
- False alarms per hour = alarms in the evaluation negative windows / hours observed in those windows.

## TraceRCA (17 evaluation cases; evaluation with 51/741 pos/neg windows at 2 min and 30/289 at 5 min)

| Window | Method | ROC-AUC | AP | Precision | Recall | False alarms/h | Cases detected | A@1 [95% CI] | A@3 | AvgR |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 min | Δ | 0.79 | 0.33 | 0.30 | 0.37 | 1.78 | 0.65 | 0.47 [0.24–0.71] | 0.53 | 6.59 |
| 2 min | P | 0.73 | 0.20 | 0.24 | 0.55 | 3.56 | 0.65 | 0.47 [0.23–0.71] | 0.53 | 6.88 |
| 2 min | RobustZ | 0.75 | 0.21 | 0.24 | 0.51 | 3.32 | 0.59 | 0.41 [0.18–0.65] | 0.53 | 7.06 |
| 2 min | Normalised static | 0.68 | 0.20 | 0.23 | 0.25 | 1.78 | 0.35 | 0.29 [0.06–0.53] | 0.35 | 9.47 |
| 5 min | Δ | 0.89 | 0.49 | 0.38 | 0.73 | 1.49 | 0.94 | 0.65 [0.41–0.88] | 0.71 | 3.71 |
| 5 min | P | 0.75 | 0.26 | 0.33 | 0.57 | 1.45 | 0.65 | 0.47 [0.24–0.71] | 0.53 | 6.71 |
| 5 min | RobustZ | 0.76 | 0.26 | 0.37 | 0.53 | 1.12 | 0.59 | 0.41 [0.18–0.65] | 0.53 | 7.03 |
| 5 min | Normalised static | 0.69 | 0.25 | 0.24 | 0.40 | 1.54 | 0.41 | 0.29 [0.06–0.53] | 0.41 | 8.82 |

## ShapleyIQ (148 evaluation scenarios)

| Window | Method | ROC-AUC | AP | Cases detected | A@1 [95% CI] | A@3 | AvgR |
|---|---|---|---|---|---|---|---|
| 1 s | Δ | 0.71 | 0.92 | 1.00 | 0.22 [0.16–0.29] | 0.36 | 10.80 |
| 1 s | P | 0.80 | 0.94 | 0.99 | 0.31 [0.25–0.37] | 0.57 | 5.39 |
| 1 s | RobustZ | 0.80 | 0.94 | 0.99 | 0.30 [0.24–0.36] | 0.52 | 5.86 |
| 1 s | Normalised static | 0.82 | 0.94 | 0.99 | 0.41 [0.34–0.48] | 0.68 | 4.20 |
| 5 s | Δ | 0.52 | 0.77 | 0.99 | 0.39 [0.32–0.47] | 0.61 | 6.87 |
| 5 s | P | 0.48 | 0.73 | 0.99 | 0.40 [0.33–0.48] | 0.66 | 4.45 |
| 5 s | RobustZ | 0.48 | 0.73 | 0.99 | 0.40 [0.33–0.49] | 0.66 | 4.45 |
| 5 s | Normalised static | 0.52 | 0.75 | 0.99 | 0.57 [0.50–0.65] | 0.90 | 2.10 |
| 60 s | Δ | 0.49 | 0.76 | 0.61 | 0.22 | 0.30 | 12.57 |
| 60 s | P, RobustZ, Static | — | — | 0.00 | 0.00 | 0.00 | 18.00 |

Notes on ShapleyIQ:
- At 60 s, P, RobustZ and the normalised static always abstain, for lack of a reference.
- At 5 s the AUC is close to 0.5. The maximum-F1 threshold fires on almost every window with a score, because there are 5,463 positives against 1,111 negatives at 1 s.
- False alarms per hour are 891–1,954 at 1 s and 1,128 at 5 s. They have no operational meaning: the negatives are isolated seconds of traces spread over 20 days.

## Reading
- **TraceRCA:** self-detection by Δ at 5 min works as a weak-to-moderate detector (AUC 0.89, AP 0.49, 1.5 false alarms/h, precision 0.38). It detects 16 of the 17 cases and localizes with an A@1 of 0.65 [0.41–0.88], the same level Δ had with ADMXGB-trace in Stage C (0.65). P, RobustZ and the normalised static detect worse.
- **ShapleyIQ:** the dataset does not allow evaluating detection without an external detector. The scenarios are isolated, about 36 s long, with no adjacent normal period, and the negatives are scattered seconds. What is measured is essentially localization, and there the normalised static is the best (A@1 0.57 at 5 s).
- **Comparability:** in this stage the end-to-end metric uses the first alarmed window, whereas Stages A–E use the mean over all incident windows. The numbers are not directly comparable.

## Costs
- TraceRCA: 1.3 s and 139 MB. ShapleyIQ: 2.0 s and 196 MB.
