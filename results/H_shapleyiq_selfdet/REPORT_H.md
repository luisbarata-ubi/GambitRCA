# Stage H — self-detection (without ADMXGB) on ShapleyIQ, SEMI-SYNTHETIC timeline (commit 158caea)

## What is real and what is constructed
- **Measured on real data**
  - The scenario traces, with their original times, and the injections (root and interval).
  - The "normal" traces, which are the 3,584 traces in traces/ without a scenario, from 2022-03-26 to 04-14. The scenarios are from 04-06 to 04-15.
  - The scores and rankings computed on those traces.
  - TraceRCA: it is a real continuous time series and was evaluated with the same code (selection = all calls).
- **Constructed (semi-synthetic)**
  - Before each scenario I prepend a normal block of B seconds (60, 120 or 300).
  - The block uses normal traces sampled without replacement within the scenario, at the scenario's own traces/s rate.
  - Each trace starts at a uniform instant of the block and keeps its internal times.
  - Each scenario becomes a series. 3 resampling seeds are used (1, 2, 3).
  - Everything involving the normal windows depends on this construction: AUC, AP, false alarms, threshold and the reference of P/RobustZ/normalised static. That includes detection and, indirectly, the end-to-end results.

## Configuration
- Evaluator src/gambitrca/self_detection.py, the same as in Stage G, now with delay, false alarms and the incident-window mean.
- Selection = all calls; τ=50; product; α=0.5.
- H_ref = 60 s, minimum 20 s, fixed in advance. Without an external detector, the reference uses all earlier windows.
- Windows of 1, 2, 5 and 10 s.
- Threshold = maximum F1 over the windows of the 143 calibration scenarios (positives and their normal block). Results on the 148 evaluation scenarios.
- End-to-end metrics:
  - "1st window": a hit if there is an alarm and the root is in the top-k at the first alarmed window.
  - "incident mean": mean over all incident windows, where a window without an alarm counts as a failure.
  - 95% CI by bootstrap over cases (1000 resamples).
- Delay = end of the first alarmed window − injection start.

## ShapleyIQ results, B=120 s, seed 1

| Window | Method | ROC-AUC | AP | Detected | Delay (median) | False alarms/min | A@1 1st window [95% CI] | A@3 | AvgR | A@1 incident mean [95% CI] | A@3 | AvgR |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 s | Δ | 0.49 | 0.23 | 1.00 | 1 s | 59.5 | 0.49 [0.42–0.56] | 0.90 | 2.31 | 0.23 [0.21–0.25] | 0.43 | 8.79 |
| 1 s | P | 0.59 | 0.27 | 1.00 | 1 s | 50.0 | 0.50 [0.43–0.58] | 0.92 | 1.92 | 0.30 [0.27–0.33] | 0.62 | 4.69 |
| 1 s | RobustZ | 0.60 | 0.28 | 1.00 | 1 s | 50.0 | 0.51 | 0.91 | 2.08 | 0.33 | 0.63 | 4.65 |
| 1 s | Normalised static | 0.59 | 0.26 | 1.00 | 1 s | 50.0 | 0.48 | 0.92 | 1.99 | 0.35 | 0.65 | 4.50 |
| 2 s | Δ | 0.41 | 0.20 | 1.00 | 1 s | 29.5 | 0.51 | 0.87 | 2.76 | 0.29 | 0.48 | 8.61 |
| 2 s | P | 0.53 | 0.24 | 1.00 | 1 s | 25.0 | 0.51 | 0.94 | 1.90 | 0.43 | 0.78 | 3.25 |
| 2 s | RobustZ | 0.55 | 0.26 | 1.00 | 1 s | 25.0 | 0.52 | 0.91 | 1.93 | 0.46 | 0.79 | 3.20 |
| 2 s | Normalised static | 0.58 | 0.25 | 1.00 | 1 s | 25.0 | 0.51 | 0.91 | 1.88 | 0.48 | 0.82 | 2.94 |
| 5 s | Δ | 0.35 | 0.19 | 0.99 | 3 s | 11.5 | 0.55 [0.48–0.63] | 0.85 | 2.77 | 0.34 [0.31–0.37] | 0.54 | 7.90 |
| 5 s | P | 0.46 | 0.22 | 0.99 | 3 s | 9.9 | 0.56 [0.49–0.65] | 0.91 | 2.06 | 0.53 [0.48–0.57] | 0.86 | 2.45 |
| 5 s | RobustZ | 0.48 | 0.24 | 0.99 | 3 s | 9.9 | 0.54 | 0.85 | 2.44 | 0.56 | 0.88 | 2.42 |
| 5 s | Normalised static | 0.55 | 0.25 | 0.99 | 3 s | 9.9 | 0.50 | 0.83 | 2.30 | 0.56 [0.50–0.62] | 0.90 | 2.10 |
| 10 s | Δ | 0.40 | 0.21 | 0.99 | 6 s | 5.5 | 0.53 | 0.79 | 3.07 | 0.42 | 0.64 | 6.25 |
| 10 s | P | 0.48 | 0.24 | 0.99 | 6 s | 4.9 | 0.48 | 0.82 | 2.55 | 0.55 | 0.87 | 2.32 |
| 10 s | RobustZ | 0.49 | 0.26 | 0.99 | 6 s | 4.9 | 0.47 | 0.79 | 2.78 | 0.57 | 0.87 | 2.33 |
| 10 s | Normalised static | 0.53 | 0.24 | 0.99 | 6 s | 4.8 | 0.45 | 0.75 | 2.58 | 0.55 | 0.89 | 2.12 |

