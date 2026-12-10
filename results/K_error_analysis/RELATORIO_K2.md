# Etapa K2 — Correções congeladas, avaliadas uma vez nos retidos; preparação do RCAEval

## Parte 1: avaliação única nos retidos (segunda utilização dos casos retidos)
**Congelamento:** as configurações foram congeladas em src/gambitrca/frozen/FROZEN_CONFIG_K.json (commit 91a43a3) antes de qualquer cálculo nos retidos. Foram escolhidas só na calibração (Etapa K).
- **K por dataset:**
  - TraceRCA: Δ ancorado ao início, latência exclusiva, τ=20, janela de 5 min.
  - ShapleyIQ: estática acumulada desde o início, τ=20, janela de 3 s, penalização do chamador γ=1.
- **K única:** a mesma configuração nos dois datasets (estática acumulada, τ=50, janela de 5 ticks, γ=1). É a que tem maior A@1 médio de calibração nos dois datasets.

**Aviso:** é a segunda vez que os casos retidos são usados; a primeira foi a avaliação da Etapa I/F. Por isso o teste final deve ser feito num conjunto novo (RCAEval, parte 2).

**Verificação:** os valores de calibração recalculados coincidem com a seleção (0,50 / 0,881 / 0,853).

### A@1 nos retidos [IC95]; A@3 e AvgR

| Método | TraceRCA (17) A@1 | A@3 | AvgR | ShapleyIQ (148) A@1 | A@3 | AvgR |
|---|---|---|---|---|---|---|
| **GambitRCA K por dataset** | **0,68 [0,47–0,88]** | 0,76 | 3,06 | **0,89 [0,85–0,92]*** | 0,99 | 1,20 |
| GambitRCA K única | 0,68 [0,47–0,88] | 0,71 | 3,29 | 0,87 [0,84–0,91]* | 0,97 | 1,35 |
| GambitRCA Etapa I congelada (janela original) | 0,65 [0,44–0,85] | 0,79 | 3,21 | 0,78 [0,74–0,83]* | 0,94 | 1,94 |
| GambitRCA Etapa I congelada (janela 3 da Etapa J) | 0,51 [0,33–0,70] | 0,68 | 4,25 | 0,79 [0,74–0,83]* | 0,93 | 2,00 |
| ShapleyIQ (Etapa F) | 0,71 [0,47–0,94] | 0,76 | 2,71 | 0,91 [0,88–0,94] | 1,00 | 1,11 |
| TraceRCA (Etapa F) | 0,59 [0,35–0,82] | 0,65 | 3,53 | 0,07 [0,03–0,12] | 0,14 | 14,92 |
| MicroRank (Etapa F) | 0,00 | 0,00 | 10,53 | 0,15 [0,10–0,21] | 0,33 | 9,63 |

\* Série semi-sintética, com 120 s de tráfego normal antes do cenário. O ShapleyIQ recebe os traces do cenário diretamente.

### Diferenças emparelhadas nos retidos (bootstrap, IC95)
- **K por dataset − Etapa I:**
  - TraceRCA: +0,03 [0,00; +0,09]
  - ShapleyIQ: **+0,11 [+0,08; +0,15]**
- **K por dataset − ShapleyIQ (método):**
  - ShapleyIQ: −0,02 [−0,03; −0,01]
  - TraceRCA: −0,03 [−0,09; 0,00]
- **ShapleyIQ por tipo de cenário:**
  - Com uma só causa, K obtém 0,96 (125 casos), contra 0,98 do ShapleyIQ.
  - Com duas causas, obtém 0,50; é o máximo possível com a métrica por causa.

### Leitura
- **ShapleyIQ:** o ganho da Etapa K confirma-se nos retidos (+0,11) e fica perto do previsto pelo LOO (0,88). O GambitRCA fica a 0,02 do ShapleyIQ, que é um método que segue o caminho crítico de cada trace e usa a árvore de spans.
- **TraceRCA:** o ganho previsto (+0,17 em LOO) não se confirma claramente nos retidos (+0,03). Com 17 casos, a incerteza é grande.
- **Configuração única:** funciona quase tão bem como as configurações por dataset (0,68 / 0,87). É uma boa candidata para o teste final.

## Parte 2: RCAEval (Pham et al., WWW'25): ainda não descarregado
O que existe (README e API do Hugging Face, dataset phamquiluan/RCAEval, revisão 8b6c06a, licença MIT):
- 735 casos em RE1, RE2 e RE3, cada um com Online Boutique (OB), Sock Shop (SS) e Train Ticket (TT).
- Há traces só em RE2-OB (90 casos), RE2-TT (90), RE3-OB (30) e RE3-TT (30): 240 casos. RE1 só tem métricas e SS não tem traces.
- Cada caso tem traces.parquet, inject_time.txt (instante da injeção), metrics.parquet e logs.parquet.
- A raiz vem no nome do caso ({suite}_{serviço}_{falha}_{n}) e no índice cases.parquet.
- Falhas:
  - RE2: cpu, mem, disk, delay, loss e socket, em 5 serviços × 3 repetições.
  - RE3: falhas de código (f1–f5).

### Tamanho dos traces
| Subconjunto | traces.parquet |
|---|---|
| RE2-OB | 839 MB |
| RE2-TT | 1 549 MB |
| RE3-OB | 124 MB |
| RE3-TT | 112 MB |
| **Total** | **≈ 2,6 GB** |

Com inject_time.txt e cases.parquet (31 KB) o total fica igual, porque esses ficheiros são pequenos.

### O que é preciso
- **Download:** ≈ 2,6 GB, sem executar código de terceiros. Seria por HTTP direto aos ficheiros do Hugging Face, para ~/GambitRCA-dados/RCAEval.
- **pyarrow:** é preciso instalar o pacote para ler parquet. Não está em nenhum dos venvs.

### Protocolo proposto (a pré-registar antes de olhar para os resultados)
- **Casos:** os 240 casos com traces. A raiz é root_cause_service do cases.parquet. O incidente começa em inject_time e vai até ao fim dos dados do caso. A história normal é tudo o que está antes de inject_time.
- **Entrada comum:** todos os métodos recebem os traces do incidente. Os que precisam de referência normal recebem os traces anteriores à injeção.
- **GambitRCA:** configuração K única, congelada. A unidade do tick ainda é uma escolha em aberto (1 s ou 1 min). Proponho fixá-la já como 1 s com janela de 5 s, ou escolhê-la numa calibração pequena: a repetição _1 de RE2 (60 casos), testando nos restantes 180.
- **Comparação:** ShapleyIQ, TraceRCA e MicroRank com o mesmo protocolo. Métricas A@1, A@3 e AvgR com IC95, e também AC@k e Avg@5 do RCAEval, para comparar com o artigo deles.
