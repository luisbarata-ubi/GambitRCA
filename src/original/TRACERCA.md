# TraceRCA adapter

*(English translation, 2026-12-10, of the original Portuguese note; the original is in the git history.)*

The received script contains direct latency contributions, with no
interaction terms: phi_i=a_i is the exact Shapley value only for v(S)=sum a_i. The adapter
preserves the avg_latency formula per trace/window and the five aggregations.
It does not implement the new game with b_ij. Use the same construction in both methods.

Problems found in the received script:
- label comes from anomaly_injected and selects the traces used in the scores;
- only windows with an injection update prev_shapley;
- A@k uses the level ranking, not the delta ranking;
- the window_size CLI option does not change window_size=5/step_size=5;
- the time filter is applied to the logs but not to the features re-read from the CSV;
- the last window ends at max(timestamp), excluding the last record;
- output names with {window_size} are not f-strings.

This adapter builds complete windows [start,end) aligned to the clock,
uses anomaly (ADMXGB) for detected and the injection labels only for the metrics.
It computes contributions in all windows from all traces by
default (--trace-selection all). This changes the original selection, allowing
an informative healthy baseline. --trace-selection detected offers an
ablation with selection by ADMXGB; normal windows will have null contributions,
and the MAD normalisation may be dominated by the floor. No configuration
literally reproduces the original pipeline, which used ground truth in the scores.

Incident IDs are inferred from sequences of windows with the same
cause. This is an approximation: it may merge adjacent injections or split an injection
with observation gaps. Confirm against the injection calendar before
using onset/persistent in the paper. The temporal overlap fraction is not computed:
first/last observations are not the real limits of the injection.
The window prediction is any(anomaly), an explicit policy to be validated.

Run in the package folder, with the environment activated:

```bash
python prepare_tracerca.py --input "/path/art3_rca_all_datase.csv" --frequency 1min --latency-method sum --output shapley_1min.csv
python evaluate_gambitrca.py --input shapley_1min.csv --frequency 1min --output resultados_1min
```

Repeat with 30s and 5min (change both commands). The default parameters
are examples; calibrate before testing. For an attribution analysis over all
injection windows, add --all-incident-windows to the evaluator.
Without that option, results are conditioned on the ADMXGB flag.
The CSV is loaded into memory; this adapter does not yet read in chunks.
