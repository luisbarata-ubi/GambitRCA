# Etapa L2: o serviço de entrada dominante (análise posterior, SÓ nos 60 casos de calibração do RCAEval)

Os 180 casos de teste não foram tocados. Fixos: tick 60 s, janela 5, τ=50 ms, γ=1. O ganho é estimado com leave-one-out (LOO): em cada caso, a configuração é escolhida nos outros 59.

## Profundidade
- Medida como a mediana, nas traces anteriores à falha, da posição dos spans do serviço (0 = raiz da trace).
- Primeira tentativa: distância mínima às entradas no grafo de serviços. Falha no Online Boutique (OB): todos os serviços aparecem como raiz de alguma trace (chamadas diretas do gerador de carga), e por isso ficam todos com profundidade 0.
- Peso β aplicado ao score: s·(1+β·d) se s > 0; s/(1+β·d) se s ≤ 0, com d normalizada pelo máximo.
- Nenhum caso OB e 1 caso TT têm a raiz à profundidade 0 (onde o peso prejudicaria).

## A@1 em LOO (60 casos)

| Variante | A@1 LOO | OB | TT | Ganho vs congelada [IC95] |
|---|---|---|---|---|
| Congelada (K única) | 0,28 | 0,03 | 0,52 | — |
| + só profundidade | 0,29 | 0,03 | 0,55 | +0,01 [−0,03; +0,06] |
| + só referência pré-falha | 0,44 | 0,16 | 0,72 | +0,16 [+0,08; +0,24] |
| + só latência própria | 0,21 | 0,03 | 0,38 | −0,07 [−0,14; −0,02] |
| pré-falha + latência própria | 0,57 | 0,24 | 0,89 | +0,29 [+0,19; +0,40] |
| pré-falha + latência própria + profundidade (β escolhido = 1) | **0,59** | **0,27** | **0,91** | **+0,31 [+0,21; +0,42]** |

O ganho da profundidade por cima de pré-falha + latência própria é +0,025 [0,00; +0,06].

## Leitura
- **A profundidade, sozinha, não corrige o serviço de entrada dominante.** O frontend vence porque acumula chamadas lentas em valor absoluto; multiplicar por (1+d) não compensa ordens de grandeza.
- **A correção que pesa é a referência pré-falha com latência própria:** +0,29.
- **A profundidade dá um pequeno extra consistente:** +0,025, sem nenhum caso piorado no LOO.
- **O OB continua difícil (0,27).** Nas falhas de CPU e disco a raiz quase não altera a sua latência própria.

Ficheiros: results/L_rcaeval/L2 (profundidade mínima no grafo) e L2b (profundidade pela mediana nas traces). Scripts: src/gambitrca/rcaeval_l2_calib.py e rcaeval_l2b_calib.py.
