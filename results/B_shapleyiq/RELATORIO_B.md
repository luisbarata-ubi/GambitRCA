# Etapa B — ShapleyIQ com ADMXGB (commit 26a8cd0)

## Detetor ADMXGB (results/B_shapleyiq/admxgb/detector_metrics.json)
- Split por cenário 50/50 estratificado pelo serviço injetado: 143 cenários de calibração/treino e 148 de avaliação (291 cenários não vazios).
- Na avaliação: precisão 0,823, recall 0,984, F1 0,896, AP 0,953 e ROC-AUC 0,844 (limiar 0,1667, escolhido por F1 máximo out-of-fold na calibração).
- **Pressuposto:** os 3 584 traces que só existem em traces/ (sem cenário) foram tratados como normais. Todos os traces de cenário tocam a raiz injetada, por isso não há negativos dentro dos cenários.
- Tempo de treino 24,5 s; memória 428 MB.

## Construção
- Chamadas obtidas a partir dos spans, com arestas pai→filho entre serviços diferentes e arestas `<entry>`→serviço para os spans raiz (6 serviços só aparecem como raiz).
- Latência = duração do span; tick = 1 s; 17 candidatos.
- Ficheiros: 407 ficheiros de cenário, dos quais 116 estão vazios e 291 são casos válidos (44 com várias raízes).

## Resultados (148 cenários de avaliação, seleção admxgb_trace, τ=50, produto, α=0,5, cobertura "any")
Métricas fim-a-fim: abstenções e falhas contam como falha. Os valores entre parênteses são condicionais às janelas avaliadas. Ver summary.csv.

| Janela | Δ A@1 [IC95] | Δ A@3 | Δ AvgR | Estático A@1 | Estático A@3 | Estático AvgR |
|---|---|---|---|---|---|---|
| 1 s | 0,19 [0,17–0,21] (0,22) | 0,34 | 11,65 | 0,30 | 0,53 | 8,65 |
| 5 s | 0,25 [0,22–0,27] (0,28) | 0,39 | 10,68 | 0,56 | 0,89 | 2,72 |
| 10 s | 0,23 (0,30) | 0,36 | 11,27 | 0,58 | 0,92 | 2,26 |
| 60 s | 0,10 (0,35) | 0,14 | 15,39 | 0,64 [0,58–0,71] | 0,97 | 1,67 |
| 600 s | 0,45 (0,55) | 0,62 | 7,05 | 0,61 | 0,94 | 1,69 |
| 6000 s | 0,21 | 0,51 | 5,58 | 0,22 | 0,48 | 4,61 |

### GambitRCA-P
- Com H_ref=120 s e mínimo de 60 s (unidades = ticks de 1 s), P abstém-se em todos os casos: cada cenário dura cerca de 36 s e não existe referência normal anterior.
- Com H_ref=30 s e mínimo de 5 s:

| Janela | Casos avaliados | A@1 fim-a-fim | A@1 condicional | A@3 condicional |
|---|---|---|---|---|
| 1 s | 117/148 | 0,11 | 0,50 | 0,88 |
| 5 s | 30/148 | 0,04 | 0,58 | 0,94 |

  A partir de 60 s, P não é avaliável.
- RobustZ comporta-se da mesma forma.

### Outros resultados
- Change-positive fica próximo de Δ.
- Com a seleção "all" os resultados são praticamente iguais aos de admxgb_trace.
- Com cobertura "complete", Δ e o estático degradam-se a partir de 5 s, porque os cenários não cobrem janelas completas.

## Leitura
- No ShapleyIQ, a camada temporal (Δ, P) fica abaixo da atribuição estática.
- Os cenários são isolados e curtos e não têm período normal antes da falha. Δ abstém-se sempre na primeira janela, e P não tem referência.
- Os valores 0,91 do artigo não são reproduzidos com este protocolo.

## Custos
- Cada execução da grelha demora 3–4 s e usa cerca de 190 MB.
- A avaliação de uma janela demora 0,05–0,27 s.
