# Etapa D — baselines e varrimentos (commit bd6fdd6)

## Configuração
- TraceRCA: 33 casos, cobertura "complete", H_ref 120/60 min, janelas 1, 2, 5, 15 e 60 min.
- ShapleyIQ: 148 cenários de avaliação, cobertura "any", H_ref 30/5 s, janelas 1, 5, 10 e 60 s.
- Grelha: τ {0,20,50,100,200} × construção {product, max, count, sum} × α {0, 0,25, 0,5, 0,75, 1}.
- IC95 por bootstrap sobre casos (1000 reamostragens). Valores completos em */summary.csv, nas fases all/onset/sustained.
- Baselines: Static-phi (φ da janela, sem camada temporal), construções max-only e count-only, Change-positive (max(Δ,0)) e RobustZ (só o nível L).

## A@1 fim-a-fim a τ=50 e α=0,5

| Conjunto | Janela | Construção | Δ | P | Change+ | RobustZ | Estático |
|---|---|---|---|---|---|---|---|
| TraceRCA, admxgb_trace | 2 min | product | 0,56 | 0,49 | 0,56 | 0,58 | 0,72 |
|  |  | count | 0,46 | 0,45 | 0,46 | 0,59 | 0,73 |
|  |  | max | 0,47 | 0,39 | 0,47 | 0,49 | 0,61 |
|  | 5 min | product | 0,56 | 0,50 | 0,57 | 0,61 | 0,76 |
|  |  | count | 0,53 | 0,58 | 0,55 | 0,62 | 0,77 |
| TraceRCA, admxgb (com fuga) | 2 min | product | 0,80 | 0,80 | 0,81 | 0,80 | 0,98 |
|  | 5 min | product | 0,71 | 0,80 | 0,73 | 0,80 | 0,99 |
|  | 5 min | max | 0,83 | 0,80 | 0,85 | 0,80 | 0,99 |
| ShapleyIQ | 1 s | product | 0,19 | 0,11 | 0,19 | 0,12 | 0,30 |
|  |  | count | 0,21 | 0,15 | 0,21 | 0,15 | 0,42 |
|  | 5 s | product | 0,25 | 0,04 | 0,26 | 0,04 | 0,56 |
|  |  | count | 0,22 | 0,04 | 0,23 | 0,05 | 0,72 |

## Varrimento de τ (product, α=0,5; Δ / P / Estático)

| τ | TraceRCA trace, 5 min | ShapleyIQ, 5 s |
|---|---|---|
| 0 | 0,41 / 0,36 / 0,55 | 0,22 / 0,03 / 0,53 |
| 20 | 0,56 / 0,55 / 0,77 | 0,25 / 0,04 / 0,56 |
| 50 | 0,56 / 0,50 / 0,76 | 0,25 / 0,04 / 0,56 |
| 100 | 0,61 / 0,53 / 0,76 | 0,25 / 0,04 / 0,55 |
| 200 | 0,65 / 0,56 / 0,76 | 0,24 / 0,04 / 0,51 |

## Varrimento de α para P (product, τ=50; A@1 [IC95], com o condicional entre parênteses)
- **TraceRCA trace, 2 min:** α=0: 0,58 [0,41–0,72] (0,70); α=0,25: 0,59 (0,72); α=0,5: 0,49 [0,36–0,63] (0,60); α=0,75: 0,49; α=1: 0,43 (0,57).
- **TraceRCA trace, 5 min:** α=0: 0,61; α=0,25: 0,61; α=0,5: 0,50; α=0,75: 0,50; α=1: 0,44.
- **TraceRCA admxgb, 2 e 5 min:** 0,80 para α ≤ 0,75; α=1: 0,64 a 2 min e 0,56 a 5 min.
- **ShapleyIQ:** praticamente insensível a α (0,10–0,12 a 1 s; 0,03–0,04 a 5 s), porque P se abstém na maioria das janelas.

## Leitura
- Em todos os conjuntos, janelas e construções, a atribuição estática é a melhor.
- Change-positive ≈ Δ. A parte negativa de Δ quase não altera a ordenação.
- RobustZ (P com α=0) ≥ P com α=0,5 no TraceRCA. O termo Δ dentro de P piora o resultado.
- τ=0 piora claramente no TraceRCA; entre 20 e 200 ms o efeito é pequeno.
- max-only é a pior construção. count-only é tão boa como o produto, ou melhor.

## Custos
- Grelha TraceRCA: 43 s e 165 MB por seleção, com 500 configurações.
- Grelha ShapleyIQ: 77 s e 251 MB, com 400 configurações.
