# Adaptador TraceRCA

O script recebido contém contribuições diretas de latência, sem termos de
interação: phi_i=a_i é Shapley exato apenas para v(S)=sum a_i. O adaptador
preserva a fórmula de avg_latency por trace/janela e as cinco agregações.
Não implementa o novo jogo com b_ij. Usar a mesma construção nos dois métodos.

Problemas identificados no script recebido:
- label provém de anomaly_injected e seleciona os traces usados nos scores;
- apenas janelas com injeção atualizam prev_shapley;
- A@k usa ranking de nível, não ranking delta;
- window_size CLI não altera window_size=5/step_size=5;
- filtro temporal aplica-se aos logs mas não às features relidas do CSV;
- última janela termina em max(timestamp), excluindo o último registo;
- nomes de saída com {window_size} não são f-strings.

Este adaptador faz janelas completas [início,fim), alinhadas ao relógio,
usa anomaly (ADMXGB) para detected e etiquetas de injeção apenas para métricas.
Calcula contribuições em todas as janelas a partir de todos os traces por
defeito (--trace-selection all). Isto altera a seleção original, permitindo
um baseline saudável informativo. --trace-selection detected oferece uma
ablação com seleção por ADMXGB; janelas normais terão contribuições nulas,
e a normalização MAD poderá ser dominada pelo piso. Nenhuma configuração
reproduz literalmente o pipeline original que usava ground truth nos scores.

Os IDs de incidentes são inferidos por sequências de janelas com a mesma
causa. É uma aproximação: pode unir injeções adjacentes ou separar uma injeção
com falhas de observação. Confirmar com o calendário de injeções antes de
usar onset/persistent no artigo. Não é calculada a fração temporal de
sobreposição: primeiras/últimas observações não são limites reais da injeção.
A previsão de janela é any(anomaly), política explícita a validar.

Executar na pasta do pacote, com o ambiente ativado:

```bash
python prepare_tracerca.py --input "/caminho/art3_rca_all_datase.csv" --frequency 1min --latency-method sum --output shapley_1min.csv
python evaluate_gambitrca.py --input shapley_1min.csv --frequency 1min --output resultados_1min
```

Repetir com 30s e 5min (alterar ambos os comandos). Os parâmetros default
são exemplos; calibrar antes do teste. Para uma análise de atribuição em todas
as janelas de injeção, acrescentar --all-incident-windows ao avaliador.
Sem essa opção, resultados são condicionados à sinalização pelo ADMXGB.
O CSV é carregado em memória; este adaptador ainda não faz leitura em chunks.
