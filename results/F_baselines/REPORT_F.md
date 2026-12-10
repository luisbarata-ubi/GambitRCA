# Stage F — GambitRCA vs ShapleyIQ, TraceRCA and MicroRank on both datasets

## Common protocol
- Held-out cases: TraceRCA 17 of 33 (Stage C split) and ShapleyIQ 148 (Stage B split).
- No ADMXGB and no labels in the inputs. Every method receives the same incident or scenario (localization given the incident).
- Candidates: 13 services on TraceRCA and 17 on ShapleyIQ. A service's score is the maximum over its operations.
- A@k is the expected value with ties; for multiple causes it is averaged per cause. A method that does not run on a case counts as a failure (rank n+1).
- 95% CI by bootstrap over cases (1000 resamples).

## Code
- **ShapleyIQ and MicroRank:** implementations from the official ShapleyIQ repository, github.com/lonyle/ShapleyIQ @ 8d964f6. The working copy was in a local folder and I copied only the .py files to third_party/ShapleyIQ.
  - I did not change the methods' code.
  - The yaml and requests shims (src/gambitrca/shims) exist only for the imports; those packages are not used.
  - Parameters as in experiment_jaeger.get_evaluator: ShapleyIQ with strategy='ave_by_prob' and MicroRank with n_sigma=1.
- **TraceRCA (method):** official code github.com/NetManAIOps/TraceRCA @ b9087c7, cloned with Luís's authorisation (2026-12-09) as a submodule in third_party/TraceRCA.
  - It runs in a separate venv (third_party/.venv-tracerca; versions in third_party/.venv-tracerca-freeze.txt). The main venv was not changed.
  - I use the authors' functions unchanged: stderr_criteria (feature selection, FISHER=3), anomaly_detection_3sigma (SIGMA=1) and the TraceRCA class (SUPPORT=0.1, K=100). These are the Makefile defaults.
  - Adapter: src/gambitrca/baselines_tracerca_method.py.

## Adaptations
- **ShapleyIQ (dataset)**
  - The input is the set of traces in the scenario file, exactly as the authors collected it.
  - **Caution:** the authors collected these traces by filtering Jaeger on the injected service and the minimum duration (data_collector.collect with service=injected service and minDuration=delay). The input of every method is therefore already conditioned on the injected service.
- **MicroRank (ShapleyIQ dataset)**
  - It needs normal and anomalous traces with the same root operation. I use the most frequent root of the scenario.
  - The normal reference is the traces without a scenario with that root (the same assumption as Stage B).
  - It ran on 85 of the 148 scenarios. In the others: 34 had no normal traces with that root and 29 ended up with one of the classes empty.
- **TraceRCA dataset (no span_id and no operations)**
  - Each call becomes a pseudo-span (service = operation = target).
  - The parent is reconstructed as in Stage I improvement 5. Calls without a parent are attached to the trace root.
  - The minimum duration is 1 µs, because there are 0 ms latencies that make ShapleyValueRCA divide by zero.
  - MicroRank reference: traces from the hour before the incident, up to 5 min before the onset. It ran on 12 of 17 cases; in the other 5 one of the classes was empty.
- **TraceRCA (method)**
  - Invocations are (source, target) with the features latency (ms) and http_status (class). On TraceRCA http_status comes from succ; on ShapleyIQ it comes from http.status_code.
  - Normal history: on the TraceRCA dataset, the same windows as MicroRank; on ShapleyIQ, the pool of traces without a scenario.
  - I did not apply inject_noise, which belongs to the authors' noise experiment.
  - Without anomalous traces or without frequent patterns, the case counts as a failure.
  - It ran on 16 of 17 cases on TraceRCA and on 33 of 148 on ShapleyIQ. In the other 115 no invocation passed the feature selection, because the normal traces of the pool are as slow as those of the scenario (the same problem as in Stage H).
- **GambitRCA**
  - Count: a_i = number of calls with latency > 50 ms during the incident, one ranking per case, with the same input as the other methods.
  - Base Δ: product, τ=50, 5-tick window.
  - Final: frozen Stage I configuration.
  - Base and final use the mean over the incident windows. On ShapleyIQ they run on the semi-synthetic series, because they need history.

## Results (A@1 / A@3 / AvgR [95% CI])

| Method | TraceRCA (17) A@1 | A@3 | AvgR | ShapleyIQ (148) A@1 | A@3 | AvgR |
|---|---|---|---|---|---|---|
| ShapleyIQ | 0.71 [0.47–0.94] | 0.76 [0.59–0.94] | 2.71 [1.29–4.12] | 0.91 [0.88–0.94] | 1.00 [1.00–1.00] | 1.11 [1.06–1.16] |
| MicroRank | 0.00 [0.00–0.00] | 0.00 | 10.53 [9.23–11.94] | 0.15 [0.10–0.21] | 0.33 [0.26–0.41] | 9.63 [8.40–10.86] |
| TraceRCA | 0.59 [0.35–0.82] | 0.65 [0.41–0.88] | 3.53 [1.82–5.47] | 0.07 [0.03–0.12] | 0.14 [0.09–0.20] | 14.92 [13.88–15.79] |
| GambitRCA base Δ | 0.62 [0.41–0.82] | 0.76 [0.59–0.94] | 3.15 [1.59–4.85] | 0.34 [0.31–0.37]* | 0.54 [0.51–0.56] | 7.90 [7.64–8.22] |
| GambitRCA frozen (Stage I) | 0.65 [0.44–0.85] | 0.79 [0.62–0.94] | 3.21 [1.74–4.88] | 0.78 [0.74–0.83]* | 0.94 [0.91–0.96] | 1.94 [1.63–2.31] |
| GambitRCA count | 0.53 [0.29–0.77] | 0.71 [0.47–0.94] | 3.00 [1.82–4.24] | 0.60 [0.52–0.67] | 0.95 [0.92–0.98] | 1.65 [1.52–1.80] |

\* Semi-synthetic series, with 120 s of normal traffic before the scenario.

## Notes
- **MicroRank on TraceRCA:** in the 12 cases where it ran, it never puts the root in the top 3.
  - The TraceRCA traces all have practically the same structure (about 58 calls and the same services), so the coverage spectrum (Ochiai) does not distinguish services.
  - With the adaptation to service-level pseudo-spans, it has no signal.
- **ShapleyIQ on its own dataset (0.91):** it reproduces the value in the ShapleyIQ paper. But the input is already filtered by the injected service, because every trace goes through the root.
- **On TraceRCA:** ShapleyIQ, GambitRCA base and GambitRCA frozen are not statistically distinguishable, with 17 cases and CIs of about ±0.2.

- **TraceRCA on the cases where it runs:** A@1 = 0.63 on TraceRCA (16 cases) and 0.33 on ShapleyIQ (33 cases).

## Costs
| Run | Time | Memory |
|---|---|---|
| ShapleyIQ, ShapleyIQ dataset | 1.4 s | — |
| MicroRank, ShapleyIQ dataset | 0.8 s | — |
| Full run, ShapleyIQ dataset | 6.9 s | 830 MB |
| ShapleyIQ, TraceRCA dataset | 22 s | — |
| MicroRank, TraceRCA dataset | 119 s | — |
| Full run, TraceRCA dataset (with the CSV extraction cached) | 163 s | 10.9 GB |
| GambitRCA base and frozen | 3.9 s | — |
| TraceRCA, ShapleyIQ dataset (algorithm 6.2 s) | 9.9 s | 420 MB |
| TraceRCA, TraceRCA dataset (algorithm 12.7 s) | 60 s | 11.7 GB |
