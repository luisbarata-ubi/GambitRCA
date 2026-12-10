# Etapa G — GambitRCA como detetor, sem ADMXGB (commit 816ded1)

## Configuração
- Código: src/gambitrca/self_detection.py. A definição completa está no docstring e em run_meta.json.
- Seleção = todas as chamadas; τ=50; construção product; α=0,5.
- Referência de P/RobustZ: mediana/MAD de todas as janelas anteriores em H_ref, sem detetor externo. H_ref = 120/60 min no TraceRCA e 30/5 s no ShapleyIQ.
- Pontuação de deteção por janela:
  - Δ: max_i max(Δ_i, 0).
  - P: max_i [α·Δ⁺_i/(MAD_i+ε) + (1−α)·L_i]. Não uso max R_P porque, com a normalização unit, vale sempre 1.
  - RobustZ: max_i L_i.
  - Estático normalizado: z robusto do total Σa_i; a ordenação usa o a_i bruto.
  - Uma janela sem pontuação (abstenção) não gera alarme.
- Rótulos usados só para avaliar: uma janela é positiva se intersetar uma injeção. As positivas seguem a divisão da Etapa C. As negativas são divididas em blocos de 1 h alternados entre calibração e avaliação. No ShapleyIQ, as negativas são os segundos dos traces sem cenário.
- Limiar: F1 máximo nas janelas de calibração.
- Ponta a ponta nos casos de avaliação: há acerto se uma janela do caso passar o limiar e a raiz estiver no top-k na primeira janela que passa. Caso contrário, A@k=0 e a posição é n+1. IC95 por bootstrap sobre casos (1000 reamostragens).
- Falsos alarmes por hora = alarmes nas janelas negativas de avaliação / horas observadas nessas janelas.

## TraceRCA (17 casos de avaliação; avaliação com 51/741 janelas pos/neg a 2 min e 30/289 a 5 min)

| Janela | Método | ROC-AUC | AP | Precisão | Recall | Falsos alarmes/h | Casos detetados | A@1 [IC95] | A@3 | AvgR |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 min | Δ | 0,79 | 0,33 | 0,30 | 0,37 | 1,78 | 0,65 | 0,47 [0,24–0,71] | 0,53 | 6,59 |
| 2 min | P | 0,73 | 0,20 | 0,24 | 0,55 | 3,56 | 0,65 | 0,47 [0,23–0,71] | 0,53 | 6,88 |
| 2 min | RobustZ | 0,75 | 0,21 | 0,24 | 0,51 | 3,32 | 0,59 | 0,41 [0,18–0,65] | 0,53 | 7,06 |
| 2 min | Estático normalizado | 0,68 | 0,20 | 0,23 | 0,25 | 1,78 | 0,35 | 0,29 [0,06–0,53] | 0,35 | 9,47 |
| 5 min | Δ | 0,89 | 0,49 | 0,38 | 0,73 | 1,49 | 0,94 | 0,65 [0,41–0,88] | 0,71 | 3,71 |
| 5 min | P | 0,75 | 0,26 | 0,33 | 0,57 | 1,45 | 0,65 | 0,47 [0,24–0,71] | 0,53 | 6,71 |
| 5 min | RobustZ | 0,76 | 0,26 | 0,37 | 0,53 | 1,12 | 0,59 | 0,41 [0,18–0,65] | 0,53 | 7,03 |
| 5 min | Estático normalizado | 0,69 | 0,25 | 0,24 | 0,40 | 1,54 | 0,41 | 0,29 [0,06–0,53] | 0,41 | 8,82 |

## ShapleyIQ (148 cenários de avaliação)

| Janela | Método | ROC-AUC | AP | Casos detetados | A@1 [IC95] | A@3 | AvgR |
|---|---|---|---|---|---|---|---|
| 1 s | Δ | 0,71 | 0,92 | 1,00 | 0,22 [0,16–0,29] | 0,36 | 10,80 |
| 1 s | P | 0,80 | 0,94 | 0,99 | 0,31 [0,25–0,37] | 0,57 | 5,39 |
| 1 s | RobustZ | 0,80 | 0,94 | 0,99 | 0,30 [0,24–0,36] | 0,52 | 5,86 |
| 1 s | Estático normalizado | 0,82 | 0,94 | 0,99 | 0,41 [0,34–0,48] | 0,68 | 4,20 |
| 5 s | Δ | 0,52 | 0,77 | 0,99 | 0,39 [0,32–0,47] | 0,61 | 6,87 |
| 5 s | P | 0,48 | 0,73 | 0,99 | 0,40 [0,33–0,48] | 0,66 | 4,45 |
| 5 s | RobustZ | 0,48 | 0,73 | 0,99 | 0,40 [0,33–0,49] | 0,66 | 4,45 |
| 5 s | Estático normalizado | 0,52 | 0,75 | 0,99 | 0,57 [0,50–0,65] | 0,90 | 2,10 |
| 60 s | Δ | 0,49 | 0,76 | 0,61 | 0,22 | 0,30 | 12,57 |
| 60 s | P, RobustZ, Estático | — | — | 0,00 | 0,00 | 0,00 | 18,00 | 

Notas sobre o ShapleyIQ:
- A 60 s, P, RobustZ e o estático normalizado abstêm-se sempre, por falta de referência.
- A 5 s a AUC fica perto de 0,5. O limiar de F1 máximo dispara em quase todas as janelas com pontuação, porque há 5 463 positivas contra 1 111 negativas a 1 s.
- Os falsos alarmes por hora são 891–1 954 a 1 s e 1 128 a 5 s. Não têm significado operacional: as negativas são segundos isolados de traces dispersos ao longo de 20 dias.

## Leitura
- **TraceRCA:** a autodeteção por Δ a 5 min funciona como detetor fraco a moderado (AUC 0,89, AP 0,49, 1,5 falsos alarmes/h, precisão 0,38). Deteta 16 dos 17 casos e localiza com A@1 de 0,65 [0,41–0,88], o mesmo nível que Δ teve com o ADMXGB-trace na Etapa C (0,65). P, RobustZ e o estático normalizado detetam pior.
- **ShapleyIQ:** o dataset não permite avaliar a deteção sem detetor externo. Os cenários são isolados, com cerca de 36 s, sem período normal adjacente, e as negativas são segundos dispersos. O que se mede é essencialmente localização, e nesse caso o estático normalizado é o melhor (A@1 0,57 a 5 s).
- **Comparabilidade:** nesta etapa a métrica ponta a ponta usa a primeira janela em alarme, enquanto as etapas A–E usam a média sobre todas as janelas do incidente. Os números não são diretamente comparáveis.

## Custos
- TraceRCA: 1,3 s e 139 MB. ShapleyIQ: 2,0 s e 196 MB.
