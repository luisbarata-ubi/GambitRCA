# Stage L2: the dominant entry service (post-hoc analysis, ONLY on the 60 RCAEval calibration cases)

The 180 test cases were not touched. Fixed: 60 s tick, window 5, τ=50 ms, γ=1. The gain is estimated with leave-one-out (LOO): in each case, the configuration is chosen on the other 59.

## Depth
- Measured as the median, over the traces before the fault, of the position of the service's spans (0 = root of the trace).
- First attempt: minimum distance to the entry points in the service graph. It fails on Online Boutique (OB): every service appears as the root of some trace (direct calls from the load generator), so all get depth 0.
- Weight β applied to the score: s·(1+β·d) if s > 0; s/(1+β·d) if s ≤ 0, with d normalised by its maximum.
- No OB case and 1 TT case have the root at depth 0 (where the weight would hurt).

## A@1 under LOO (60 cases)

| Variant | A@1 LOO | OB | TT | Gain vs frozen [95% CI] |
|---|---|---|---|---|
| Frozen (single K) | 0.28 | 0.03 | 0.52 | — |
| + depth only | 0.29 | 0.03 | 0.55 | +0.01 [−0.03; +0.06] |
| + pre-fault reference only | 0.44 | 0.16 | 0.72 | +0.16 [+0.08; +0.24] |
| + own latency only | 0.21 | 0.03 | 0.38 | −0.07 [−0.14; −0.02] |
| pre-fault + own latency | 0.57 | 0.24 | 0.89 | +0.29 [+0.19; +0.40] |
| pre-fault + own latency + depth (chosen β = 1) | **0.59** | **0.27** | **0.91** | **+0.31 [+0.21; +0.42]** |

The gain from depth on top of pre-fault + own latency is +0.025 [0.00; +0.06].

## Reading
- **Depth alone does not fix the dominant entry service.** The frontend wins because it accumulates slow calls in absolute value; multiplying by (1+d) does not compensate for orders of magnitude.
- **The correction that matters is the pre-fault reference with own latency:** +0.29.
- **Depth gives a small, consistent extra:** +0.025, with no case made worse under LOO.
- **OB remains hard (0.27).** In CPU and disk faults the root barely changes its own latency.

Files: results/L_rcaeval/L2 (minimum depth in the graph) and L2b (depth as the median over traces). Scripts: src/gambitrca/rcaeval_l2_calib.py and rcaeval_l2b_calib.py.
