# Etapa H — autodeteção (sem ADMXGB) no ShapleyIQ, linha temporal SEMI-SINTÉTICA (commit 158caea)

## O que é real e o que é construído
- **Medido em dados reais**
  - Os traces dos cenários, com os tempos originais, e as injeções (raiz e intervalo).
  - Os traces "normais", que são os 3 584 traces de traces/ sem cenário, de 2022-03-26 a 04-14. Os cenários são de 04-06 a 04-15.
  - Os scores e as ordenações calculados sobre esses traces.
  - O TraceRCA: é uma série temporal contínua real e foi avaliado com o mesmo código (seleção = todas as chamadas).
- **Construído (semi-sintético)**
  - Antes de cada cenário junto um bloco normal de B segundos (60, 120 ou 300).
  - O bloco usa traces normais amostrados sem reposição dentro do cenário, à taxa de traces/s do próprio cenário.
  - Cada trace começa num instante uniforme do bloco e mantém os seus tempos internos.
  - Cada cenário passa a ser uma série. São usadas 3 seeds de reamostragem (1, 2, 3).
  - Tudo o que envolve as janelas normais depende desta construção: AUC, AP, falsos alarmes, limiar e a referência de P/RobustZ/estático normalizado. Isso inclui a deteção e, indiretamente, a ponta a ponta.

## Configuração
- Avaliador src/gambitrca/self_detection.py, o mesmo da Etapa G, agora com atraso, falsos alarmes e média das janelas do incidente.
- Seleção = todas as chamadas; τ=50; product; α=0,5.
- H_ref = 60 s, mínimo 20 s, fixados à partida. Sem detetor externo, a referência usa todas as janelas anteriores.
- Janelas de 1, 2, 5 e 10 s.
- Limiar = F1 máximo nas janelas dos 143 cenários de calibração (positivas e o respetivo bloco normal). Resultados nos 148 cenários de avaliação.
- Métricas ponta a ponta:
  - "1.ª janela": acerto se houver alarme e a raiz estiver no top-k na primeira janela em alarme.
  - "média do incidente": média sobre todas as janelas do incidente, em que uma janela sem alarme conta como falha.
  - IC95 por bootstrap sobre casos (1000 reamostragens).
- Atraso = fim da primeira janela em alarme − início da injeção.

## Resultados ShapleyIQ, B=120 s, seed 1

| Janela | Método | ROC-AUC | AP | Detetados | Atraso (mediana) | Falsos alarmes/min | A@1 1.ª janela [IC95] | A@3 | AvgR | A@1 média incidente [IC95] | A@3 | AvgR |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 s | Δ | 0,49 | 0,23 | 1,00 | 1 s | 59,5 | 0,49 [0,42–0,56] | 0,90 | 2,31 | 0,23 [0,21–0,25] | 0,43 | 8,79 |
| 1 s | P | 0,59 | 0,27 | 1,00 | 1 s | 50,0 | 0,50 [0,43–0,58] | 0,92 | 1,92 | 0,30 [0,27–0,33] | 0,62 | 4,69 |
| 1 s | RobustZ | 0,60 | 0,28 | 1,00 | 1 s | 50,0 | 0,51 | 0,91 | 2,08 | 0,33 | 0,63 | 4,65 |
| 1 s | Estático normalizado | 0,59 | 0,26 | 1,00 | 1 s | 50,0 | 0,48 | 0,92 | 1,99 | 0,35 | 0,65 | 4,50 |
| 2 s | Δ | 0,41 | 0,20 | 1,00 | 1 s | 29,5 | 0,51 | 0,87 | 2,76 | 0,29 | 0,48 | 8,61 |
| 2 s | P | 0,53 | 0,24 | 1,00 | 1 s | 25,0 | 0,51 | 0,94 | 1,90 | 0,43 | 0,78 | 3,25 |
| 2 s | RobustZ | 0,55 | 0,26 | 1,00 | 1 s | 25,0 | 0,52 | 0,91 | 1,93 | 0,46 | 0,79 | 3,20 |
| 2 s | Estático normalizado | 0,58 | 0,25 | 1,00 | 1 s | 25,0 | 0,51 | 0,91 | 1,88 | 0,48 | 0,82 | 2,94 |
| 5 s | Δ | 0,35 | 0,19 | 0,99 | 3 s | 11,5 | 0,55 [0,48–0,63] | 0,85 | 2,77 | 0,34 [0,31–0,37] | 0,54 | 7,90 |
| 5 s | P | 0,46 | 0,22 | 0,99 | 3 s | 9,9 | 0,56 [0,49–0,65] | 0,91 | 2,06 | 0,53 [0,48–0,57] | 0,86 | 2,45 |
| 5 s | RobustZ | 0,48 | 0,24 | 0,99 | 3 s | 9,9 | 0,54 | 0,85 | 2,44 | 0,56 | 0,88 | 2,42 |
| 5 s | Estático normalizado | 0,55 | 0,25 | 0,99 | 3 s | 9,9 | 0,50 | 0,83 | 2,30 | 0,56 [0,50–0,62] | 0,90 | 2,10 |
| 10 s | Δ | 0,40 | 0,21 | 0,99 | 6 s | 5,5 | 0,53 | 0,79 | 3,07 | 0,42 | 0,64 | 6,25 |
| 10 s | P | 0,48 | 0,24 | 0,99 | 6 s | 4,9 | 0,48 | 0,82 | 2,55 | 0,55 | 0,87 | 2,32 |
| 10 s | RobustZ | 0,49 | 0,26 | 0,99 | 6 s | 4,9 | 0,47 | 0,79 | 2,78 | 0,57 | 0,87 | 2,33 |
| 10 s | Estático normalizado | 0,53 | 0,24 | 0,99 | 6 s | 4,8 | 0,45 | 0,75 | 2,58 | 0,55 | 0,89 | 2,12 |

