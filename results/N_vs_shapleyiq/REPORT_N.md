# Stage N: where GambitRCA loses to ShapleyIQ (calibration cases only)

I also ran the ShapleyIQ method on the calibration cases (option --which calibration) to compare case by case.

| Calibration | GambitRCA | ShapleyIQ |
|---|---|---|
| ShapleyIQ (143), A@1 | 0.853 (single K) | 0.892 |
| ShapleyIQ, single root only (122) | 0.914 | 0.959 |
| ShapleyIQ, multi-root (21) | 0.500 | 0.500 |
| TraceRCA (16), A@1 / A@3 / AvgR | 0.50 / 0.59 / 4.69 (rule M); K: 0.50 / 0.69 / 3.72 | 0.50 / 0.63 / 3.44 |

## ShapleyIQ dataset, single root
- **Wrong windows:** 92 of 942.
- **Who beats the root in those windows:**
  - in 33, where the root is a callee, its direct caller;
  - in 55, a service unrelated to the root, naturally slow and with heavy traffic (ts-preserve-service 32, ts-basic-service 16);
  - in 4, a child.
- **When it happens:** almost always in the 1st or 2nd window of the incident, when the signal is still weak.
- **Cases with ShapleyIQ A@1 = 1 and GambitRCA A@1 < 0.75:** 5, all with the root in 2nd place in part of the windows.

## Stronger or recursive caller penalty (LOO)
- **ShapleyIQ:** maximum 0.868 with γ=3. Under LOO, 0.862, gain +0.009 [−0.012; +0.032]; not significant.
- **TraceRCA:** no change.
