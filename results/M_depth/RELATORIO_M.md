# Etapa M: verificação da variante L2b nas calibrações do TraceRCA e do ShapleyIQ (análise posterior)

- **Variante M:** referência pré-falha (delta acumulado), latência própria, τ=50 ms, janela 5, γ=1 e peso da profundidade β.
- **Profundidade:** distância mínima desde os serviços sem chamadores, no grafo da Etapa K.
- **Casos:** só os de calibração; os retidos não foram tocados.

| Dataset (calibração) | K única | M β=0 | M β=0,5 | M β=1 | M β=2 |
|---|---|---|---|---|---|
| TraceRCA (16), A@1 | 0,500 | 0,500 | 0,500 | 0,500 | 0,500 |
| TraceRCA, A@3 / AvgR | 0,69 / 3,72 | 0,59 / 4,69 | igual | igual | igual |
| ShapleyIQ (143), A@1 | **0,853** | 0,593 | 0,592 | 0,591 | 0,591 |
| ShapleyIQ, A@3 / AvgR | 0,98 / 1,29 | 0,67 / 4,13 | 0,67 / 4,13 | 0,67 / 4,14 | 0,67 / 4,14 |

- **A variante piora muito no ShapleyIQ** (−0,26 em A@1) e piora A@3 e AvgR no TraceRCA. Falha a condição "não piora", por isso **não foi congelada nem aplicada aos retidos nem aos 180 do RCAEval**.
- **A profundidade não muda nada** nestes datasets (diferenças ≤ 0,002). No ShapleyIQ, 41 dos 143 casos têm a raiz num serviço de entrada (profundidade 0).
- **A perda vem da referência pré-falha com latência própria,** coerente com a Etapa K: no ShapleyIQ o LOO escolheu a versão estática.

---
# Etapa M2: regra congelada pela disponibilidade de dados (decisão do Luís, 22:03) e aplicação única

> **ANÁLISE POSTERIOR sobre casos já usados.** Teste do RCAEval: Etapa L. Retidos do TraceRCA e do ShapleyIQ: Etapas F/I e K2.

**Regra** (frozen/FROZEN_CONFIG_M.json, commit 4e98e58):
- Quando há um período normal real antes da falha (TraceRCA, RCAEval): referência pré-falha, latência própria e profundidade β=1.
- Quando não há (ShapleyIQ, só tráfego semi-sintético de outros dias): K única, sem alterações.

O critério é a disponibilidade de dados, não o resultado.

## Tabela final, A@1 [IC95] / A@3 / AvgR

| Método | RCAEval teste (180) | TraceRCA retidos (17) | ShapleyIQ retidos (148) |
|---|---|---|---|
| **GambitRCA M (regra)** | **0,50 [0,43–0,57]** / **0,74** / **3,08** | 0,68 [0,47–0,88] / 0,71 / 3,62 | 0,87 [0,84–0,91] / 0,97 / 1,35 |
| GambitRCA K única | 0,23 [0,18–0,29] / 0,59 / 3,32 | 0,68 [0,47–0,88] / 0,71 / 3,29 | 0,87 [0,84–0,91] / 0,97 / 1,35 |
| ShapleyIQ | 0,19 [0,14–0,26] / 0,56 / 3,56 | 0,71 [0,47–0,94] / 0,76 / 2,71 | 0,91 [0,88–0,94] / 1,00 / 1,11 |
| TraceRCA | 0,39 [0,33–0,47] / 0,51 / 6,89 | 0,59 [0,35–0,82] / 0,65 / 3,53 | 0,07 [0,03–0,12] / 0,14 / 14,92 |
| MicroRank | 0,23 [0,17–0,29] / 0,37 / 7,04 | 0,00 / 0,00 / 10,53 | 0,15 [0,10–0,21] / 0,33 / 9,63 |

Ganho emparelhado M − K no RCAEval: +0,27 [+0,22; +0,33]. Melhora 79 casos, piora 3.

## RCAEval por sistema e suite, A@1 (M / K)

| Grupo | M (regra) | K única | Ganho [IC95] |
|---|---|---|---|
| Online Boutique (90) | 0,20 [0,13–0,28] | 0,01 | +0,19 [+0,12; +0,26] |
| Train Ticket (90) | 0,80 [0,74–0,87] | 0,45 | +0,35 [+0,27; +0,44] |
| RE2, recursos e rede (120) | 0,56 | 0,23 | |
| RE3, código (60) | 0,39 | 0,23 | |

**Por tipo de falha (M):**
- cpu 0,53, mem 0,70, disk 0,53;
- delay 0,63, loss 0,50, socket 0,45;
- f1 0,37, f2 0,63, f3 0,40, f4 0,39, f5 0,00.

## Leitura
- **No RCAEval, o GambitRCA com a regra passa a ser o melhor método em A@1, A@3 e AvgR.** Os IC95 de A@1 contra o TraceRCA (0,39) sobrepõem-se ligeiramente.
- **No TraceRCA retido, o A@1 é igual ao da K** (nenhum caso muda); a AvgR piora ligeiramente, de 3,29 para 3,62.
- **No ShapleyIQ, por regra, nada muda.**
- **O Online Boutique continua o ponto fraco (0,20).**

Ficheiros: results/M_depth/M_rcaeval_test_*.csv, M_evaluation_*.csv. Scripts: src/gambitrca/rcaeval_m_test.py e m_depth.py.
