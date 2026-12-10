# Etapa L — Teste final no RCAEval (conjunto novo e intacto)

- **Protocolo pré-registado:** src/gambitrca/frozen/PROTOCOL_L_RCAEval.md, commit 0f56b61, fixado antes de qualquer resultado.
- **Dados:** Hugging Face phamquiluan/RCAEval, revisão 8b6c06a (licença MIT). Descarreguei só os ficheiros de dados para ~/GambitRCA-dados/RCAEval (2,6 GB, 482 ficheiros).
- **pyarrow** num venv à parte, third_party/.venv-rcaeval.
- **Casos:** 240 com traces.
  - Calibração: RE2 _1, 60 casos, usada só para escolher o tick do GambitRCA. Escolhido 1 min: A@1 0,28 contra 0,22 com 1 s.
  - Teste: 180 casos, os resultados abaixo.
- **GambitRCA:** configuração K única congelada (FROZEN_CONFIG_K.json).
- **Outros métodos:** código oficial, mesma entrada, sem afinação.

## Resultado principal (180 casos de teste)

| Método | A@1 [IC95] | A@3 [IC95] | AvgR [IC95] | Avg@5 |
|---|---|---|---|---|
| GambitRCA (K única) | 0,23 [0,18–0,29] | **0,59 [0,52–0,65]** | **3,32 [3,01–3,61]** | **0,58** |
| ShapleyIQ | 0,19 [0,14–0,26] | 0,56 [0,49–0,63] | 3,56 [3,24–3,90] | 0,54 |
| TraceRCA | **0,39 [0,33–0,47]** | 0,51 [0,44–0,59] | 6,89 [5,74–8,07] | 0,48 |
| MicroRank | 0,23 [0,17–0,29] | 0,37 [0,31–0,44] | 7,04 [6,25–7,82] | 0,41 |

- O TraceRCA não encontrou traces anómalos em 52 dos 180 casos; contam como falha.
- Os outros métodos correram em todos os casos.

## Quebras (A@1)

| Grupo | GambitRCA | ShapleyIQ | TraceRCA | MicroRank |
|---|---|---|---|---|
| Train Ticket (90) | 0,45 | 0,38 | 0,50 | 0,30 |
| Online Boutique (90) | 0,01 | 0,01 | 0,29 | 0,16 |
| RE2, falhas de recursos e rede (120) | 0,23 | 0,17 | 0,58 | 0,21 |
| RE3, falhas de código (60) | 0,23 | 0,25 | 0,02 | 0,27 |
| cpu / mem / disk | 0,20 / 0,22 / 0,10 | 0,10 / 0,10 / 0,10 | 0,65 / 0,70 / 0,50 | 0,20 / 0,20 / 0,15 |
| delay / loss / socket | 0,32 / 0,32 / 0,23 | 0,45 / 0,15 / 0,10 | 0,60 / 0,60 / 0,45 | 0,25 / 0,20 / 0,25 |
| f1 / f2 / f3 / f4 / f5 | 0,23 / 0,35 / 0,22 / 0,25 / 0,00 | 0,25 / 0,40 / 0,25 / 0,25 / 0,00 | 0,06 / 0 / 0 / 0 / 0 | 0,25 / 0,40 / 0,25 / 0,33 / 0,00 |

## Leitura
- **Nenhum método é bom no RCAEval com traces.** O melhor A@1 é 0,39 (TraceRCA).
- **O GambitRCA é o melhor em A@3, AvgR e Avg@5** (0,59 / 3,32 / 0,58): costuma pôr a raiz entre os 3 primeiros.
- **Falha no 1.º lugar no Online Boutique (0,01).**
  - Diagnóstico feito só nos 30 casos OB de calibração: o frontendservice fica sempre em 1.º.
  - É o ponto de entrada; tem 10 a 100 vezes mais chamadas lentas do que a raiz, porque a sua latência inclui a dos filhos.
  - Em falhas de recursos (cpu, disk) a raiz quase não aumenta as suas chamadas lentas (por exemplo checkoutservice cpu: 1251 → 1355).
  - A configuração congelada usa contagem acumulada sem subtrair a referência pré-injeção. A penalização do chamador (γ=1) não basta, porque os filhos do frontend têm scores muito menores.
- **O TraceRCA ganha nas falhas de recursos e rede do RE2 (0,58).** Compara cada invocação com a história normal anterior à injeção. Falha quase sempre nas falhas de código do RE3 (0,02).
- **No Train Ticket o GambitRCA fica a par do TraceRCA** (0,45 contra 0,50) e acima do ShapleyIQ (0,38) e do MicroRank (0,30).

## O que isto implica
O teste confirma a limitação vista na Etapa K. A versão estática ou acumulada, sem referência normal, favorece os serviços de entrada quando a falha não aumenta muito a latência própria da raiz.

Uma variante com referência pré-incidente e latência exclusiva (como a escolhida para o TraceRCA na Etapa K) deve corrigir o OB. Mas:
- os 180 casos de teste já foram usados;
- qualquer nova versão deve ser escolhida só nos 60 casos de calibração e reportada como análise posterior, não como teste final.

## Custos
| Método | Tempo (180 casos) | Memória |
|---|---|---|
| GambitRCA (calibração, 60 casos × 2 ticks) | 36 s | 1,7 GB |
| TraceRCA | 277 s | 8,9 GB |
| ShapleyIQ + MicroRank (até 2000 traces por caso) | 58 min | 3,1 GB |

## Ficheiros
- **Resultados:** results/L_rcaeval: test_summary.csv, test_all_cases.csv e os resumos de cada método.
- **Scripts:** src/gambitrca/rcaeval_*.py.
