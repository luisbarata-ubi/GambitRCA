# Etapa J — Efeito do tamanho da janela no GambitRCA

**Protocolo:** o mesmo da Etapa F.
- Localização dado o incidente, sem ADMXGB. A métrica é a média sobre as janelas que intersetam o incidente.
- Duas configurações; em cada uma só varia a janela:
  - base Δ (product, τ=50);
  - congelada da Etapa I (TraceRCA: only5, τ=100; ShapleyIQ: +1+2+3, τ=20).
- Para cada janela uso 5 offsets da grelha (0; 0,2; 0,4; 0,6; 0,8 de w).
- IC95 por bootstrap no offset 0.
- A janela é escolhida só na calibração: maior A@1 médio sobre os offsets.

**Ficheiros:**
- Script: src/gambitrca/stage_J_window_sweep.py
- Figura: A1_vs_window.png
- Tabelas: summary.csv, selection.csv e all_offsets.csv

## Escolha na calibração → resultado nos retidos

| Dataset | Configuração | Janela escolhida (calib.) | A@1 calib. | A@1 retidos, média dos offsets | A@1 retidos, offset 0 [IC95] | A@3 retidos | AvgR retidos | Melhor janela a posteriori nos retidos (OTIMISTA) | Spearman calib. vs retidos |
|---|---|---|---|---|---|---|---|---|---|
| TraceRCA | base Δ | 3 min | 0,41 | 0,54 | 0,51 [0,33–0,71] | 0,68 | 4,01 | 3 min → 0,54 | 0,73 (p=0,016) |
| TraceRCA | congelada | 3 min | 0,43 | 0,56 | 0,51 [0,33–0,70] | 0,66 | 4,37 | 7 min → 0,59 | 0,60 (p=0,067) |
| ShapleyIQ | base Δ | 20 s | 0,54 | 0,56 | 0,57 [0,51–0,63] | 0,78 | 3,69 | 20 s → 0,56 | 1,00 |
| ShapleyIQ | congelada | 3 s | 0,80 | 0,79 | 0,79 [0,74–0,83] | 0,94 | 1,96 | 3 s → 0,79 | 0,98 |

## Leitura

### ShapleyIQ
- A janela importa muito para a base Δ: o A@1 vai de 0,23 com 1 s a 0,56 com 20 s e cai para 0,22 com 60 s.
- Com a melhor janela, a base Δ passa de 0,34 (janela de 5 s, a da Etapa F) para 0,56.
- A versão congelada é pouco sensível entre 1 e 10 s (0,75–0,79) e só cai a partir de 30 s.
- A ordenação das janelas na calibração transfere-se quase perfeitamente para os retidos (ρ = 0,98–1,00).

### TraceRCA
- As janelas curtas a médias (3–10 min) são as melhores.
- A partir de 15–20 min o A@1 cai, e com 60 min fica em 0,38.
- Com 16/17 casos, os IC95 (±0,2) e a variação entre offsets (até 0,2) são maiores do que as diferenças entre janelas de 3 a 10 min. Nenhuma janela nesse intervalo é estatisticamente melhor do que outra.
- A transferência calibração → retidos é moderada (ρ = 0,60–0,73).
- A janela escolhida na calibração (3 min) dá nos retidos 0,54–0,56. A melhor a posteriori (7 min, 0,59) seria uma escolha otimista.

### Nota
- No TraceRCA, a calibração tem A@1 sistematicamente mais baixo do que os retidos. Os casos de calibração são mais difíceis, mas a forma da curva é a mesma.
