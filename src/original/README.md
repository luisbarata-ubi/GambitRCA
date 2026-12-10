# GambitRCA temporal comparison

*(English translation, 2026-12-10, of the original Portuguese text; the original is in the git history. The final section was already in English.)*

This package evaluates GambitRCA-Delta (SIGNED delta), GambitRCA-P,
change-positive and level-only from the same Shapley values.
It does not compute Shapley values from traces: the original computation must be reused,
so as not to confuse a change of the game with the temporal extension.
The available scripts game-gambit1.py and game-gambit2.py are Nash examples
with simulated data, not an implementation of that computation.

## Running on the Mac

```bash
python3 -m pip install -r requirements.txt
python3 evaluate_gambitrca.py --input "$HOME/GambitRCA-dados/art3_rca_all_datase.csv" --inspect
```

The name/path above is the text provided by the user. Check whether
"Código" is a folder or part of the file name. If it is a folder,
use .../Código/art3_rca_all_datase.csv.

After confirming the schema and exporting the attributions:

```bash
python3 evaluate_gambitrca.py --input shapley_windows.csv --output resultados --frequency 5min --alpha 0.5 --horizon 20 --min-normal 10
```

For a semicolon-separated CSV: add `--sep ';'`.
To rename columns, create mapping.json with, for example,
{"original_service_name": "service", "original_shapley_name": "phi"}
and add `--rename mapping.json`. Do not invent correspondences.

## Input contract

One row per service/window, in ALL windows, including normal ones.

| Column | Content |
|---|---|
| series | independent time sequence, dataset/run; resets the state |
| window | consecutive integer index OR timestamp, spacing --frequency |
| service | microservice identifier |
| phi | Shapley value computed by the original implementation |
| detected | 0/1, decision of the upstream detector, available at that instant |
| incident | true incident ID; empty outside incidents |
| root_cause | true responsible service; empty outside incidents |

The metadata are the same for all services of a window. This version assumes
a single cause per incident. Each series must have the same set of
players in all windows. Truly null contributions may be zero;
missing observations must not be filled with zero automatically.
Different consecutive incidents need different IDs.

Without phi: the original game construction/attribution step is missing.
Without root_cause/incident: rankings can be obtained, but not supervised A@k.
Without normal windows: a healthy reference cannot be calibrated.
Do not use root_cause or incident to compute scores or update references.

## Implemented definitions

Delta = phi(t)-phi(t-1), keeping negative values.
C = max(Delta,0).
B = median of the last H windows classified as normal by the detector.
MAD = median of |phi-B| over that history.
L = max((phi-B)/max(MAD,scale_floor),0).
Separate normalisation of C and L: divide by the maximum over the services of the window;
when all values are zero, the normalised vector is zero.
R = alpha*C_normalised + (1-alpha)*L_normalised.
P = fraction of the last K available windows in which L > threshold;
P is context and does not enter the ranking.

The horizon H counts eligible normal observations, not H chronological windows.
The scale_floor has the same unit as phi and must be chosen during
calibration. It avoids divisions by zero; very small values may produce
very large levels. MAD is not multiplied by 1.4826 in this implementation.
The initial configurations are examples, not validated parameters.

The first window of each sequence of an incident ID is onset; the
following ones are persistent. This is an operational definition from ground truth,
not a confirmation of a high level in all those windows.
Windows without the minimum history are excluded FROM ALL methods for a
paired comparison. coverage makes those exclusions visible.
By default only incident windows flagged by the detector are evaluated.
--all-incident-windows runs a diagnostic analysis of the attribution independent
of the detector. Report that option explicitly. Detector failures must not
be presented as end-to-end success; coverage accompanies accuracy.

Ties: A@k and AvgR are expected values under uniform random tie-breaking. This avoids favouring
a cause by its name when Delta is zero. Hence A@k may be fractional.
Cause outside the candidates: A@k=0 and rank=n+1 (declared penalty).

Alpha=1 recovers change-positive, NOT necessarily the signed delta.
GambitRCA-Delta here implements the manuscript's definition of delta. Equivalence
with published results requires checking the original code, aggregations,
thresholds, tie policy and window handling.

## Outputs

- comparison.csv and comparison.tex: A@1, A@2, A@3, AvgR per method and phase,
  total/eligible number of windows and coverage. Persistent A@k corresponds
  to the proposed PRR@k, with the eligible denominator shown.
- window_metrics.csv: metrics and exclusions per window, phase and method.
- temporal_scores.csv: phi, delta, reference, MAD, L, P and combined score.
- incident_macro.csv: mean per incident, then mean across incidents;
  prevents long incidents from dominating the global per-window mean.
- config.json: parameters, tie policy and SHA256 hash of the input.

Do not optimise alpha/H/K/floor on the test incidents. Choose parameters
on a chronologically earlier calibration set, freeze them and run on the
test set. Allow a normal warm-up beforehand; report the exclusions. For
confidence intervals, resample whole incidents, not windows.
This version does not implement statistical significance or automatic selection.

## Controlled check (not results on the real dataset)

```bash
python3 evaluate_gambitrca.py --demo synthetic.csv
python3 evaluate_gambitrca.py --input synthetic.csv --output synthetic_results
```

The synthetic scenario has 30 normal windows and an anomalous plateau of 20 windows.
It only serves to check that the level signal remains after the initial delta.

Multi-root windows (updated benchmark)
------------------------------------
`root_cause` accepts a legacy service name or a JSON array of unique service names.
Preparation retains the union of injected services in each occupied window.
A@k is expected recall@k: mean per-root probability of inclusion in the top-k,
with uniform resolution of ties. AvgR is the mean expected rank of all true roots
(window-weighted in comparison.csv). Precision@k is expected hits divided by
min(k, number of candidates). Single-root A@k and AvgR retain their old definitions.
If a window has more than k roots, recall@k cannot exceed k/root_count.
Multi-root windows have phase=mixed; onset/persistent still refer to inferred
contiguous single-root windows, not verified injection boundaries. Inferred IDs
identify contiguous windows with the same root set, not individual injections;
incident_macro.csv is therefore a proxy grouping, not true incident-level accuracy.
Large windows mix normal and anomalous telemetry and can combine sequential
incidents. These scores describe recovery of the window's union of causes.
No roots or injection labels affect service scores or detector-negative references.
With insufficient normal reference windows, coverage is zero and accuracy is NaN;
resource measurements still describe method execution including eligibility checks.
Do not reduce min-normal merely to force accuracy for large windows.

Rerun all requested sizes to get a consistent metric schema. Use a new output
folder and omit --reuse-prepared to avoid mixing old and new results:
python benchmark_windows.py --input "$HOME/GambitRCA-dados/art3_rca_all_datase.csv" --output "$HOME/GambitRCA-dados/benchmarks_multiroot" --minutes 1 2 3 5 7 9 11 13 15 30 60 600 1000 1200 --repeats 3
