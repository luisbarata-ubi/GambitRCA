# Etapa F2 — Porque divergem os nossos valores dos publicados

Fontes:
- **[SIQ]** Li et al., *ShapleyIQ*, ASPLOS'23. Ficheiro "ShapleyIQ paper 3623278.3624771.pdf" no OneDrive.
- **[TR]** Li et al., *Practical Root Cause Localization… (TraceRCA)*, IWQoS'21. Ficheiro "Código/TraceRCA.pdf".
- Extraí o texto dos PDFs para results/F2_sanity/papers_txt/.

## Publicado vs nosso (top-1 / top-3)

| Método | Dataset | Publicado | Fonte | Nosso, etapa F (protocolo comum) | Nosso, protocolo dos autores |
|---|---|---|---|---|---|
| ShapleyIQ | TrainTicket (ShapleyIQ) | 0,987 / 0,996 (pedido) · 0,988 / 1,00 (global) | [SIQ] Fig. 7b e 8b, pp. 9–10 | 0,91 / 1,00 (148) | **0,98 / 1,00** nos 125 casos de causa única |
| MicroRank | TrainTicket (ShapleyIQ) | 0,158 / 0,441 (pedido) · 0,293 / 0,549 (global) | [SIQ] Fig. 7b e 8b, pp. 9–10 | 0,15 / 0,33 | **0,16 / 0,46** (aprox., ver abaixo; com a avaliação deles 0,135 / 0,43) |
| TraceRCA | Sujeito B do TraceRCA (13 serviços, 17 041 traces anómalos) | 0,88 / 1,00, MAR 1,12 | [TR] Tabela II, p. 6 | 0,59 / 0,65 (17 retidos) | **0,42–0,45 / 0,49–0,55** (33 casos) |
| TraceRCA | o mesmo, deteção perfeita (rótulos por invocação) | — | — | — | 1,00 / 1,00 |
| ShapleyIQ, MicroRank, TraceRCA no dataset do outro | — | não publicado | — | ver RELATORIO_F | — |

Confirmei que o nosso ficheiro é o sujeito B do artigo TraceRCA: tem exatamente 17 041 traces com anomaly=1, o número dado em [TR] p. 5. Mas temos 33 incidentes, e o artigo fala de 22 falhas.

## 1. ShapleyIQ: reproduz
- Nos 125 cenários de causa única obtemos A@1 = 0,984, contra 0,987–0,988 publicados.
- A diferença para o 0,91 da etapa F vem da métrica nos 23 cenários com duas causas.
  - A nossa métrica faz a média por causa, e com uma só posição no top-1 o máximo é 0,5.
  - O artigo avalia esses casos com top-|S|, ou seja top-2 (Fig. 9b, 98,6%).
- Nos dois casos A@3 = 1,00.

## 2. MicroRank: reproduz o valor por pedido
- O valor publicado é baixo: 15,8% top-1 por pedido (Fig. 7b) e 29,3% global (Fig. 8b). O nosso 0,15 está em linha com ele.
- Corri o MicroRank como o repositório do ShapleyIQ o corre (experiment_jaeger.get_evaluator → RunRCA.run_MicroRank):
  - a separação normal/anómalo usa o serviço injetado (minDuration/maxDuration no Jaeger);
  - n_sigma = 1;
  - a raiz é a do primeiro trace anómalo;
  - avaliação com operation_to_service.
- Resultado: 0,16 / 0,46 (só 0,135 / 0,43 com a avaliação literal deles).
- Não é exatamente o protocolo deles. O dataset publicado não tem os traces normais da janela (só gravaram os anómalos) nem as séries de 5 s do Prometheus. Usei como aproximação os traces normais do pool que passam no serviço injetado abaixo do atraso. Correu em 110 de 148 casos; nos restantes não havia traces normais com esse serviço.
- Não consigo reproduzir o modo global (29,3%) sem o Jaeger deles.
- O 0,00 no dataset TraceRCA (etapa F) não tem valor publicado com que comparar.

## 3. TraceRCA: o desvio vem da deteção de invocações anómalas
Variantes sobre os 33 casos (código dos autores sem alterações; ver f2_tracerca_sanity.py):

| Variante | A@1 (33) [IC95] | A@3 | Casos sem traces anómalos |
|---|---|---|---|
| Etapa F (história [−60, −5) min, FISHER=3 do Makefile) | 0,42 [0,24–0,61] | 0,49 | 4 |
| δfs = 0,1 (valor do artigo, Sec. III-B) | 0,42 [0,27–0,58] | 0,55 | 3 |
| História do artigo: último slot de 5 min + mesmo slot do dia anterior, sem janelas de falha | 0,45 [0,27–0,64] | 0,55 | 1 |
| As duas mudanças (o mais próximo do artigo) | 0,45 [0,27–0,64] | 0,55 | 1 |
| Rótulo do trace em todas as invocações | 0,00 | 0,00 | 0 |
| **Deteção perfeita (coluna anomaly por invocação)** | **1,00** | **1,00** | 0 |
| A mesma, com 80% dos traces (divisão treino/teste do artigo) | 1,00 | 1,00 | 0 |

Leitura:
- **Árvore de chamadas:** a reconstrução sem span_id não afeta o TraceRCA. O método só usa pares source→target e o conjunto de serviços de cada trace.
- **Hiperparâmetros e história normal:** mudam pouco (0,42 → 0,45).
- **Deteção:** com as invocações anómalas certas, a localização do TraceRCA acerta sempre (1,00).
  - No sujeito B, o rótulo anomaly marca exatamente as invocações cujo destino é o serviço injetado (100% dos casos). Por isso este oráculo não serve como resultado; mostra apenas que todo o desvio está na deteção.
  - A nossa deteção sem rótulos (o código dos autores, com latency e o estado OK/erro) encontra em média 350–415 traces anómalos por caso, contra 516 rotulados. Nos casos que falha, não marca as invocações do serviço certo.
- **Casos:** temos 33 incidentes e o artigo usa 22. A lista de falhas e os ficheiros normal/teste do artigo (Makefile: normal/*.pkl, test/*.pkl e root_causes/) não estão no repositório público, por isso não sei quais 22 usaram.
- **Hipótese:** o 0,88 publicado depende da preparação de dados dos autores (ficheiros por falha e história normal própria), que não foi publicada. Com o código e os dados públicos ficamos em 0,42–0,59.
- **Nota:** entre corridas o AvgR varia ligeiramente, porque a ordem de empates do TraceRCA depende do hash dos conjuntos em Python. O A@1 não muda.

## Ficheiros
- **Scripts:** src/gambitrca/f2_tracerca_sanity.py e f2_microrank_sanity.py (commits em ~/GambitRCA).
- **Resultados:** results/F2_sanity/{tracerca,microrank}/.
