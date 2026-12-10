# Stage F2 — Why our values differ from the published ones

Sources:
- **[SIQ]** Li et al., *ShapleyIQ*, ASPLOS'23 (PDF of the paper, kept outside the repository).
- **[TR]** Li et al., *Practical Root Cause Localization… (TraceRCA)*, IWQoS'21 (PDF of the paper, kept outside the repository).
- I extracted the text of the PDFs to results/F2_sanity/papers_txt/ (not included in the public repository, for copyright reasons).

## Published vs ours (top-1 / top-3)

| Method | Dataset | Published | Source | Ours, Stage F (common protocol) | Ours, authors' protocol |
|---|---|---|---|---|---|
| ShapleyIQ | TrainTicket (ShapleyIQ) | 0.987 / 0.996 (per request) · 0.988 / 1.00 (global) | [SIQ] Fig. 7b and 8b, pp. 9–10 | 0.91 / 1.00 (148) | **0.98 / 1.00** on the 125 single-cause cases |
| MicroRank | TrainTicket (ShapleyIQ) | 0.158 / 0.441 (per request) · 0.293 / 0.549 (global) | [SIQ] Fig. 7b and 8b, pp. 9–10 | 0.15 / 0.33 | **0.16 / 0.46** (approx., see below; with their evaluation 0.135 / 0.43) |
| TraceRCA | TraceRCA subject B (13 services, 17,041 anomalous traces) | 0.88 / 1.00, MAR 1.12 | [TR] Table II, p. 6 | 0.59 / 0.65 (17 held-out) | **0.42–0.45 / 0.49–0.55** (33 cases) |
| TraceRCA | the same, perfect detection (per-invocation labels) | — | — | — | 1.00 / 1.00 |
| ShapleyIQ, MicroRank, TraceRCA on the other's dataset | — | not published | — | see REPORT_F | — |

I confirmed that our file is subject B of the TraceRCA paper: it has exactly 17,041 traces with anomaly=1, the number given in [TR] p. 5. But we have 33 incidents, and the paper mentions 22 faults.

## 1. ShapleyIQ: reproduces
- On the 125 single-cause scenarios we get A@1 = 0.984, against 0.987–0.988 published.
- The difference from Stage F's 0.91 comes from the metric on the 23 scenarios with two causes.
  - Our metric averages per cause, and with a single top-1 position the maximum is 0.5.
  - The paper evaluates those cases with top-|S|, i.e. top-2 (Fig. 9b, 98.6%).
- In both cases A@3 = 1.00.

## 2. MicroRank: reproduces the per-request value
- The published value is low: 15.8% top-1 per request (Fig. 7b) and 29.3% global (Fig. 8b). Our 0.15 is in line with it.
- I ran MicroRank as the ShapleyIQ repository runs it (experiment_jaeger.get_evaluator → RunRCA.run_MicroRank):
  - the normal/anomalous split uses the injected service (minDuration/maxDuration in Jaeger);
  - n_sigma = 1;
  - the root is that of the first anomalous trace;
  - evaluation with operation_to_service.
- Result: 0.16 / 0.46 (only 0.135 / 0.43 with their literal evaluation).
- It is not exactly their protocol. The published dataset has neither the normal traces of the window (they only stored the anomalous ones) nor the 5 s Prometheus series. As an approximation I used the normal traces of the pool that go through the injected service below the delay. It ran on 110 of 148 cases; in the rest there were no normal traces with that service.
- I cannot reproduce the global mode (29.3%) without their Jaeger.
- The 0.00 on the TraceRCA dataset (Stage F) has no published value to compare with.

## 3. TraceRCA: the deviation comes from detecting the anomalous invocations
Variants over the 33 cases (authors' code unchanged; see f2_tracerca_sanity.py):

| Variant | A@1 (33) [95% CI] | A@3 | Cases without anomalous traces |
|---|---|---|---|
| Stage F (history [−60, −5) min, FISHER=3 from the Makefile) | 0.42 [0.24–0.61] | 0.49 | 4 |
| δfs = 0.1 (the paper's value, Sec. III-B) | 0.42 [0.27–0.58] | 0.55 | 3 |
| The paper's history: last 5 min slot + the same slot on the previous day, without fault windows | 0.45 [0.27–0.64] | 0.55 | 1 |
| Both changes (closest to the paper) | 0.45 [0.27–0.64] | 0.55 | 1 |
| Trace label on every invocation | 0.00 | 0.00 | 0 |
| **Perfect detection (anomaly column per invocation)** | **1.00** | **1.00** | 0 |
| The same, with 80% of the traces (the paper's train/test split) | 1.00 | 1.00 | 0 |

Reading:
- **Call tree:** reconstructing it without span_id does not affect TraceRCA. The method only uses source→target pairs and the set of services of each trace.
- **Hyperparameters and normal history:** they change little (0.42 → 0.45).
- **Detection:** with the right anomalous invocations, TraceRCA's localization is always correct (1.00).
  - In subject B, the anomaly label marks exactly the invocations whose target is the injected service (100% of the cases). So this oracle cannot be used as a result; it only shows that the whole deviation lies in detection.
  - Our detection without labels (the authors' code, with latency and OK/error status) finds on average 350–415 anomalous traces per case, against 516 labelled. In the cases it fails, it does not flag the invocations of the right service.
- **Cases:** we have 33 incidents and the paper uses 22. The paper's list of faults and its normal/test files (Makefile: normal/*.pkl, test/*.pkl and root_causes/) are not in the public repository, so I do not know which 22 they used.
- **Hypothesis:** the published 0.88 depends on the authors' data preparation (per-fault files and their own normal history), which was not published. With the public code and data we get 0.42–0.59.
- **Note:** AvgR varies slightly between runs, because TraceRCA's tie order depends on Python set hashing. A@1 does not change.

## Files
- **Scripts:** src/gambitrca/f2_tracerca_sanity.py and f2_microrank_sanity.py.
- **Results:** results/F2_sanity/{tracerca,microrank}/.
