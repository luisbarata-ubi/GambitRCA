# Stage M: checking the L2b variant on the TraceRCA and ShapleyIQ calibration sets (post-hoc analysis)

- **Variant M:** pre-fault reference (delta anchored before the incident onset), own latency, τ=50 ms, window 5, γ=1 and depth weight β.
- **Depth:** minimum distance from the services without callers, in the Stage K graph.
- **Cases:** calibration only; the held-out cases were not touched.

| Dataset (calibration) | single K | M β=0 | M β=0.5 | M β=1 | M β=2 |
|---|---|---|---|---|---|
| TraceRCA (16), A@1 | 0.500 | 0.500 | 0.500 | 0.500 | 0.500 |
| TraceRCA, A@3 / AvgR | 0.69 / 3.72 | 0.59 / 4.69 | same | same | same |
| ShapleyIQ (143), A@1 | **0.853** | 0.593 | 0.592 | 0.591 | 0.591 |
| ShapleyIQ, A@3 / AvgR | 0.98 / 1.29 | 0.67 / 4.13 | 0.67 / 4.13 | 0.67 / 4.14 | 0.67 / 4.14 |

- **The variant is much worse on ShapleyIQ** (−0.26 in A@1) and worsens A@3 and AvgR on TraceRCA. It fails the "does not make things worse" condition, so **it was not frozen nor applied to the held-out cases or to the 180 RCAEval cases**.
- **Depth changes nothing** on these datasets (differences ≤ 0.002). On ShapleyIQ, 41 of the 143 cases have the root in an entry service (depth 0).
- **The loss comes from the pre-fault reference with own latency,** consistent with Stage K: on ShapleyIQ the LOO chose the static version.

---
# Stage M2: rule frozen by data availability (Luís's decision, 22:03) and single application

> **POST-HOC ANALYSIS on cases already used.** RCAEval test: Stage L. TraceRCA and ShapleyIQ held-out cases: Stages F/I and K2.

**Rule** (frozen/FROZEN_CONFIG_M.json, commit 4e98e58):
- When there is a real normal period before the fault (TraceRCA, RCAEval): pre-fault reference, own latency and depth β=1.
- When there is not (ShapleyIQ, only semi-synthetic traffic from other days): single K, unchanged.

The criterion is data availability, not the result.

## Final table, A@1 [95% CI] / A@3 / AvgR

| Method | RCAEval test (180) | TraceRCA held-out (17) | ShapleyIQ held-out (148) |
|---|---|---|---|
| **GambitRCA M (rule)** | **0.50 [0.43–0.57]** / **0.74** / **3.08** | 0.68 [0.47–0.88] / 0.71 / 3.62 | 0.87 [0.84–0.91] / 0.97 / 1.35 |
| GambitRCA single K | 0.23 [0.18–0.29] / 0.59 / 3.32 | 0.68 [0.47–0.88] / 0.71 / 3.29 | 0.87 [0.84–0.91] / 0.97 / 1.35 |
| ShapleyIQ | 0.19 [0.14–0.26] / 0.56 / 3.56 | 0.71 [0.47–0.94] / 0.76 / 2.71 | 0.91 [0.88–0.94] / 1.00 / 1.11 |
| TraceRCA | 0.39 [0.33–0.47] / 0.51 / 6.89 | 0.59 [0.35–0.82] / 0.65 / 3.53 | 0.07 [0.03–0.12] / 0.14 / 14.92 |
| MicroRank | 0.23 [0.17–0.29] / 0.37 / 7.04 | 0.00 / 0.00 / 10.53 | 0.15 [0.10–0.21] / 0.33 / 9.63 |

Paired gain M − K on RCAEval: +0.27 [+0.22; +0.33]. 79 cases improve, 3 get worse.

## RCAEval by system and suite, A@1 (M / K)

| Group | M (rule) | single K | Gain [95% CI] |
|---|---|---|---|
| Online Boutique (90) | 0.20 [0.13–0.28] | 0.01 | +0.19 [+0.12; +0.26] |
| Train Ticket (90) | 0.80 [0.74–0.87] | 0.45 | +0.35 [+0.27; +0.44] |
| RE2, resources and network (120) | 0.56 | 0.23 | |
| RE3, code (60) | 0.39 | 0.23 | |

**By fault type (M):**
- cpu 0.53, mem 0.70, disk 0.53;
- delay 0.63, loss 0.50, socket 0.45;
- f1 0.37, f2 0.63, f3 0.40, f4 0.39, f5 0.00.

## Reading
- **On RCAEval, GambitRCA with the rule becomes the best method in A@1, A@3 and AvgR.** The 95% CIs of A@1 against TraceRCA (0.39) overlap slightly.
- **On the TraceRCA held-out cases, A@1 is the same as K's** (no case changes); AvgR worsens slightly, from 3.29 to 3.62.
- **On ShapleyIQ, by the rule, nothing changes.**
- **Online Boutique remains the weak point (0.20).**

Files: results/M_depth/M_rcaeval_test_*.csv, M_evaluation_*.csv. Scripts: src/gambitrca/rcaeval_m_test.py and m_depth.py.
