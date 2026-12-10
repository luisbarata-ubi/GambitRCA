# Etapa O: tempos de execução

**Medição:**
- 3 repetições (13h34 de 2026-12-10), um processo de cada vez, sem paralelismo; todos os métodos em Python de uma só thread.
- **Máquina:** Mac mini (Mac16,10), Apple M4 (4 núcleos de desempenho + 6 de eficiência), 24 GB, macOS 26.6.2, ligado à corrente e impedido de adormecer (caffeinate).
- **Software:** Python 3.9.6, numpy 2.0.2, pandas 2.3.3. No venv do TraceRCA: scikit-learn 1.6.1, mlxtend 0.23.4.
- **Código:** ShapleyIQ e MicroRank em lonyle/ShapleyIQ@8d964f6; TraceRCA em NetManAIOps/TraceRCA@b9087c7.
- **Scripts:** src/gambitrca/o_run_all.sh (medição), o_report.py (tabelas e figura).

**Definições:**
- **Diagnóstico por caso:** só o algoritmo, depois de os dados do caso estarem em memória.
- **Valores reportados:** mediana e p95 sobre os casos, na mediana das 3 repetições. O total é a mediana [mín.–máx.] das 3 repetições.
- **Memória:** pico do processo (/usr/bin/time -l). No dataset TraceRCA é dominada pela leitura do CSV de 10 GB, partilhada por métodos que correm no mesmo processo.
- **GambitRCA nos datasets TraceRCA e ShapleyIQ:** as séries já agregadas são calculadas uma vez por série; o tempo por caso é o custo por janela × as janelas do caso, mais a pontuação do caso.

## Entradas de que cada método precisa

| Método | Entrada |
|---|---|
| GambitRCA | Por serviço e por tick: nº de chamadas com latência > τ e latência máxima. Grafo de chamadas entre serviços, para a penalização γ. Na regra M, também a latência própria (filhos do span) e a profundidade. |
| ShapleyIQ | Traces completas com árvore de spans (spanId, parentSpanId, início, duração). |
| MicroRank | Traces completas do incidente e traces normais com a mesma operação de entrada, mais estatísticas de duração da operação de entrada. |
| TraceRCA | Invocações (chamador → chamado, latência, estado) agrupadas por trace, mais a história normal das mesmas invocações. |

## Diagnóstico
| Dataset | Método | Mediana/caso | p95/caso | Total [mín–máx] | Casos/s | × GambitRCA K | Memória (processo) |
|---|---|---|---|---|---|---|---|
| TraceRCA (17) | GambitRCA K | 41 µs | 56 µs | 695 µs [646 µs–749 µs] | 24,459.6 | 1× | 2.1 GB |
| TraceRCA (17) | GambitRCA M | 48 µs | 58 µs | 766 µs [740 µs–824 µs] | 22,191.9 | 1× | 2.1 GB |
| TraceRCA (17) | ShapleyIQ | 1.24 s | 2.23 s | 22.84 s [22.59 s–23.07 s] | 0.7 | 32,861× | 10.7 GB |
| TraceRCA (17) | TraceRCA | 783.3 ms | 1.12 s | 13.48 s [13.04 s–13.59 s] | 1.3 | 19,397× | 10.6 GB |
| TraceRCA (17) | MicroRank | 8.02 s | 9.17 s | 124 s [121 s–126 s] | 0.1 | 178,947× | 10.7 GB |
| ShapleyIQ (148) | GambitRCA K | 218 µs | 362 µs | 34.4 ms [33.6 ms–37.3 ms] | 4,300.2 | 1× | 2.1 GB |
| ShapleyIQ (148) | GambitRCA M | 216 µs | 358 µs | 34.0 ms [33.6 ms–35.4 ms] | 4,353.5 | 1× | 2.1 GB |
| ShapleyIQ (148) | ShapleyIQ | 6.9 ms | 36.6 ms | 1.47 s [1.44 s–1.49 s] | 100.9 | 43× | 0.8 GB |
| ShapleyIQ (148) | TraceRCA | 38.4 ms | 103.7 ms | 6.81 s [6.50 s–6.85 s] | 21.7 | 198× | 0.4 GB |
| ShapleyIQ (148) | MicroRank | 4.0 ms | 17.3 ms | 799.4 ms [781.7 ms–828.8 ms] | 185.1 | 23× | 0.8 GB |
| RCAEval (180) | GambitRCA K | 857 µs | 1.0 ms | 158.1 ms [152.5 ms–167.0 ms] | 1,138.7 | 1× | 2.1 GB |
| RCAEval (180) | GambitRCA M | 857 µs | 996 µs | 156.2 ms [150.5 ms–164.9 ms] | 1,152.1 | 1× | 2.1 GB |
| RCAEval (180) | ShapleyIQ | 658.9 ms | 84.54 s | 3053 s [3040 s–3057 s] | 0.1 | 19,313× | 2.8 GB |
| RCAEval (180) | TraceRCA | 401.3 ms | 4.43 s | 212 s [210 s–213 s] | 0.9 | 1,340× | 8.4 GB |
| RCAEval (180) | MicroRank | 2.00 s | 2.60 s | 337 s [330 s–340 s] | 0.5 | 2,131× | 2.8 GB |

O ShapleyIQ no RCAEval tem uma cauda longa:
- média 17 s por caso e máximo 170 s (traces grandes, até 2000 por caso);
- mediana 0,66 s.

## De ponta a ponta no RCAEval: dos spans do caso ao diagnóstico

Juntando a preparação do GambitRCA (agregar ~395 mil spans por caso em contagens e máximos por serviço), por caso, em mediana:

| | Preparação/caso | Diagnóstico/caso | Total 180 casos |
|---|---|---|---|
| GambitRCA K | 0,10 s | 0,9 ms | ≈ 21 s |
| GambitRCA M (com latência própria e profundidade) | 0,35 s | 0,9 ms | ≈ 86 s |
| ShapleyIQ (só o algoritmo) | — | 0,66 s (média 17 s) | 3053 s |
| TraceRCA (só o algoritmo) | — | 0,40 s | 212 s |
| MicroRank (só o algoritmo) | — | 2,0 s | 337 s |

Mesmo contando a preparação, o GambitRCA K é cerca de 150× mais rápido do que o ShapleyIQ, e o M cerca de 35×. Nos outros métodos a conversão dos spans para traces não está incluída.

## Escalabilidade (dados sintéticos, mediana de 3)

Figura: scaling_loglog.pdf / .png.

- **Diagnóstico:** cresce linearmente com W·n. O declive log-log é 0,995 (estático) e 0,997 (delta).
  - 10 serviços × 100 janelas: 2 ms.
  - 1000 serviços × 10 000 janelas (10⁷ células): 20 s.
- **Preparação** (agregar M spans): 1,7 ms para 10⁴, 27 ms para 10⁶ e 0,21 s para 10⁷.
  - O declive global é 0,71, porque há um custo fixo nos tamanhos pequenos.
  - Entre 10⁶ e 10⁷ é praticamente linear (×7,7).
- Confirma O(M + W·n).

## Ficheiros
- runtime_table.tex (booktabs), runtime_table.md e runtime_table.csv
- runtime_reps.csv
- scaling/
- scaling_loglog.pdf
