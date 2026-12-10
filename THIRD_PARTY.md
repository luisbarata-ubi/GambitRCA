# Third-party code (not included; obtain it at the commits listed)

| Expected folder | Repository | Commit | Use |
|---|---|---|---|
| `third_party/ShapleyIQ` | https://github.com/lonyle/ShapleyIQ | `8d964f65ed0a4b240116d7c45259a9cf2066c6b3` | ShapleyIQ (`rca4tracing.rca.shapley_value_rca`) and MicroRank (`rca4tracing.rca.baselines.MicroRank`). Only the `rca4tracing` package is needed. The external dependencies that are not used (yaml, requests) are replaced by `src/gambitrca/shims`. |
| `third_party/TraceRCA` | https://github.com/NetManAIOps/TraceRCA | `b9087c72d201fbb17d724114cd389de4854815ad` | TraceRCA (feature selection, 3-sigma detection, rule mining). Runs in a separate environment (`requirements/tracerca.txt`). |

```bash
mkdir -p third_party
git clone https://github.com/lonyle/ShapleyIQ third_party/ShapleyIQ && git -C third_party/ShapleyIQ checkout 8d964f65ed0a4b240116d7c45259a9cf2066c6b3
git clone https://github.com/NetManAIOps/TraceRCA third_party/TraceRCA && git -C third_party/TraceRCA checkout b9087c72d201fbb17d724114cd389de4854815ad
```
