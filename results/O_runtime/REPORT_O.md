# Stage O: runtimes

**Measurement:**
- 3 repetitions (13:34 on 2026-12-10), one process at a time, no parallelism; all methods in single-threaded Python.
- **Machine:** Mac mini (Mac16,10), Apple M4 (4 performance + 6 efficiency cores), 24 GB, macOS 26.6.2, on mains power and kept awake (caffeinate).
- **Software:** Python 3.9.6, numpy 2.0.2, pandas 2.3.3. In the TraceRCA venv: scikit-learn 1.6.1, mlxtend 0.23.4.
- **Code:** ShapleyIQ and MicroRank from lonyle/ShapleyIQ@8d964f6; TraceRCA from NetManAIOps/TraceRCA@b9087c7.
- **Scripts:** src/gambitrca/o_run_all.sh (measurement), o_report.py (tables and figure).

**Definitions:**
- **Diagnosis per case:** the algorithm only, after the case's data are in memory.
- **Reported values:** median and p95 over the cases, at the median of the 3 repetitions. The total is the median [min–max] of the 3 repetitions.
- **Memory:** process peak (/usr/bin/time -l). On the TraceRCA dataset it is dominated by reading the 10 GB CSV, shared by the methods running in the same process.
- **GambitRCA on the TraceRCA and ShapleyIQ datasets:** the aggregated series are computed once per series; the time per case is the cost per window × the case's windows, plus the case's scoring.

## Inputs each method needs

| Method | Input |
|---|---|
| GambitRCA | Per service and per tick: number of calls with latency > τ and maximum latency. Call graph between services, for the γ penalty. For rule M, also the own latency (children of the span) and the depth. |
| ShapleyIQ | Complete traces with the span tree (spanId, parentSpanId, start, duration). |
| MicroRank | Complete incident traces and normal traces with the same entry operation, plus duration statistics of the entry operation. |
| TraceRCA | Invocations (caller → callee, latency, status) grouped by trace, plus the normal history of the same invocations. |

## Diagnosis
| Dataset | Method | Median/case | p95/case | Total [min–max] | Cases/s | × GambitRCA K | Memory (process) |
|---|---|---|---|---|---|---|---|
| TraceRCA (17) | GambitRCA K | 41 µs | 56 µs | 695 µs [646 µs–749 µs] | 24,459.6 | 1× | 2.1 GB |
| TraceRCA (17) | GambitRCA M | 48 µs | 58 µs | 766 µs [740 µs–824 µs] | 22,191.9 | 1× | 2.1 GB |
| TraceRCA (17) | ShapleyIQ | 1.24 s | 2.23 s | 22.84 s [22.59 s–23.07 s] | 0.7 | 32,861× | 10.7 GB |
| TraceRCA (17) | TraceRCA | 783.3 ms | 1.12 s | 13.48 s [13.04 s–13.59 s] | 1.3 | 19,397× | 10.6 GB |
| TraceRCA (17) | MicroRank | 8.02 s | 9.17 s | 124 s [121 s–126 s] | 0.1 | 178,947× | 10.7 GB |
| ShapleyIQ (148) | GambitRCA K | 218 µs | 362 µs | 34.4 ms [33.6 ms–37.3 ms] | 4,300.2 | 1× | 2.1 GB |
| ShapleyIQ (148) | GambitRCA M | 216 µs | 358 µs | 34.0 ms [33.6 ms–35.4 ms] | 4,353.5 | 1× | 2.1 GB |
| ShapleyIQ (148) | ShapleyIQ | 6.9 ms | 36.6 ms | 1.47 s [1.44 s–1.49 s] | 100.9 | 43× | 0.8 GB |
| ShapleyIQ (148) | TraceRCA | 38.4 ms | 103.7 ms | 6.81 s [6.50 s–6.85 s] | 21.7 | 198× | 0.4 GB |
| ShapleyIQ (148) | MicroRank | 4.0 ms | 17.3 ms | 799.4 ms [781.7 ms–828.8 ms] | 185.1 | 23× | 0.8 GB |
| RCAEval (180) | GambitRCA K | 857 µs | 1.0 ms | 158.1 ms [152.5 ms–167.0 ms] | 1,138.7 | 1× | 2.1 GB |
| RCAEval (180) | GambitRCA M | 857 µs | 996 µs | 156.2 ms [150.5 ms–164.9 ms] | 1,152.1 | 1× | 2.1 GB |
| RCAEval (180) | ShapleyIQ | 658.9 ms | 84.54 s | 3053 s [3040 s–3057 s] | 0.1 | 19,313× | 2.8 GB |
| RCAEval (180) | TraceRCA | 401.3 ms | 4.43 s | 212 s [210 s–213 s] | 0.9 | 1,340× | 8.4 GB |
| RCAEval (180) | MicroRank | 2.00 s | 2.60 s | 337 s [330 s–340 s] | 0.5 | 2,131× | 2.8 GB |

ShapleyIQ on RCAEval has a long tail:
- mean 17 s per case and maximum 170 s (large traces, up to 2000 per case);
- median 0.66 s.

## End to end on RCAEval: from the case's spans to the diagnosis

Adding GambitRCA's preparation (aggregating ~395 thousand spans per case into counts and maxima per service), per case, as medians:

| | Preparation/case | Diagnosis/case | Total 180 cases |
|---|---|---|---|
| GambitRCA K | 0.10 s | 0.9 ms | ≈ 21 s |
| GambitRCA M (with own latency and depth) | 0.35 s | 0.9 ms | ≈ 86 s |
| ShapleyIQ (algorithm only) | — | 0.66 s (mean 17 s) | 3053 s |
| TraceRCA (algorithm only) | — | 0.40 s | 212 s |
| MicroRank (algorithm only) | — | 2.0 s | 337 s |

Even counting the preparation, GambitRCA K is about 150× faster than ShapleyIQ, and M about 35×. For the other methods the conversion of spans into traces is not included.

## Scalability (synthetic data, median of 3)

Figure: scaling_loglog.pdf / .png.

- **Diagnosis:** grows linearly with W·n. The log-log slope is 0.995 (static) and 0.997 (delta).
  - 10 services × 100 windows: 2 ms.
  - 1000 services × 10,000 windows (10⁷ cells): 20 s.
- **Preparation** (aggregating M spans): 1.7 ms for 10⁴, 27 ms for 10⁶ and 0.21 s for 10⁷.
  - The overall slope is 0.71, because there is a fixed cost at small sizes.
  - Between 10⁶ and 10⁷ it is practically linear (×7.7).
- Confirms O(M + W·n).

## Files
- runtime_table.tex (booktabs), runtime_table.md and runtime_table.csv
- runtime_reps.csv
- scaling/
- scaling_loglog.pdf
