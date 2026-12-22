# GambitRCA-∆/P: An Approach with Two Variants to Anomaly Root-Cause Identification in Microservices Using Cooperative Game Theory with Tumbling Windows and Shapley Values over Latency

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25097349.svg)](https://doi.org/10.5281/zenodo.25097349)

Repository: https://github.com/luisbarata-ubi/GambitRCA

Archived version (Zenodo): https://doi.org/10.5281/zenodo.25097349

Code, frozen configurations, protocols and results of the paper on GambitRCA. GambitRCA is a root-cause localization method for microservices that uses only per-service aggregates per window: the number of slow calls (latency > τ) and the maximum latency.

It is compared with ShapleyIQ, TraceRCA and MicroRank on three datasets:
- TraceRCA: 33 incidents, 16 for calibration and 17 held out;
- ShapleyIQ: 291 scenarios, 143 for calibration and 148 held out;
- RCAEval RE2/RE3 with traces: 240 cases, 60 for calibration and 180 for testing.

## Method names
The paper and the tables in `results/paper_tables/` use the final names. Reports written earlier during the work use older names:

| Final name | Older names in the reports | Rule |
|---|---|---|
| GambitRCA-P | K, single K, frozen K, Pv2 | accumulates attribution from incident onset, with the caller penalty |
| GambitRCA-Δ | M, rule M, Δv2 | change against the window before onset, exclusive latency, depth weight, caller penalty |
| GambitRCA-P0 | Pv1, P_orig, `GambitRCA-P` in Stages A–I | rule P of the submitted version (positive change mixed with a robust deviation, α = 0.5) |
| GambitRCA-Δ0 | Δv1, delta_orig, `GambitRCA-Delta` in Stages A–I | rule Δ of the submitted version (change between adjacent windows) |

## Layout
- `src/gambitrca/`: code of the method, of the protocols and of the baseline runners.
  - `frozen/`: frozen configurations (`FROZEN_CONFIG_*.json`) and frozen protocols (`PROTOCOL_*.md`), each committed before the results it applies to. Their text was translated to English later; the original versions, with their commit dates, are in the git history of the working repository.
- `src/original/`: original GambitRCA code (earlier version of the paper). `src/repro/` reproduces that code.
- `results/<stage>/`: reports (`REPORT_*.md`), CSV summaries, metadata of each run (`*meta*.json`, with the command and the commit), `.tex` tables and figures. Left out:
  - the data and the aggregated series, which are rebuilt with the commands below;
  - three grid CSV files larger than 50 MB (`results/C_protocol/calib/shapleyiq_*/case_metrics.csv`).
- `THIRD_PARTY.md`: external repositories and the commits used.

## Installation (tested on macOS 26, Apple M4, Python 3.9.6)
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements/main.txt
python3 -m venv third_party/.venv-tracerca && third_party/.venv-tracerca/bin/pip install -r requirements/tracerca.txt
python3 -m venv third_party/.venv-rcaeval && third_party/.venv-rcaeval/bin/pip install -r requirements/rcaeval.txt   # pyarrow, only to convert RCAEval
cp env.example.sh env.sh && source env.sh
```
Then clone the third-party code (see `THIRD_PARTY.md`).

## Data (not included)
| Dataset | Source | Where to put it |
|---|---|---|
| TraceRCA, subject B (`art3_rca_all_datase.csv`, with an `anomaly` column holding ADMXGB predictions, and `ret_info.csv` with the faults) | TraceRCA authors' release: https://github.com/NetManAIOps/TraceRCA (see its README for the data and its terms of use) | `~/GambitRCA-dados/` |
| ShapleyIQ (Train Ticket traces and scenario files) | ShapleyIQ authors' release: https://github.com/lonyle/ShapleyIQ (see its README for the data and its terms of use) | `$SHAPLEYIQ_DATA` |
| RCAEval RE2-OB, RE2-TT, RE3-OB, RE3-TT (traces) | Hugging Face `phamquiluan/RCAEval`, revision `8b6c06a7a15bcecdbf70b611a13b789c5925dc17`, MIT: `src/gambitrca/rcaeval_download.sh` (≈ 2.6 GB, data files only) | `~/GambitRCA-dados/RCAEval` |

ShapleyIQ scenarios: the data folder has 407 scenario files (380 in the main folder and 27 in `20220415/`); 116 of them are empty (`[]`, no traces). The 291 non-empty files are the cases (rule `n_traces > 0` in `prepare_shapleyiq.py`, applied again in `adapt_shapleyiq.py` and `admxgb_shapleyiq.py`).

## Preparation
```bash
# TraceRCA: per-minute aggregates, cases and own latency
python src/repro/prepare_minutes.py --output results/prep/tracerca_minutes
python src/gambitrca/adapt_tracerca.py --minutes-prep results/prep/tracerca_minutes --faults ~/GambitRCA-dados/ret_info.csv --frozen src/original/frozen_match_config.json --output results/prep/tracerca
python src/gambitrca/prepare_exclusive_tracerca.py --base-prep results/prep/tracerca --output results/prep/tracerca_excl
# ShapleyIQ
python src/gambitrca/prepare_shapleyiq.py --output results/prep/shapleyiq_raw
python src/gambitrca/admxgb_shapleyiq.py --raw results/prep/shapleyiq_raw --output results/B_shapleyiq/admxgb
python src/gambitrca/adapt_shapleyiq.py --raw results/prep/shapleyiq_raw --detector results/B_shapleyiq/admxgb --output results/prep/shapleyiq
# RCAEval
src/gambitrca/rcaeval_download.sh
third_party/.venv-rcaeval/bin/python src/gambitrca/rcaeval_convert.py
# Series with τ ∈ {0, 20, 50, 100, 200} for the sensitivity stages (P, Q-τ, R, S)
python src/gambitrca/prepare_exclusive_tracerca.py --base-prep results/prep/tracerca --output results/R_prep/tracerca_excl_tau --taus 0 20 50 100 200
python src/gambitrca/build_semisynthetic_shapleyiq.py --raw results/prep/shapleyiq_raw --cases results/prep/shapleyiq/cases.csv --block 120 --seed 1 --taus 0 20 50 100 200 --output results/R_prep/shapleyiq_B120_seed1_tau
```

## One command per result
Each `results/<stage>/REPORT_*.md` describes the protocol and the numbers. Each results folder has a `*meta*.json` with the exact command and the commit.

| Result | Command | Report |
|---|---|---|
| Stages A–E: reproduction, protocol, sweeps, offsets | `src/gambitrca/stage_A_tracerca.sh`, `stage_B_shapleyiq.sh`, `stage_C_protocol.sh`, `stage_D_sweeps.sh`, `stage_E_offsets.sh` | `results/{A..E}_*/` |
| Comparison with ShapleyIQ, MicroRank and TraceRCA on the held-out cases (F) | `python src/gambitrca/baselines_shapleyiq_dataset.py --output results/F_baselines/shapleyiq`; `python src/gambitrca/baselines_tracerca_dataset.py --output results/F_baselines/tracerca`; `third_party/.venv-tracerca/bin/python src/gambitrca/baselines_tracerca_method.py --dataset {tracerca,shapleyiq} --output results/F_baselines/tracerca_method_{…}`; `python src/gambitrca/gambit_lines_F.py results/F_baselines/gambit` | `results/F_baselines/REPORT_F.md` |
| Deviation from the published values (F2) | `python src/gambitrca/f2_microrank_sanity.py results/F2_sanity/microrank`; `third_party/.venv-tracerca/bin/python src/gambitrca/f2_tracerca_sanity.py results/F2_sanity/tracerca` | `results/F2_sanity/REPORT_F2.md` |
| Self-detection (G, H) | `src/gambitrca/stage_G_self_detection.sh`, `stage_H_shapleyiq_selfdet.sh` | `results/G_*`, `results/H_*` |
| Frozen improvements (I) | `src/gambitrca/stage_I_calibrate.sh`; `python src/gambitrca/improvements.py evaluate --frozen src/gambitrca/frozen/FROZEN_CONFIG_stage_I.json --output results/I_improvements/heldout` | `results/I_improvements/` |
| Window size (J) | `python src/gambitrca/stage_J_window_sweep.py results/J_window_sweep` | `results/J_window_sweep/REPORT_J.md` |
| Error analysis and corrections (K, K2) | `python src/gambitrca/k_graphs.py`; `python src/gambitrca/k_error_analysis.py`; `python src/gambitrca/k_loo.py results/K_error_analysis`; `python src/gambitrca/k_eval_heldout.py results/K_error_analysis/heldout` | `results/K_error_analysis/REPORT_K*.md` |
| Final test on RCAEval (L, protocol frozen in `frozen/PROTOCOL_L_RCAEval.md`) | `python src/gambitrca/rcaeval_gambit.py calibrate results/L_rcaeval`; `python src/gambitrca/rcaeval_gambit.py test results/L_rcaeval 60`; `python src/gambitrca/rcaeval_baselines.py results/L_rcaeval test`; `third_party/.venv-tracerca/bin/python src/gambitrca/rcaeval_tracerca.py results/L_rcaeval test`; `python src/gambitrca/rcaeval_report.py results/L_rcaeval` | `results/L_rcaeval/REPORT_L*.md` |
| GambitRCA-Δ (rule M): pre-fault reference, own latency and depth, developed after the first RCAEval test of GambitRCA-P | `python src/gambitrca/m_depth.py results/M_depth calibration`; `python src/gambitrca/m_depth.py results/M_depth evaluation`; `python src/gambitrca/rcaeval_m_test.py results/M_depth` | `results/M_depth/REPORT_M.md` |
| Case-by-case comparison with ShapleyIQ (N) | `python src/gambitrca/baselines_shapleyiq_dataset.py --which calibration --output results/N_vs_shapleyiq/shapleyiq_cal`; `python src/gambitrca/n_gamma.py results/N_vs_shapleyiq` | `results/N_vs_shapleyiq/REPORT_N.md` |
| Runtimes and scalability (O) | `src/gambitrca/o_run_all.sh`; `third_party/.venv-tracerca/bin/python src/gambitrca/o_report.py results/O_runtime` | `results/O_runtime/REPORT_O.md`, `runtime_table.tex`, `scaling_loglog.pdf` |
| Ablation, phase split and normal-only graphs (Q) | `python src/gambitrca/q_graphs_normal.py results/Q_ablation`; `python src/gambitrca/q_ablation.py results/Q_ablation all`; `python src/gambitrca/q_ablation.py results/Q_ablation normal`; `python src/gambitrca/q_tables.py` | `results/Q_ablation/tab_phase.tex`, `scaling_*.csv` |
| Extended ablation (S) and sensitivity to window (P), τ (Q-τ), γ/β and offset (R) | `python src/gambitrca/s_sensitivity.py results/S_sens tracerca shapleyiq rcaeval`; `python src/gambitrca/s_tables.py` | `results/S_ablation_main/`, `results/P_window_KM/`, `results/Q_tau/`, `results/R_sens/` (tables and CSV) |
| Audit analyses (T): paired bootstrap against the baselines, sensitivity CIs, α and RQ3 isolation, all methods on the same capped traces, memory of every method | `python src/gambitrca/t_paired_bootstrap.py results/T_audit/paired_bootstrap`; `python src/gambitrca/s_sensitivity.py results/S_sens --exps=alpha,alpha2,rq3` then `python src/gambitrca/t_alpha_rq3_tables.py results/T_audit/alpha_rq3`; `python src/gambitrca/t_same_traces_prep.py results/T_audit/same_traces`, the RCAEval runs with `GAMBIT_CONV=results/T_audit/same_traces/converted`, then `python src/gambitrca/t_same_traces_table.py results/T_audit/same_traces`; `src/gambitrca/t_memory.sh results/T_audit/baseline_memory` then `python src/gambitrca/t_memory_table.py results/T_audit/baseline_memory` | `results/T_audit/REPORT_T.md` |
| ADMXGB labels on TraceRCA and GambitRCA-P0 with the ADMXGB call filter (U) | `python src/gambitrca/u_admxgb_check.py <data>/art3_rca_all_datase.csv results/U_admxgb_check` | `results/U_admxgb_check/REPORT_U.md` |
| Tables of the paper | `python src/gambitrca/paper_tables.py results/paper_tables` | `results/paper_tables/*.tex` |

The scripts refuse to run with uncommitted changes in `src/` (the commit is recorded in each result). Commit before running.

## How to cite
If you use this code or these results, please cite the paper and the archived version of the repository:

> Barata, L. M., Lopes, E., Inácio, P. R. M., Freire, M. M. *GambitRCA-∆/P: An Approach with Two Variants to Anomaly Root-Cause Identification in Microservices Using Cooperative Game Theory with Tumbling Windows and Shapley Values over Latency.* Code and results archived at Zenodo, https://doi.org/10.5281/zenodo.25097349.

Citation metadata is also in `CITATION.cff`.

## Licence
MIT (see `LICENSE`). The datasets and the third-party code have their own licences.
