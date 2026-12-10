# Etapa C — protocolo calibração/avaliação (commits 8e38967 + 7f4d37f)

## Protocolo
- **Divisão.** ShapleyIQ usa a mesma divisão do ADMXGB: 143 cenários de calibração e 148 de avaliação. TraceRCA divide os 33 casos 50/50, estratificados pela raiz (seed 20261208): 16 de calibração e 17 de avaliação. Ver split_*/split.csv.
- **Grelha, só em calibração.**
  - Janela {1,2,3,5,7,9,11,13,15,20,30,60} ticks, em minutos no TraceRCA e em segundos no ShapleyIQ.
  - Construção {product, max, count, sum}; τ {0,20,50,100,200}; α {0,0,25,0,5,0,75,1}.
  - H_ref/mínimo: TraceRCA {60/30, 120/60} min; ShapleyIQ {30/5, 60/10, 120/60} s.
  - Cobertura: TraceRCA "complete"; ShapleyIQ "any", porque os cenários de cerca de 36 s não cobrem janelas completas.
- **Critério de escolha.** Maior A@1 fim-a-fim na calibração. Desempates, por esta ordem: A@3, AvgR, janela menor, τ menor, construção, α menor.
- **Configuração comum.** É a mesma (janela em ticks, construção, τ, α) nos dois conjuntos de dados e maximiza a média de A@1 de calibração entre os dois. O H_ref é o escolhido por cada conjunto.
- **Avaliação.** Cada escolha é avaliada uma única vez nos casos retidos, com IC95 por bootstrap sobre casos (1000 reamostragens).
- **Seleções.** "trace" usa admxgb_trace em ambos os conjuntos (principal). "admxgb" usa a seleção admxgb no TraceRCA, que contém fuga de rótulos (ver etapa A).

## Resultados nos casos retidos (A@1 fim-a-fim [IC95], A@3, AvgR)
Valores completos em eval_trace/evaluation_summary.csv e eval_admxgb/evaluation_summary.csv.

### Principal: admxgb_trace

| Conjunto | Método | Escolha específica | A@1 | A@3 | AvgR | Comum | A@1 | A@3 | AvgR |
|---|---|---|---|---|---|---|---|---|---|
| TraceRCA (17) | Δ | 15 min, count, τ50 | 0,65 [0,44–0,85] | 0,88 | 2,50 | 15, count, τ50 | 0,65 | 0,88 | 2,50 |
| TraceRCA | P | 15 min, count, τ20, α0 | 0,68 [0,47–0,88] | 0,85 | 3,24 | 1, count, τ50, α0 | 0,68 | 0,88 | 2,25 |
| TraceRCA | Estático | 20 min, count, τ50 | 0,71 [0,47–0,94] | 1,00 | 1,41 | 20, count, τ50 | 0,71 | 1,00 | 1,41 |
| ShapleyIQ (148) | Δ | 5 s, product, τ100 | 0,25 [0,23–0,28] | 0,39 | 10,73 | 15, count, τ50 | 0,23 | 0,30 | 12,12 |
| ShapleyIQ | P | 1 s, count, τ50, α0 | 0,15 [0,13–0,18] | 0,20 | 14,46 | 1, count, τ50, α0 | 0,15 | 0,20 | 14,46 |
| ShapleyIQ | Estático | 60 s, count, τ50 | 0,77 [0,72–0,82] | 0,97 | 1,48 | 20, count, τ50 | 0,76 | 0,96 | 1,70 |

Change-positive fica próximo de Δ (TraceRCA 0,65; ShapleyIQ 0,27). RobustZ dá o mesmo A@1 fim-a-fim que P com α=0.

### Com a seleção admxgb no TraceRCA (com fuga)

| Método | Escolha específica | A@1 [IC95] | Comum | A@1 [IC95] |
|---|---|---|---|---|
| Δ | 15 min, sum, τ0 | 0,91 [0,82–1,00] | 15, count, τ200 | 0,88 [0,79–0,97] |
| P | 2 min, count, τ0, α0 | 0,94 [0,82–1,00] | — | 0,94 |
| Estático | — | 1,00 | — | 1,00 |

## Observações
- Em todas as escolhas, a calibração seleciona α=0. P fica então reduzido ao nível robusto L, sem o termo Δ, e coincide com RobustZ. O α=0,5 do artigo não é o escolhido.
- Em todos os conjuntos e seleções, a atribuição estática φ é ≥ Δ e P nos casos retidos.
- A construção escolhida é quase sempre "count" (|C_i|), e não o produto do artigo.
- Custos: cada grelha de calibração leva 57–133 s e usa 220–500 MB, 1 200 combinações cada. A seleção e a avaliação levam poucos segundos.
