Trace selection by ADMXGB — controlled exploratory test

Unpack. In the extracted folder, run: bash executar_selecao.sh
Requires Python 3, pandas and numpy, and free space for a temporary SQLite database.
Input: ~/GambitRCA-dados/art3_rca_all_datase.csv
Columns: trace_id,timestamp (Unix ms),latency,source,target,anomaly (0/1).
If the input is elsewhere, change --input in the extraction command.

A single read in chunks; aggregates into SQLite. Regroups traces at 1, 5 and 15 minutes.
Selection is by whole trace, keeping all of its valid calls.
The anomaly field must be consistent across all rows of the same trace.
If it is inconsistent, the run stops and keeps the temporary database for diagnosis.
Does not use anomaly_injected or injected_microservice.

Constructions: sum of the trace means; maximum of the means above 50 times
the count of those traces. Each trace contributes once to each target visited.
Selections: all, anomalous and normal (the last as a diagnostic control).
The pair_raw50 control still uses the original calls of all traces.
Methods: direct Shapley, Delta, Change-positive, current P and Level-only.
Same 24 incidents, 13 services and previous reference of 120 minutes / min 60 normal.
The evaluation keeps the common requirement of a ready reference for all methods,
even direct Shapley; this avoids changing coverage between comparisons.

Limitation: in anomalous-only attributions, normal windows may have phi=0 and MAD=0.
The previous floor=1e-6 is kept; do not interpret the resulting level as evidence
independent of the selection. Direct Shapley allows evaluating the selection without that reference.
This test does not yet implement a normal-vs-anomalous contrast/excess game.
The filtering changes the data of the additive game; it does not prove causality.
The ADMXGB predictions are given; the train/test split was not validated.

Send:
~/GambitRCA-dados/comparacao_selecao/comparison_all.csv
~/GambitRCA-dados/selected_traces/trace_selection_audit.json
And the incident_metrics.csv files of the three result folders.

Before attributing gains to the selection, check that all_trace_sum/all_product50
reproduce the previous results (the enriched file must contain the same calls).
Zero phi in windows without selected traces is real, without imputation.

(English translation, 2026-12-10, of the original Portuguese note LEIA-ME.txt; the original is in the git history.)
