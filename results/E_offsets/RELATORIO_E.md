# Etapa E — desvios de janela, início/sustentado, tempo e memória (commit e87766b)

## Configuração
- Configuração do artigo: product, τ=50, α=0,5. Também corri count; os resultados estão em summary.csv.
- Desvios de início: 0, 0,2, 0,4, 0,6 e 0,8 da janela. Os desvios distintos são min(5, w), por isso a janela de 1 tick tem um só alinhamento efetivo.
- Fases: "onset" é a primeira janela que interseta a injeção; "sustained" são as seguintes.
- TraceRCA: 33 casos, cobertura "complete", H_ref 120/60 min.
- ShapleyIQ: 148 cenários de avaliação, cobertura "any", H_ref 30/5 s.

## A@1 fim-a-fim: média [mín–máx] sobre os desvios

| Janela | Δ | P | Estático |
|---|---|---|---|
| TraceRCA trace, 2 min | 0,53 [0,48–0,56] | 0,49 [0,48–0,49] | 0,73 [0,72–0,74] |
| TraceRCA trace, 5 min | 0,59 [0,45–0,67] | 0,55 [0,50–0,59] | 0,73 [0,67–0,76] |
| TraceRCA trace, 15 min | 0,55 [0,36–0,68] | 0,52 [0,42–0,59] | 0,70 [0,62–0,76] |
| TraceRCA trace, 60 min | 0,38 [0,30–0,42] | 0,20 [0,15–0,24] | 0,46 [0,39–0,55] |
| TraceRCA admxgb, 2 min | 0,74 [0,64–0,80] | 0,79 [0,79–0,80] | 0,98 [0,97–0,98] |
| TraceRCA admxgb, 5 min | 0,78 [0,58–0,92] | 0,79 [0,79–0,80] | 0,98 [0,97–0,99] |
| ShapleyIQ, 5 s | 0,25 [0,23–0,25] | 0,04 [0,03–0,04] | 0,57 [0,56–0,57] |
| ShapleyIQ, 60 s | 0,10 [0,09–0,11] | 0,00 | 0,63 [0,62–0,64] |

- No TraceRCA o alinhamento da janela muda Δ até 0,34 em A@1: a 15 min vai de 0,36 a 0,68, e com a seleção admxgb a 5 min vai de 0,58 a 0,92.
- O estático é muito mais estável.

## Início vs. sustentado (desvio 0, A@1 fim-a-fim)

| Conjunto e janela | Fase | Δ | P | Estático |
|---|---|---|---|---|
| TraceRCA trace, 5 min | início | 0,76 | 0,61 | 0,76 |
|  | sustentado | 0,25 | 0,32 | 0,72 |
| TraceRCA admxgb, 5 min | início | 1,00 | 0,82 | 1,00 |
|  | sustentado | 0,32 | 0,79 (condicional 1,00) | 0,97 |
| ShapleyIQ, 5 s | início | 0,00 | 0,00 | 0,55 |
|  | sustentado | 0,28 | 0,04 | 0,56 |

- No ShapleyIQ, Δ e P abstêm-se sempre na janela de início, porque não há janela anterior ao cenário.
- Δ só é competitivo com o estático na janela de início do TraceRCA. Na fase sustentada cai bastante, porque Δ≈0 quando a falha se mantém.

## Tempo e memória (Mac mini, 1 núcleo)
- Avaliação de uma configuração com todas as janelas e casos:
  - TraceRCA: mediana 0,038 s, máximo 0,21 s.
  - ShapleyIQ: mediana 0,10 s, máximo 0,48 s.
- Execução completa desta etapa: 5,2 s e 131 MB por seleção no TraceRCA; 13,0 s e 207 MB no ShapleyIQ.
- O custo dominante é a preparação:
  - TraceRCA (prepare_minutes, todos os τ e seleções): 53 s e 2,2 GB. O pipeline original levava 311–325 s e 15,9–18,2 GB.
  - ShapleyIQ: leitura dos JSON em 1 102 s (sobretudo descarga do OneDrive), adaptação e ADMXGB em 24,5 s e 428 MB.
