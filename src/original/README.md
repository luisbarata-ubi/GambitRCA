# Comparação temporal GambitRCA

Este pacote avalia GambitRCA-Delta (delta ASSINADO), GambitRCA-P,
change-positive e level-only a partir dos mesmos valores de Shapley.
Não calcula Shapley a partir de traces: é necessário reutilizar o cálculo
original, para não confundir uma alteração do jogo com a extensão temporal.
Os scripts game-gambit1.py e game-gambit2.py disponíveis são exemplos de Nash
com dados simulados, não uma implementação desse cálculo.

## Executar no Mac

```bash
python3 -m pip install -r requirements.txt
python3 evaluate_gambitrca.py --input "$HOME/GambitRCA-dados/art3_rca_all_datase.csv" --inspect
```

O nome/caminho acima é o texto fornecido pelo utilizador. Confirmar se
“Código” é uma pasta ou faz parte do nome do ficheiro. Se for uma pasta,
usar .../Código/art3_rca_all_datase.csv.

Após confirmar o esquema e exportar as atribuições:

```bash
python3 evaluate_gambitrca.py --input shapley_windows.csv --output resultados --frequency 5min --alpha 0.5 --horizon 20 --min-normal 10
```

Para CSV separado por ponto e vírgula: acrescentar `--sep ';'`.
Para renomear colunas, criar mapping.json com, por exemplo,
{"nome_original_servico": "service", "nome_original_shapley": "phi"}
e acrescentar `--rename mapping.json`. Não inventar correspondências.

## Contrato de entrada

Uma linha por serviço/janela, em TODAS as janelas, incluindo normais.

| Coluna | Conteúdo |
|---|---|
| series | sequência temporal independente, dataset/execução; reinicia estado |
| window | índice inteiro consecutivo OU timestamp, espaçamento --frequency |
| service | identificador do microserviço |
| phi | Shapley calculado pela implementação original |
| detected | 0/1, decisão do detector upstream, disponível nesse instante |
| incident | ID verdadeiro do incidente; vazio fora de incidentes |
| root_cause | serviço verdadeiro responsável; vazio fora de incidentes |

Os metadados são iguais para todos os serviços da janela. Esta versão assume
uma única causa por incidente. Cada série deve ter o mesmo conjunto de
jogadores em todas as janelas. Contribuições realmente nulas podem ser zero;
observações ausentes não devem ser preenchidas com zero automaticamente.
Incidentes consecutivos diferentes precisam de IDs diferentes.

Sem phi: falta a etapa original de construção do jogo/atribuição.
Sem root_cause/incident: é possível obter rankings, mas não A@k supervisionado.
Sem janelas normais: não é possível calibrar uma referência saudável.
Não usar root_cause ou incident para calcular scores ou atualizar referências.

## Definições implementadas

Delta = phi(t)-phi(t-1), preservando valores negativos.
C = max(Delta,0).
B = mediana das últimas H janelas classificadas normais pelo detector.
MAD = mediana de |phi-B| nesse histórico.
L = max((phi-B)/max(MAD,scale_floor),0).
Normalização separada C e L: dividir pelo máximo entre serviços da janela;
quando todos os valores são zero, o vetor normalizado é zero.
R = alpha*C_normalizado + (1-alpha)*L_normalizado.
P = fração das últimas K janelas disponíveis em que L > threshold;
P é contexto e não entra no ranking.

O horizonte H conta observações normais elegíveis, não H janelas cronológicas.
O piso scale_floor tem a mesma unidade de phi e deve ser escolhido na
calibração. Evita divisões por zero; valores muito pequenos podem produzir
níveis muito grandes. MAD não é multiplicada por 1.4826 nesta implementação.
As configurações iniciais são exemplos, não parâmetros já validados.