**Detection fails.**
- The AUC is between 0.35 and 0.60, i.e. at chance level or below.
- The maximum-F1 threshold fires on every window with a score, including those of the normal block: one alarm per window, e.g. 50–60/min at 1 s. So "detected ≈ 1.00" and "delay ≈ 1 window" are artefacts of that threshold, not detection.
- **Measured cause.** Per second, the "normal" traffic of traces/ has latencies equal to or higher than those of the scenarios. Total per second: median maximum latency of 1,001 ms in the normal block against 830 ms in the scenarios. Only at the root does latency go up (median 504 against 397 ms; p90 2,005 against 1,020 ms). The normal traces come from other days and another state of the system, so they cannot serve as a baseline for the scenarios' load.
- End-to-end localization thus becomes, in practice, localization with an alarm in every window.

## Sensitivity (3 seeds × B = 60, 120, 300 s; mean [min–max] over the seeds)
- **AUC at 5 s:**

  | Method | B=60 | B=120 | B=300 |
  |---|---|---|---|
  | Δ | 0.38 | 0.35 | 0.33 |
  | P | 0.58 | 0.47 | 0.40 |
  | RobustZ | 0.59 | 0.49 | 0.42 |
  | Normalised static | 0.67 | 0.56 | 0.50 |

  The AUC drops with B. The variation across seeds is ≤ 0.02.
- **A@1 at the 1st window:** 0.44–0.56 in every combination; the variation across seeds is ≤ 0.09.
- **A@1 as the incident mean:** practically independent of B and of the seed. At 5 s: Δ 0.34; P 0.52–0.53; RobustZ 0.55–0.56; static 0.56. At 10 s: Δ 0.42–0.43; P 0.56; RobustZ 0.57–0.58; static 0.55.
- **False alarms:** equal to one alarmed window per normal window in every combination (≈ 3,600/h at 1 s; 460–707/h at 5 s).

## Side by side with TraceRCA (same evaluator, selection = all calls, without ADMXGB)

| | TraceRCA, 5 min (real) | ShapleyIQ, 5 s (semi-synthetic, B=120, seed 1) |
|---|---|---|
| Evaluation cases | 17 | 148 |
| **Δ** | | |
| ROC-AUC / AP | 0.89 / 0.49 | 0.35 / 0.19 |
| Precision / recall (windows) | 0.38 / 0.73 | 0.25 / 1.00 |
| False alarms | 1.5/h (0.025/min) | 11.5/min |
| Cases detected / median delay | 0.94 / 180 s | 0.99* / 3 s* |
| A@1 1st window [95% CI] | 0.65 [0.41–0.88] | 0.55 [0.48–0.63] |
| A@3 / AvgR 1st window | 0.71 / 3.71 | 0.85 / 2.77 |
| A@1 incident mean [95% CI] | 0.53 [0.32–0.74] | 0.34 [0.31–0.37] |
| **P** | | |
| AUC | 0.75 | 0.46 |
| Detected | 0.65 | 0.99* |
| A@1 1st window | 0.47 | 0.56 |
| A@1 incident mean | 0.44 | 0.53 |
| **RobustZ** | | |
| AUC | 0.76 | 0.48 |
| Detected | 0.59 | 0.99* |
| A@1 1st window | 0.41 | 0.54 |
| A@1 incident mean | 0.41 | 0.56 |
| **Normalised static** | | |
| AUC | 0.69 | 0.55 |
| Detected | 0.41 | 0.99* |
| A@1 1st window | 0.29 | 0.50 |
| A@1 incident mean | 0.29 | 0.56 |

\* Artefact of the threshold, which fires on every window (see above).

On TraceRCA, at 2 min: Δ has AUC 0.79 and A@1 of 0.47 at the 1st window and of 0.25 as the incident mean. The median delay is 120–180 s, i.e. 1–3 windows.

## Reading
- **TraceRCA (real measurement):** self-detection works with Δ at 5 min. P, RobustZ and the normalised static detect worse.
- **ShapleyIQ:** with this construction, no method detects (AUC ≤ 0.6), because the available normal traces are, per second, as slow as or slower than those of the scenarios. This depends on the semi-synthetic construction and is not a property of the method or of the system under comparable conditions. Localization, with an alarm everywhere, gives A@1 of 0.5–0.56 at the 1st window and up to 0.57 as the incident mean. Here Δ is the worst method on the incident mean and P/RobustZ/static are equivalent.

## Costs
- Semi-synthetic construction: about 2 s per variant.
- Evaluation: about 30 s and up to 360 MB per variant (291 series × 4 windows).
- Full stage (9 variants + TraceRCA): 3 min 19 s.
