# Etapa F — GambitRCA vs ShapleyIQ, TraceRCA e MicroRank nos dois datasets

## Protocolo comum
- Casos retidos: TraceRCA 17 de 33 (divisão da Etapa C) e ShapleyIQ 148 (divisão da Etapa B).
- Sem ADMXGB e sem rótulos nas entradas. Todos os métodos recebem o mesmo incidente ou cenário (localização dado o incidente).
- Candidatos: 13 serviços no TraceRCA e 17 no ShapleyIQ. O score de um serviço é o máximo sobre as suas operações.
- A@k é o valor esperado com empates; para causas múltiplas faz-se a média por causa. Um método que não corre num caso conta como falha (posição n+1).
- IC95 por bootstrap sobre casos (1000 reamostragens).

## Código
- **ShapleyIQ e MicroRank:** implementações do repositório oficial do ShapleyIQ, github.com/lonyle/ShapleyIQ @ 8d964f6. A cópia de trabalho está no OneDrive e copiei só os .py para third_party/ShapleyIQ.
  - Não alterei o código dos métodos.
  - Os shims de yaml e requests (src/gambitrca/shims) existem só para os imports; esses pacotes não são usados.
  - Parâmetros iguais aos de experiment_jaeger.get_evaluator: ShapleyIQ com strategy='ave_by_prob' e MicroRank com n_sigma=1.
- **TraceRCA (método):** código oficial github.com/NetManAIOps/TraceRCA @ b9087c7, clonado com autorização do Luís (2026-12-09) como submódulo em third_party/TraceRCA.
  - Corre num venv separado (third_party/.venv-tracerca; versões em third_party/.venv-tracerca-freeze.txt). O venv principal não foi alterado.
  - Uso as funções dos autores sem as alterar: stderr_criteria (seleção de atributos, FISHER=3), anomaly_detection_3sigma (SIGMA=1) e a classe TraceRCA (SUPPORT=0,1, K=100). São os valores por omissão do Makefile.
  - Adaptador: src/gambitrca/baselines_tracerca_method.py.

## Adaptações
- **ShapleyIQ (dataset)**
  - A entrada é o conjunto de traces do ficheiro do cenário, exatamente como os autores o recolheram.
  - **Atenção:** os autores recolheram estes traces filtrando no Jaeger pelo serviço injetado e pela duração mínima (data_collector.collect com service=serviço injetado e minDuration=atraso). A entrada de todos os métodos já vem, por isso, condicionada ao serviço injetado.
- **MicroRank (dataset ShapleyIQ)**
  - Precisa de traces normais e anómalos da mesma operação raiz. Uso a raiz mais frequente do cenário.
  - A referência normal são os traces sem cenário com essa raiz (o mesmo pressuposto da Etapa B).
  - Correu em 85 dos 148 cenários. Nos outros: 34 não tinham traces normais com essa raiz e 29 ficaram com uma das classes vazia.
- **Dataset TraceRCA (sem span_id nem operações)**
  - Cada chamada passa a um pseudo-span (serviço = operação = target).
  - O pai é reconstruído como na melhoria 5 da Etapa I. As chamadas sem pai ficam ligadas à raiz do trace.
  - A duração mínima é 1 µs, porque há latências de 0 ms que fazem o ShapleyValueRCA dividir por zero.
  - Referência do MicroRank: traces da hora anterior ao incidente, até 5 min antes do início. Correu em 12 de 17 casos; nos outros 5 uma das classes ficou vazia.
- **TraceRCA (método)**
  - As invocações são (source, target) com os atributos latency (ms) e http_status (classe). No TraceRCA o http_status vem de succ; no ShapleyIQ vem de http.status_code.
  - História normal: no dataset TraceRCA são as mesmas janelas do MicroRank; no ShapleyIQ é o pool de traces sem cenário.
  - Não apliquei inject_noise, que pertence à experiência de ruído dos autores.
  - Sem traces anómalos ou sem padrões frequentes, o caso conta como falha.
  - Correu em 16 de 17 casos no TraceRCA e em 33 de 148 no ShapleyIQ. Nos outros 115 nenhuma invocação passou a seleção de atributos, porque os traces normais do pool são tão lentos como os do cenário (o mesmo problema da Etapa H).
