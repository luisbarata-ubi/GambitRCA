# Pre-registered protocol — Stage L, final test on RCAEval
Fixed and committed BEFORE any result on RCAEval (2026-12-09). Approved by Luís ("Let's go ahead with your proposal", 15:04).
(English translation made on 2026-12-10; the original Portuguese text, with its commit date, is in the git history.)

Data: Hugging Face phamquiluan/RCAEval, revision 8b6c06a7a15bcecdbf70b611a13b789c5925dc17 (MIT), in ~/GambitRCA-dados/RCAEval (read-only).
Each case: traces.parquet (spans: traceID, spanID, parentSpanID, serviceName, operationName, startTime µs, duration µs, statusCode)
and inject_time.txt (Unix seconds). The traces cover ±12 min around the injection.

## Cases
- Universe: the 240 cases with traces: RE2-OB (90), RE2-TT (90), RE3-OB (30), RE3-TT (30).
- Root = service in the case name ({suite}_{service}_{fault}_{n}); one root per case.
- Calibration: the 60 RE2 cases with repetition _1. They are used ONLY to choose GambitRCA's tick unit ∈ {1 s, 1 min}
  (criterion: highest mean A@1; tie → 1 min). No other parameter is tuned.
- Test: the remaining 180 (RE2 _2 and _3 = 120; all RE3 = 60). The main results are these only.

## Common input (no labels)
- Incident = spans of traces starting in [inject_time, end of data). Normal reference = traces starting before inject_time.
- Candidates = services appearing in the case's traces (serviceName). If the root does not appear in the traces, the case counts
  as a failure (rank n+1) for every method; the number of such cases and the result without them are reported.
- Call graph (for GambitRCA's penalty): parent→child by parentSpanID, using only traces before the injection.

## Methods (all with the same input; none tuned on RCAEval except GambitRCA's tick)
- GambitRCA: frozen single K configuration (FROZEN_CONFIG_K.json, "single"): loc=static, acc=True (sum since the onset),
  excl=False, τ=50 ms, window = 5 ticks, γ=1 (s_i − max_{child} max(s_c,0)); a_i = max. duration × number of spans with duration > τ;
  localization given the incident (windows intersecting the incident), metric = mean over the incident windows.
- ShapleyIQ (lonyle/ShapleyIQ@8d964f6): ShapleyValueRCA(using_cache=False).analyze_traces(traces, 'ave_by_prob') +
  contribution_to_prob; spans with spanId/parentSpanId/serviceName/rpc=operationName/timestamp/elapsed;
  at most 2000 incident traces sampled with seed 0 (cost); service score = maximum over operations.
- MicroRank (same repository, n_sigma=1): root = most frequent entry operation in the incident; statistics and normal
  traces = traces before the injection with that root; incident traces with that root + an equal number of normal ones (seed 1),
  at most 2000 of each.
- TraceRCA (NetManAIOps/TraceRCA@b9087c7, Makefile hyperparameters: FISHER=3, SIGMA=1, support 0.1, K=100):
  invocations (parent's service → span's service), latency = duration in ms, http_status = 2 if statusCode ∈ {0, 2xx} else 5;
  history = invocations before the injection.

## Metrics
- Per case: A@1..A@5 (expectation with ties), AvgR (mean rank; outside the candidates = n+1).
- Aggregate: A@1, A@3, AvgR with bootstrap 95% CI over cases (1000, seed 20261208); AC@k = A@k and Avg@5 = mean of AC@1..AC@5
  (RCAEval definitions).
- Breakdowns: by system (OB/TT), by suite (RE2/RE3) and by fault type.