A primeira janela de cada sequência de um ID de incidente é onset; as
seguintes são persistent. Isto é uma definição operacional por ground truth,
não uma confirmação de nível elevado em todas essas janelas.
Janelas sem histórico mínimo são excluídas DE TODOS os métodos para uma
comparação emparelhada. coverage torna essas exclusões visíveis.
Por defeito só se avaliam janelas de incidentes sinalizadas pelo detector.
--all-incident-windows faz uma análise diagnóstica da atribuição independente
do detector. Reportar essa opção explicitamente. Falhas do detector não devem
ser apresentadas como sucesso end-to-end; a cobertura acompanha a precisão.

Empates: A@k e AvgR esperados sob desempate aleatório uniforme. Evita favorecer
uma causa pelo seu nome quando Delta fica zero. Por isso A@k pode ser fracionário.
Causa fora dos candidatos: A@k=0 e rank=n+1 (penalização declarada).

Alpha=1 recupera change-positive, NÃO necessariamente o delta assinado.
GambitRCA-Delta aqui implementa a definição do delta no manuscrito. A equivalência
com resultados publicados exige conferir o código original, agregações,
thresholds, política de empates e tratamento de janelas.

## Saídas

- comparison.csv e comparison.tex: A@1, A@2, A@3, AvgR por método e fase,
  número total/elegível de janelas e cobertura. Persistent A@k corresponde
  ao PRR@k proposto, com o denominador elegível indicado.
- window_metrics.csv: métricas e exclusões por janela, fase e método.
- temporal_scores.csv: phi, delta, referência, MAD, L, P e score combinado.
- incident_macro.csv: média por incidente, depois média entre incidentes;
  evita que incidentes longos dominem a média global por janela.
- config.json: parâmetros, política de empates e hash SHA256 da entrada.

Não otimizar alpha/H/K/piso com os incidentes de teste. Escolher parâmetros
num conjunto cronologicamente anterior de calibração, congelar e executar no
teste. Permitir aquecimento anterior normal; reportar as exclusões. Para
intervalos de confiança, reamostrar incidentes completos, não janelas.
Esta versão não implementa significância estatística ou seleção automática.

## Verificação controlada (não resultados do dataset real)

```bash
python3 evaluate_gambitrca.py --demo synthetic.csv
python3 evaluate_gambitrca.py --input synthetic.csv --output synthetic_results
```

O cenário sintético tem 30 janelas normais e um patamar anómalo de 20 janelas.
Serve apenas para verificar que o sinal de nível permanece após o delta inicial.

Multi-root windows (updated benchmark)
------------------------------------
`root_cause` accepts a legacy service name or a JSON array of unique service names.
Preparation retains the union of injected services in each occupied window.
A@k is expected recall@k: mean per-root probability of inclusion in the top-k,
with uniform resolution of ties. AvgR is the mean expected rank of all true roots
(window-weighted in comparison.csv). Precision@k is expected hits divided by
min(k, number of candidates). Single-root A@k and AvgR retain their old definitions.
If a window has more than k roots, recall@k cannot exceed k/root_count.
Multi-root windows have phase=mixed; onset/persistent still refer to inferred
contiguous single-root windows, not verified injection boundaries. Inferred IDs
identify contiguous windows with the same root set, not individual injections;
incident_macro.csv is therefore a proxy grouping, not true incident-level accuracy.
Large windows mix normal and anomalous telemetry and can combine sequential
incidents. These scores describe recovery of the window's union of causes.
No roots or injection labels affect service scores or detector-negative references.
With insufficient normal reference windows, coverage is zero and accuracy is NaN;
resource measurements still describe method execution including eligibility checks.
Do not reduce min-normal merely to force accuracy for large windows.

Rerun all requested sizes to get a consistent metric schema. Use a new output
folder and omit --reuse-prepared to avoid mixing old and new results:
python benchmark_windows.py --input "$HOME/GambitRCA-dados/art3_rca_all_datase.csv" --output "$HOME/GambitRCA-dados/benchmarks_multiroot" --minutes 1 2 3 5 7 9 11 13 15 30 60 600 1000 1200 --repeats 3