- **GambitRCA**
  - Contagem: a_i = nº de chamadas com latência > 50 ms no incidente, um ranking por caso, com a mesma entrada dos outros métodos.
  - Base Δ: product, τ=50, janela de 5 ticks.
  - Final: configuração congelada da Etapa I.
  - Base e final usam a média das janelas do incidente. No ShapleyIQ correm sobre a série semi-sintética, porque precisam de histórico.

## Resultados (A@1 / A@3 / AvgR [IC95])

| Método | TraceRCA (17) A@1 | A@3 | AvgR | ShapleyIQ (148) A@1 | A@3 | AvgR |
|---|---|---|---|---|---|---|
| ShapleyIQ | 0,71 [0,47–0,94] | 0,76 [0,59–0,94] | 2,71 [1,29–4,12] | 0,91 [0,88–0,94] | 1,00 [1,00–1,00] | 1,11 [1,06–1,16] |
| MicroRank | 0,00 [0,00–0,00] | 0,00 | 10,53 [9,23–11,94] | 0,15 [0,10–0,21] | 0,33 [0,26–0,41] | 9,63 [8,40–10,86] |
| TraceRCA | 0,59 [0,35–0,82] | 0,65 [0,41–0,88] | 3,53 [1,82–5,47] | 0,07 [0,03–0,12] | 0,14 [0,09–0,20] | 14,92 [13,88–15,79] |
| GambitRCA base Δ | 0,62 [0,41–0,82] | 0,76 [0,59–0,94] | 3,15 [1,59–4,85] | 0,34 [0,31–0,37]* | 0,54 [0,51–0,56] | 7,90 [7,64–8,22] |
| GambitRCA congelado (Etapa I) | 0,65 [0,44–0,85] | 0,79 [0,62–0,94] | 3,21 [1,74–4,88] | 0,78 [0,74–0,83]* | 0,94 [0,91–0,96] | 1,94 [1,63–2,31] |
| GambitRCA contagem | 0,53 [0,29–0,77] | 0,71 [0,47–0,94] | 3,00 [1,82–4,24] | 0,60 [0,52–0,67] | 0,95 [0,92–0,98] | 1,65 [1,52–1,80] |

\* Série semi-sintética, com 120 s de tráfego normal antes do cenário.

## Notas
- **MicroRank no TraceRCA:** nos 12 casos em que correu, nunca coloca a raiz no top-3.
  - Os traces do TraceRCA têm todos praticamente a mesma estrutura (cerca de 58 chamadas e os mesmos serviços), por isso o espectro de cobertura (Ochiai) não distingue serviços.
  - Com a adaptação a pseudo-spans ao nível do serviço, não tem sinal.
- **ShapleyIQ no seu dataset (0,91):** reproduz o valor do artigo do ShapleyIQ. Mas a entrada já está filtrada pelo serviço injetado, porque todos os traces passam pela raiz.
- **No TraceRCA:** ShapleyIQ, GambitRCA base e GambitRCA congelado não são estatisticamente distinguíveis, com 17 casos e IC de cerca de ±0,2.

- **TraceRCA nos casos em que corre:** A@1 = 0,63 no TraceRCA (16 casos) e 0,33 no ShapleyIQ (33 casos).

## Custos
| Corrida | Tempo | Memória |
|---|---|---|
| ShapleyIQ, dataset ShapleyIQ | 1,4 s | — |
| MicroRank, dataset ShapleyIQ | 0,8 s | — |
| Corrida completa, dataset ShapleyIQ | 6,9 s | 830 MB |
| ShapleyIQ, dataset TraceRCA | 22 s | — |
| MicroRank, dataset TraceRCA | 119 s | — |
| Corrida completa, dataset TraceRCA (com a extração do CSV em cache) | 163 s | 10,9 GB |
| GambitRCA base e congelado | 3,9 s | — |
| TraceRCA, dataset ShapleyIQ (algoritmo 6,2 s) | 9,9 s | 420 MB |
| TraceRCA, dataset TraceRCA (algoritmo 12,7 s) | 60 s | 11,7 GB |
