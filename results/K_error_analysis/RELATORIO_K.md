# Etapa K — Análise de erros do GambitRCA e correções (só calibração)

**Regra seguida:** a análise de erros e a escolha de correções usam apenas os casos de calibração (TraceRCA 16, ShapleyIQ 143). Não calculei nada nos casos retidos.
- Os ganhos abaixo são estimados com leave-one-out (LOO) sobre a calibração. Em cada caso, a configuração é escolhida nos outros casos.
- Configurações de partida (janela escolhida na Etapa J):
  - base Δ: TraceRCA 3 min, ShapleyIQ 20 s;
  - congelada: TraceRCA only5 com τ=100 e 3 min; ShapleyIQ +1+2+3 com τ=20 e 3 s.

## 1. Categorias de erro
Relação entre o serviço que fica em 1.º e a raiz no grafo de chamadas (sem rótulos). Ficheiros: calibration_cases.csv e categories.csv.

| Dataset | Configuração | Acertos | Montante (chamador) | Jusante (chamado) | Irmão | Sem relação | Várias raízes | A@1 calib. |
|---|---|---|---|---|---|---|---|---|
| TraceRCA | base Δ | 2 | 6 | 2 | 1 | 5 | — | 0,33 |
| TraceRCA | congelada | 2 | 5 | 2 | 1 | 6 | — | 0,33 |
| ShapleyIQ | base Δ | 46 | 44 | 5 | 3 | 36 | 9 | 0,55 |
| ShapleyIQ | congelada | 67 | 11 | 15 | 2 | 41 | 7 | 0,79 |

(Contam casos com A@1 < 1 na média das janelas do incidente.)

## 2. Mecanismos por trás das categorias
- **(A) A raiz tem mais chamadas lentas no incidente, mas perde no Δ.**
  - No TraceRCA isto acontece em 100% dos erros "montante" e "irmão".
  - Causa: o Δ compara com a janela anterior, que a meio do incidente já está contaminada.
- **(B) Serviços de muito tráfego ganham em contagem bruta.**
  - É o caso de "sem relação" no TraceRCA e de 71% de "sem relação" na versão congelada do ShapleyIQ. Aqui a raiz tem menos chamadas lentas do que o 1.º.
- **(C) Chamadores herdam a latência do filho.**
  - É o caso de "montante" no ShapleyIQ: 44 casos na base, a maior categoria.

## 3. Correções
- **A — ancorar ao início do incidente:** Δ face à janela anterior ao início, ou soma desde o início.
- **B — normalizar pelo histórico do próprio serviço:** z robusto da contagem de chamadas lentas.
- **C — penalizar chamadores explicados pelo filho:** s_i' = s_i − γ·max_{filhos c} max(s_c, 0), com γ ∈ {0; 0,25; 0,5; 1}.

Grelha: loc × acc × excl × τ {20, 50, 100} × 3 janelas × γ = 432 configurações por dataset.

## 4. Ganho estimado em LOO (A@1 de calibração)

| Dataset | Partida | Atual | Só A | Só B | Só C | A+B | A+B+C | Ganho LOO da melhor família [IC95 emparelhado] | Casos que melhoram / pioram |
|---|---|---|---|---|---|---|---|---|---|
| TraceRCA | congelada | 0,33 | **0,50** | 0,34 | 0,33 | 0,50 | 0,50 | +0,17 [+0,02; +0,31] (só A) | 6 / 1 |
| TraceRCA | base Δ | 0,33 | **0,50** | 0,34 | 0,33 | 0,50 | 0,50 | — | — |
| ShapleyIQ | congelada | 0,79 | 0,78 | 0,78 | **0,86** | 0,78 | **0,88** | +0,07 [+0,04; +0,10] (só C); +0,09 [+0,05; +0,13] (A+B+C) | 32 / 5; 64 / 12 |
| ShapleyIQ | base Δ | 0,55 | 0,58 | 0,74 | 0,65 | 0,78 | **0,88** | — | — |

As configurações mais escolhidas em LOO:
- **TraceRCA:** Δ ancorado (acc), latência exclusiva, τ=20, janela de 5 min, γ=0.
- **ShapleyIQ:** estática acumulada desde o início (static+acc), τ=20, janela de 3 s, γ=1, ou seja penalização total do chamador pelo filho mais suspeito.

## 5. Leitura
- **ShapleyIQ:** a correção C (penalizar chamadores explicados pelo filho) é a que mais ajuda, e é consistente: melhora 32 casos e piora 5. Combinada com A, leva a calibração de 0,79 para 0,88 em LOO.
- **TraceRCA:** a correção que ajuda é A (ancorar ao início). C não ajuda, porque aqui os erros "montante" vêm do Δ contaminado e não de latência herdada. Com 16 casos, o ganho (+0,17) é incerto, com IC de +0,02 a +0,31.
- **Próximo passo:** congelar estas configurações e avaliá-las uma única vez nos retidos, para confirmar os ganhos. Isso precisa da tua confirmação.

## Ficheiros
- **Scripts:** src/gambitrca/k_graphs.py, k_error_analysis.py e k_loo.py.
- **Resultados:** loo_results.csv e loo_matrix_*.csv.
