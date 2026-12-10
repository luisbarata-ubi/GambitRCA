# GambitRCA-P: ensaio inicial por duração de janela

Instalação: `python -m pip install numpy pandas openpyxl`

TraceRCA (durações da tabela):

```bash
python benchmark_p.py --dataset tracerca \
 --input "$HOME/GambitRCA-dados/art3_rca_all_datase.csv" \
 --output "$HOME/GambitRCA-dados/benchmark_P_tabela" --repeats 3
```

Ensaio rápido: adicionar `--frequencies 1min 5min 15min --repeats 1` (usar apenas uma opção repeats).

ShapleyIQ, apenas com atribuições já preparadas independentemente em cada duração:

```bash
python benchmark_p.py --dataset shapleyiq \
 --prepared-template '/caminho/preparados/{frequency}/shapley.csv' \
 --output "$HOME/GambitRCA-dados/benchmark_P_shapleyiq" --repeats 3
```

O mesmo modo prepared-template funciona para TraceRCA. Cada CSV deve conter series,window,service,phi,detected,incident,root_cause, conforme README.md. As pastas usam exatamente 1s,2s,...,10s,20s,1min,10min,100min,1000min,10000min,15000min no preset ShapleyIQ. Não agregar scores finais de janelas menores; recalcular as atribuições para cada duração.

Algoritmo preservado: R=alpha*unit(max(phi_t-phi_prev,0))+(1-alpha)*unit(max((phi_t-B)/max(MAD,piso),0)). B e MAD usam apenas histórico anterior detector-negativo. unit divide pelo máximo entre candidatos. Defaults: alpha=.5,H=20,min_normal=10,K=5,threshold=3,scale_floor=1e-6. K/threshold são contexto de persistência e NÃO alteram o ranking nesta implementação. Estes são parâmetros experimentais iniciais, não a configuração final validada do artigo. H conta janelas normais e é mantido fixo em número de janelas; o tempo físico abrangido muda com a duração. Todos os parâmetros estão expostos na linha de comandos.

Preparação TraceRCA: jogo aditivo do script disponível, método de latência sum e todos os traces por defeito. Podem ser escolhidos --latency-method e --trace-selection. Não equivale necessariamente ao jogo original do artigo com produto/limiar. Preserva múltiplas causas, separa lacunas e exclui latências negativas com auditoria. O CSV bruto é lido integralmente uma vez por duração: o dataset grande requer bastante RAM; repetir benchmarks a partir de atribuições preparadas evita essas leituras. Não há otimização de preparação por chunks nesta versão.

Saídas atualizadas depois de cada duração: results_gambitrca_p.xlsx, table_gambitrca_p.csv, table_gambitrca_p.tex, resources_runs.csv e benchmark_config.json. Logs e métricas por janela em cada pasta de duração. A configuração também está registada na folha Config do Excel.

Number of windows = pares distintos (series,window) efetivamente presentes, incluindo normais. total_windows = janelas de incidentes. evaluated_windows = incidentes sinalizados pelo detector com histórico suficiente. coverage = evaluated/total. Não copiar os números da tabela histórica nem assumir que contam a mesma coisa. Grandes janelas podem ter métricas indisponíveis (NaN / --), sem reduzir o histórico para forçar avaliação. A@k é recall médio das causas em janelas multi-root; empates resolvidos por expectativa uniforme. NaN não é zero.

Recursos: cada repetição de P corre num processo independente. wall/cpu abrangem avaliação e escrita das métricas por janela, excluindo carregamento/validação inicial e exportação final Excel. CPU% usa um núcleo como 100%. RSS é o pico do processo, incluindo imports e carregamento. A preparação tem tempo total separado; não tem CPU/RSS individual neste runner. Medianas de 3 repetições; métricas de acerto vêm da primeira repetição determinística. Falhas ficam na tabela e logs; saída de processo 1 se existir alguma falha. Resultados reais devem ser produzidos no computador com os datasets; os testes locais do pacote são sintéticos.
