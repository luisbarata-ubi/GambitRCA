# GambitRCA-P: initial test by window length

*(English translation, 2026-12-10, of the original Portuguese note; the original is in the git history.)*

Installation: `python -m pip install numpy pandas openpyxl`

TraceRCA (durations from the table):

```bash
python benchmark_p.py --dataset tracerca \
 --input "$HOME/GambitRCA-dados/art3_rca_all_datase.csv" \
 --output "$HOME/GambitRCA-dados/benchmark_P_tabela" --repeats 3
```

Quick test: add `--frequencies 1min 5min 15min --repeats 1` (use only one repeats option).

ShapleyIQ, only with attributions already prepared independently for each duration:

```bash
python benchmark_p.py --dataset shapleyiq \
 --prepared-template '/path/prepared/{frequency}/shapley.csv' \
 --output "$HOME/GambitRCA-dados/benchmark_P_shapleyiq" --repeats 3
```

The same prepared-template mode works for TraceRCA. Each CSV must contain series,window,service,phi,detected,incident,root_cause, as in README.md. The folders use exactly 1s,2s,...,10s,20s,1min,10min,100min,1000min,10000min,15000min in the ShapleyIQ preset. Do not aggregate final scores of smaller windows; recompute the attributions for each duration.

Preserved algorithm: R=alpha*unit(max(phi_t-phi_prev,0))+(1-alpha)*unit(max((phi_t-B)/max(MAD,floor),0)). B and MAD use only earlier detector-negative history. unit divides by the maximum over the candidates. Defaults: alpha=.5,H=20,min_normal=10,K=5,threshold=3,scale_floor=1e-6. K/threshold are persistence context and do NOT change the ranking in this implementation. These are initial experimental parameters, not the paper's final validated configuration. H counts normal windows and is kept fixed as a number of windows; the physical time covered changes with the duration. All parameters are exposed on the command line.

TraceRCA preparation: additive game of the available script, sum latency method and all traces by default. --latency-method and --trace-selection can be chosen. It is not necessarily equivalent to the paper's original game with product/threshold. It preserves multiple causes, separates gaps and excludes negative latencies with an audit. The raw CSV is read in full once per duration: the large dataset needs a lot of RAM; repeating benchmarks from prepared attributions avoids those reads. There is no chunked preparation in this version.

Outputs updated after each duration: results_gambitrca_p.xlsx, table_gambitrca_p.csv, table_gambitrca_p.tex, resources_runs.csv and benchmark_config.json. Logs and per-window metrics in each duration folder. The configuration is also recorded in the Config sheet of the Excel file.

Number of windows = distinct (series,window) pairs actually present, including normal ones. total_windows = incident windows. evaluated_windows = incidents flagged by the detector with enough history. coverage = evaluated/total. Do not copy the numbers of the historical table or assume they count the same thing. Large windows may have unavailable metrics (NaN / --), without reducing the history to force evaluation. A@k is the mean recall of the causes in multi-root windows; ties resolved by uniform expectation. NaN is not zero.

Resources: each repetition of P runs in an independent process. wall/cpu cover evaluation and writing of the per-window metrics, excluding initial loading/validation and the final Excel export. CPU% counts one core as 100%. RSS is the process peak, including imports and loading. Preparation has a separate total time; it has no individual CPU/RSS in this runner. Medians of 3 repetitions; accuracy metrics come from the first deterministic repetition. Failures stay in the table and logs; process exit 1 if there is any failure. Real results must be produced on the computer with the datasets; the package's local tests are synthetic.
