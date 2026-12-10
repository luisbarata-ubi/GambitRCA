# Código de terceiros (não incluído; obter nos commits indicados)

| Pasta esperada | Repositório | Commit | Uso |
|---|---|---|---|
| `third_party/ShapleyIQ` | https://github.com/lonyle/ShapleyIQ | `8d964f65ed0a4b240116d7c45259a9cf2066c6b3` | ShapleyIQ (`rca4tracing.rca.shapley_value_rca`) e MicroRank (`rca4tracing.rca.baselines.MicroRank`). Basta o pacote `rca4tracing`. As dependências externas que não são usadas (yaml, requests) são substituídas por `src/gambitrca/shims`. |
| `third_party/TraceRCA` | https://github.com/NetManAIOps/TraceRCA | `b9087c72d201fbb17d724114cd389de4854815ad` | TraceRCA (seleção de atributos, deteção 3-sigma, mineração de regras). Corre num ambiente à parte (`requirements/tracerca.txt`). |

```bash
mkdir -p third_party
git clone https://github.com/lonyle/ShapleyIQ third_party/ShapleyIQ && git -C third_party/ShapleyIQ checkout 8d964f65ed0a4b240116d7c45259a9cf2066c6b3
git clone https://github.com/NetManAIOps/TraceRCA third_party/TraceRCA && git -C third_party/TraceRCA checkout b9087c72d201fbb17d724114cd389de4854815ad
```
