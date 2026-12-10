# Stage L — Final test on RCAEval (new, untouched dataset)

- **Pre-registered protocol:** src/gambitrca/frozen/PROTOCOL_L_RCAEval.md, commit 0f56b61, fixed before any result.
- **Data:** Hugging Face phamquiluan/RCAEval, revision 8b6c06a (MIT licence). I downloaded only the data files to ~/GambitRCA-dados/RCAEval (2.6 GB, 482 files).
- **pyarrow** in a separate venv, third_party/.venv-rcaeval.
- **Cases:** 240 with traces.
  - Calibration: RE2 _1, 60 cases, used only to choose GambitRCA's tick. 1 min was chosen: A@1 0.28 against 0.22 with 1 s.
  - Test: 180 cases, the results below.
- **GambitRCA:** frozen single K configuration (FROZEN_CONFIG_K.json).
- **Other methods:** official code, same input, no tuning.

## Main result (180 test cases)

| Method | A@1 [95% CI] | A@3 [95% CI] | AvgR [95% CI] | Avg@5 |
|---|---|---|---|---|
| GambitRCA (single K) | 0.23 [0.18–0.29] | **0.59 [0.52–0.65]** | **3.32 [3.01–3.61]** | **0.58** |
| ShapleyIQ | 0.19 [0.14–0.26] | 0.56 [0.49–0.63] | 3.56 [3.24–3.90] | 0.54 |
| TraceRCA | **0.39 [0.33–0.47]** | 0.51 [0.44–0.59] | 6.89 [5.74–8.07] | 0.48 |
| MicroRank | 0.23 [0.17–0.29] | 0.37 [0.31–0.44] | 7.04 [6.25–7.82] | 0.41 |

- TraceRCA found no anomalous traces in 52 of the 180 cases; they count as failures.
- The other methods ran on every case.

## Breakdowns (A@1)

| Group | GambitRCA | ShapleyIQ | TraceRCA | MicroRank |
|---|---|---|---|---|
| Train Ticket (90) | 0.45 | 0.38 | 0.50 | 0.30 |
| Online Boutique (90) | 0.01 | 0.01 | 0.29 | 0.16 |
| RE2, resource and network faults (120) | 0.23 | 0.17 | 0.58 | 0.21 |
| RE3, code faults (60) | 0.23 | 0.25 | 0.02 | 0.27 |
| cpu / mem / disk | 0.20 / 0.22 / 0.10 | 0.10 / 0.10 / 0.10 | 0.65 / 0.70 / 0.50 | 0.20 / 0.20 / 0.15 |
| delay / loss / socket | 0.32 / 0.32 / 0.23 | 0.45 / 0.15 / 0.10 | 0.60 / 0.60 / 0.45 | 0.25 / 0.20 / 0.25 |
| f1 / f2 / f3 / f4 / f5 | 0.23 / 0.35 / 0.22 / 0.25 / 0.00 | 0.25 / 0.40 / 0.25 / 0.25 / 0.00 | 0.06 / 0 / 0 / 0 / 0 | 0.25 / 0.40 / 0.25 / 0.33 / 0.00 |

## Reading
- **No method does well on RCAEval with traces.** The best A@1 is 0.39 (TraceRCA).
- **GambitRCA is the best in A@3, AvgR and Avg@5** (0.59 / 3.32 / 0.58): it usually puts the root among the top 3.
- **It fails at 1st place on Online Boutique (0.01).**
  - Diagnosis done only on the 30 OB calibration cases: frontendservice is always ranked 1st.
  - It is the entry point; it has 10 to 100 times more slow calls than the root, because its latency includes that of its children.
  - In resource faults (cpu, disk) the root barely increases its slow calls (e.g. checkoutservice cpu: 1251 → 1355).
  - The frozen configuration uses an accumulated count without subtracting the pre-injection reference. The caller penalty (γ=1) is not enough, because the frontend's children have much smaller scores.
- **TraceRCA wins on the RE2 resource and network faults (0.58).** It compares each invocation with the normal history before the injection. It almost always fails on the RE3 code faults (0.02).
- **On Train Ticket GambitRCA is on par with TraceRCA** (0.45 against 0.50) and above ShapleyIQ (0.38) and MicroRank (0.30).

## Implications
The test confirms the limitation seen in Stage K. The static or accumulated version, without a normal reference, favours entry services when the fault does not increase the root's own latency much.

A variant with a pre-incident reference and exclusive latency (like the one chosen for TraceRCA in Stage K) should fix OB. But:
- the 180 test cases have already been used;
- any new version must be chosen on the 60 calibration cases only and reported as a post-hoc analysis, not as a final test.

## Costs
| Method | Time (180 cases) | Memory |
|---|---|---|
| GambitRCA (calibration, 60 cases × 2 ticks) | 36 s | 1.7 GB |
| TraceRCA | 277 s | 8.9 GB |
| ShapleyIQ + MicroRank (up to 2000 traces per case) | 58 min | 3.1 GB |

## Files
- **Results:** results/L_rcaeval: test_summary.csv, test_all_cases.csv and the summaries of each method.
- **Scripts:** src/gambitrca/rcaeval_*.py.
