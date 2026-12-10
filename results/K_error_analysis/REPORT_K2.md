# Stage K2 — Frozen corrections, evaluated once on the held-out cases; RCAEval preparation

## Part 1: single evaluation on the held-out cases (second use of the held-out cases)
**Freezing:** the configurations were frozen in src/gambitrca/frozen/FROZEN_CONFIG_K.json (commit 91a43a3) before any computation on the held-out cases. They were chosen on calibration only (Stage K).
- **K per dataset:**
  - TraceRCA: Δ anchored to the onset, exclusive latency, τ=20, 5 min window.
  - ShapleyIQ: static accumulated since the onset, τ=20, 3 s window, caller penalty γ=1.
- **Single K:** the same configuration on both datasets (accumulated static, τ=50, 5-tick window, γ=1). It is the one with the highest mean calibration A@1 over the two datasets.

**Warning:** this is the second time the held-out cases are used; the first was the Stage I/F evaluation. So the final test must be done on a new set (RCAEval, part 2).

**Check:** the recomputed calibration values match the selection (0.50 / 0.881 / 0.853).

### A@1 on the held-out cases [95% CI]; A@3 and AvgR

| Method | TraceRCA (17) A@1 | A@3 | AvgR | ShapleyIQ (148) A@1 | A@3 | AvgR |
|---|---|---|---|---|---|---|
| **GambitRCA K per dataset** | **0.68 [0.47–0.88]** | 0.76 | 3.06 | **0.89 [0.85–0.92]*** | 0.99 | 1.20 |
| GambitRCA single K | 0.68 [0.47–0.88] | 0.71 | 3.29 | 0.87 [0.84–0.91]* | 0.97 | 1.35 |
| GambitRCA frozen Stage I (original window) | 0.65 [0.44–0.85] | 0.79 | 3.21 | 0.78 [0.74–0.83]* | 0.94 | 1.94 |
| GambitRCA frozen Stage I (window 3 from Stage J) | 0.51 [0.33–0.70] | 0.68 | 4.25 | 0.79 [0.74–0.83]* | 0.93 | 2.00 |
| ShapleyIQ (Stage F) | 0.71 [0.47–0.94] | 0.76 | 2.71 | 0.91 [0.88–0.94] | 1.00 | 1.11 |
| TraceRCA (Stage F) | 0.59 [0.35–0.82] | 0.65 | 3.53 | 0.07 [0.03–0.12] | 0.14 | 14.92 |
| MicroRank (Stage F) | 0.00 | 0.00 | 10.53 | 0.15 [0.10–0.21] | 0.33 | 9.63 |

\* Semi-synthetic series, with 120 s of normal traffic before the scenario. ShapleyIQ receives the scenario traces directly.

### Paired differences on the held-out cases (bootstrap, 95% CI)
- **K per dataset − Stage I:**
  - TraceRCA: +0.03 [0.00; +0.09]
  - ShapleyIQ: **+0.11 [+0.08; +0.15]**
- **K per dataset − ShapleyIQ (method):**
  - ShapleyIQ: −0.02 [−0.03; −0.01]
  - TraceRCA: −0.03 [−0.09; 0.00]
- **ShapleyIQ by scenario type:**
  - With a single cause, K gets 0.96 (125 cases), against 0.98 for ShapleyIQ.
  - With two causes, it gets 0.50; this is the maximum possible with the per-cause metric.

### Reading
- **ShapleyIQ:** the Stage K gain is confirmed on the held-out cases (+0.11) and is close to the LOO prediction (0.88). GambitRCA is 0.02 below ShapleyIQ, a method that follows the critical path of each trace and uses the span tree.
- **TraceRCA:** the predicted gain (+0.17 under LOO) is not clearly confirmed on the held-out cases (+0.03). With 17 cases, the uncertainty is large.
- **Single configuration:** it works almost as well as the per-dataset configurations (0.68 / 0.87). It is a good candidate for the final test.

## Part 2: RCAEval (Pham et al., WWW'25): not downloaded yet
What exists (README and Hugging Face API, dataset phamquiluan/RCAEval, revision 8b6c06a, MIT licence):
- 735 cases in RE1, RE2 and RE3, each with Online Boutique (OB), Sock Shop (SS) and Train Ticket (TT).
- Traces exist only in RE2-OB (90 cases), RE2-TT (90), RE3-OB (30) and RE3-TT (30): 240 cases. RE1 has only metrics and SS has no traces.
- Each case has traces.parquet, inject_time.txt (injection instant), metrics.parquet and logs.parquet.
- The root is in the case name ({suite}_{service}_{fault}_{n}) and in the cases.parquet index.
- Faults:
  - RE2: cpu, mem, disk, delay, loss and socket, on 5 services × 3 repetitions.
  - RE3: code faults (f1–f5).

### Size of the traces
| Subset | traces.parquet |
|---|---|
| RE2-OB | 839 MB |
| RE2-TT | 1,549 MB |
| RE3-OB | 124 MB |
| RE3-TT | 112 MB |
| **Total** | **≈ 2.6 GB** |

With inject_time.txt and cases.parquet (31 KB) the total stays the same, because those files are small.

### What is needed
- **Download:** ≈ 2.6 GB, without running third-party code. It would be by direct HTTP to the Hugging Face files, into ~/GambitRCA-dados/RCAEval.
- **pyarrow:** the package must be installed to read parquet. It is not in any of the venvs.

### Proposed protocol (to be pre-registered before looking at results)
- **Cases:** the 240 cases with traces. The root is root_cause_service from cases.parquet. The incident starts at inject_time and lasts until the end of the case's data. The normal history is everything before inject_time.
- **Common input:** every method receives the incident traces. Those needing a normal reference receive the traces before the injection.
- **GambitRCA:** single K configuration, frozen. The tick unit is still an open choice (1 s or 1 min). I propose fixing it now at 1 s with a 5 s window, or choosing it on a small calibration set: repetition _1 of RE2 (60 cases), testing on the remaining 180.
- **Comparison:** ShapleyIQ, TraceRCA and MicroRank with the same protocol. Metrics A@1, A@3 and AvgR with 95% CI, and also RCAEval's AC@k and Avg@5, to compare with their paper.