**A deteção falha.**
- A AUC fica entre 0,35 e 0,60, ou seja, ao nível do acaso ou abaixo.
- O limiar de F1 máximo dispara em todas as janelas com pontuação, incluindo as do bloco normal: um alarme por janela, por exemplo 50–60/min a 1 s. Por isso "detetados ≈ 1,00" e "atraso ≈ 1 janela" são artefactos desse limiar, não deteção.
- **Causa medida.** Por segundo, o tráfego "normal" de traces/ tem latências iguais ou superiores às dos cenários. Total por segundo: latência máxima mediana de 1 001 ms no bloco normal contra 830 ms nos cenários. Só na raiz a latência sobe (mediana 504 contra 397 ms; p90 2 005 contra 1 020 ms). Os traces normais vêm de outros dias e de outro estado do sistema, por isso não servem como linha de base da carga dos cenários.
- A localização ponta a ponta passa então a ser, na prática, localização com alarme em todas as janelas.

## Sensibilidade (3 seeds × B = 60, 120, 300 s; média [mín–máx] sobre as seeds)
- **AUC a 5 s:**

  | Método | B=60 | B=120 | B=300 |
  |---|---|---|---|
  | Δ | 0,38 | 0,35 | 0,33 |
  | P | 0,58 | 0,47 | 0,40 |
  | RobustZ | 0,59 | 0,49 | 0,42 |
  | Estático normalizado | 0,67 | 0,56 | 0,50 |

  A AUC cai com B. A variação entre seeds é ≤ 0,02.
- **A@1 na 1.ª janela:** 0,44–0,56 em todas as combinações; a variação entre seeds é ≤ 0,09.
- **A@1 na média do incidente:** praticamente independente de B e da seed. A 5 s: Δ 0,34; P 0,52–0,53; RobustZ 0,55–0,56; estático 0,56. A 10 s: Δ 0,42–0,43; P 0,56; RobustZ 0,57–0,58; estático 0,55.
- **Falsos alarmes:** iguais a uma janela em alarme por janela normal em todas as combinações (≈ 3 600/h a 1 s; 460–707/h a 5 s).

## Lado a lado com o TraceRCA (mesmo avaliador, seleção = todas as chamadas, sem ADMXGB)

| | TraceRCA, 5 min (real) | ShapleyIQ, 5 s (semi-sintético, B=120, seed 1) |
|---|---|---|
| Casos de avaliação | 17 | 148 |
| **Δ** | | |
| ROC-AUC / AP | 0,89 / 0,49 | 0,35 / 0,19 |
| Precisão / recall (janelas) | 0,38 / 0,73 | 0,25 / 1,00 |
| Falsos alarmes | 1,5/h (0,025/min) | 11,5/min |
| Casos detetados / atraso mediano | 0,94 / 180 s | 0,99* / 3 s* |
| A@1 1.ª janela [IC95] | 0,65 [0,41–0,88] | 0,55 [0,48–0,63] |
| A@3 / AvgR 1.ª janela | 0,71 / 3,71 | 0,85 / 2,77 |
| A@1 média incidente [IC95] | 0,53 [0,32–0,74] | 0,34 [0,31–0,37] |
| **P** | | |
| AUC | 0,75 | 0,46 |
| Detetados | 0,65 | 0,99* |
| A@1 1.ª janela | 0,47 | 0,56 |
| A@1 média incidente | 0,44 | 0,53 |
| **RobustZ** | | |
| AUC | 0,76 | 0,48 |
| Detetados | 0,59 | 0,99* |
| A@1 1.ª janela | 0,41 | 0,54 |
| A@1 média incidente | 0,41 | 0,56 |
| **Estático normalizado** | | |
| AUC | 0,69 | 0,55 |
| Detetados | 0,41 | 0,99* |
| A@1 1.ª janela | 0,29 | 0,50 |
| A@1 média incidente | 0,29 | 0,56 |

\* Artefacto do limiar, que dispara em todas as janelas (ver acima).

No TraceRCA, a 2 min: Δ tem AUC 0,79 e A@1 de 0,47 na 1.ª janela e de 0,25 na média do incidente. O atraso mediano é de 120–180 s, ou seja, 1–3 janelas.

## Leitura
- **TraceRCA (medição real):** a autodeteção funciona com Δ a 5 min. P, RobustZ e o estático normalizado detetam pior.
- **ShapleyIQ:** com esta construção, nenhum método deteta (AUC ≤ 0,6), porque os traces normais disponíveis são, por segundo, tão ou mais lentos do que os dos cenários. Isto depende da construção semi-sintética e não é uma propriedade do método nem do sistema em condições comparáveis. A localização, com alarme em tudo, dá A@1 de 0,5–0,56 na 1.ª janela e até 0,57 na média do incidente. Aqui Δ é o pior método na média do incidente e P/RobustZ/estático são equivalentes.

## Custos
- Construção semi-sintética: cerca de 2 s por variante.
- Avaliação: cerca de 30 s e até 360 MB por variante (291 séries × 4 janelas).
- Etapa completa (9 variantes + TraceRCA): 3 min 19 s.
