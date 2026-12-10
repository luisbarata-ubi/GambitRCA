# Etapa I — cinco melhorias ao GambitRCA (commits e1399bc, 412a110)

## Regras
- Sem ADMXGB.
  - TraceRCA: deteção própria. Há alarme quando max_i Δ⁺ ≥ limiar, com o limiar escolhido por F1 máximo nas janelas de calibração; localização nas janelas em alarme.
  - ShapleyIQ: só localização. Todas as janelas do cenário são consideradas em alarme. O histórico normal é o bloco semi-sintético de 120 s, seed 1, da Etapa H.
- Todas as escolhas (variante, janela, τ, limiar) foram feitas só nos casos de calibração: 16 no TraceRCA e 143 no ShapleyIQ, com a divisão da Etapa C.
- A configuração foi congelada em FROZEN_CONFIG.json (src/gambitrca/frozen/, commit 412a110) antes de qualquer avaliação nos casos retidos.
- Avaliação única nos casos retidos (17 / 148), com IC95 por bootstrap sobre casos.
- Métrica principal: A@k na média das janelas do incidente; uma janela sem alarme ou sem score conta como falha. Também reporto a métrica na 1.ª janela em alarme.
- Grelha de calibração: janelas TraceRCA {2, 5, 10, 15} min e ShapleyIQ {1, 2, 5, 10} s; τ ∈ {20, 50, 100}. H_ref/mínimo: 120/60 min (TraceRCA) e 60/20 s (ShapleyIQ).

## Definições
- **(1) Duas fases:** alarme por Δ e localização pela atribuição estática a_i (product) na janela em alarme.
- **(2) Contagem normalizada:** z_i = (n_i − mediana_i)/(MAD_i + 1). n_i é o número de chamadas com latência > τ. O histórico são as janelas anteriores sem alarme dentro de H_ref.
- **(3) Evidência ancorada no início:**
  - para Δ: a_i(t) − a_i(janela antes do início do episódio);
  - para o estático: Σ a_i desde o início;
  - para z: Σ max(z_i, 0) desde o início, com o histórico congelado no início do alarme.
- **(4) Robustez ao alinhamento:** janela deslizante com passo max(1, w//5), equivalente a K = 5 grelhas desfasadas (K = w quando w < 5).
- **(5) Latência própria:**
  - ShapleyIQ: duração do span menos a soma das durações dos spans filhos (relação pai-filho real).
  - TraceRCA: o ficheiro não tem span_id. O aninhamento foi reconstruído por trace_id: o pai de uma chamada com source = s é a chamada mais recente do mesmo trace com target = s cujo intervalo [ts, ts + latência] a contém.
  - Atribuí 31,2 M das 85,6 M chamadas a um pai; as restantes não descontam nada.
  - É uma aproximação.

## Calibração tracerca (16 casos; melhor janela e τ por variante)

| Variante | Janela | τ | A@1 incidente | A@3 | AvgR | A@1 1.ª janela | A@3 1.ª janela | Detetados |
|---|---|---|---|---|---|---|---|---|
| base (Δ, Algoritmo 1) | 5 | 20 | 0.38 | 0.47 | 7.12 | 0.50 | 0.56 | 0.94 |
| +1 localização estática (= 1 sozinha) | 5 | 20 | 0.41 | 0.53 | 6.25 | 0.50 | 0.69 | 0.94 |
| +2 contagem normalizada por serviço | 15 | 100 | 0.31 | 0.31 | 9.22 | 0.31 | 0.31 | 0.69 |
| +3 evidência ancorada no início | 15 | 100 | 0.31 | 0.33 | 8.44 | 0.32 | 0.34 | 0.69 |
| +4 K grelhas (passo w/5) | 10 | 100 | 0.22 | 0.24 | 9.64 | 0.25 | 0.32 | 0.69 |
| +5 latência própria | 10 | 100 | 0.22 | 0.22 | 9.88 | 0.31 | 0.32 | 0.69 |
| só 2 (Δ da contagem normalizada) | 15 | 100 | 0.25 | 0.31 | 8.75 | 0.25 | 0.31 | 0.62 |
| só 3 (Δ ancorado no início) | 5 | 20 | 0.44 | 0.50 | 6.81 | 0.50 | 0.62 | 0.94 |
| só 4 (Δ com K grelhas) | 5 | 20 | 0.33 | 0.42 | 7.60 | 0.50 | 0.69 | 1.00 |
| só 5 (Δ com latência própria) | 15 | 100 | 0.44 | 0.56 | 6.16 | 0.44 | 0.56 | 0.81 |

## Calibração shapleyiq (143 casos; melhor janela e τ por variante)

| Variante | Janela | τ | A@1 incidente | A@3 | AvgR | A@1 1.ª janela | A@3 1.ª janela | Detetados |
|---|---|---|---|---|---|---|---|---|
| base (Δ, Algoritmo 1) | 10 | 50 | 0.43 | 0.62 | 6.41 | 0.48 | 0.73 | 1.00 |
| +1 localização estática (= 1 sozinha) | 5 | 50 | 0.56 | 0.92 | 1.98 | 0.47 | 0.79 | 1.00 |
| +2 contagem normalizada por serviço | 10 | 20 | 0.76 | 0.91 | 1.90 | 0.63 | 0.85 | 1.00 |
| +3 evidência ancorada no início | 5 | 20 | 0.79 | 0.93 | 1.87 | 0.61 | 0.85 | 1.00 |
| +4 K grelhas (passo w/5) | 2 | 20 | 0.78 | 0.92 | 2.10 | 0.59 | 0.80 | 1.00 |
| +5 latência própria | 1 | 50 | 0.64 | 0.72 | 4.08 | 0.61 | 0.68 | 1.00 |
| só 2 (Δ da contagem normalizada) | 10 | 50 | 0.48 | 0.65 | 5.79 | 0.59 | 0.84 | 1.00 |
| só 3 (Δ ancorado no início) | 10 | 50 | 0.59 | 0.83 | 2.96 | 0.48 | 0.73 | 1.00 |
| só 4 (Δ com K grelhas) | 10 | 100 | 0.43 | 0.62 | 6.42 | 0.32 | 0.56 | 1.00 |
| só 5 (Δ com latência própria) | 10 | 50 | 0.44 | 0.54 | 6.66 | 0.46 | 0.63 | 1.00 |

## Configuração congelada (FROZEN_CONFIG.json)

- tracerca / final: only5, janela 15, τ 100, limiar 6664552 (A@1 calibração 0.44)
- tracerca / base: base, janela 5, τ 20, limiar 5274225 (A@1 calibração 0.38)
- tracerca / full: +1+2+3+4+5, janela 10, τ 100, limiar 5045894 (A@1 calibração 0.22)
- shapleyiq / final: +1+2+3, janela 5, τ 20 (A@1 calibração 0.79)
- shapleyiq / base: base, janela 10, τ 50 (A@1 calibração 0.43)
- shapleyiq / full: +1+2+3+4+5, janela 1, τ 50 (A@1 calibração 0.64)

'final' = variante com maior A@1 de calibração. 'base' e 'full' são referências declaradas antes da avaliação.

## Avaliação única nos casos retidos

| Conjunto | Papel | Variante | Janela | τ | Detetados | A@1 incidente [IC95] | A@3 [IC95] | AvgR | A@1 1.ª janela [IC95] | A@3 1.ª | AvgR 1.ª |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tracerca (17) | final | only5 | 15 | 100 | 0.76 | 0.50 [0.29–0.74] | 0.62 [0.38–0.82] | 5.74 | 0.53 [0.29–0.76] | 0.71 | 4.88 |
| tracerca (17) | base | base | 5 | 20 | 0.82 | 0.47 [0.26–0.71] | 0.56 [0.32–0.79] | 6.12 | 0.53 [0.29–0.76] | 0.59 | 5.18 |
| tracerca (17) | full | +1+2+3+4+5 | 10 | 100 | 0.76 | 0.29 [0.13–0.47] | 0.38 [0.20–0.55] | 8.61 | 0.47 [0.24–0.71] | 0.47 | 6.06 |
| shapleyiq (148) | final | +1+2+3 | 5 | 20 | 0.99 | 0.78 [0.74–0.82] | 0.94 [0.91–0.96] | 1.94 | 0.66 [0.60–0.72] | 0.89 | 2.10 |
| shapleyiq (148) | base | base | 10 | 50 | 0.99 | 0.42 [0.38–0.46] | 0.64 [0.61–0.67] | 6.25 | 0.53 [0.46–0.62] | 0.79 | 3.07 |
| shapleyiq (148) | full | +1+2+3+4+5 | 1 | 50 | 1.00 | 0.64 [0.57–0.70] | 0.71 [0.66–0.77] | 4.16 | 0.63 [0.56–0.70] | 0.69 | 4.07 |

## Leitura
- **ShapleyIQ (localização sobre a série semi-sintética)**
  - A melhoria grande é a (2), a contagem de chamadas > τ normalizada por serviço: na calibração A@1 passa de 0,56 (estático) para 0,76. A (3) junta pouco (0,79).
  - (4) e (5) não ajudam: a cadeia completa cai para 0,64.
  - Nos retidos, a configuração final (+1+2+3, 5 s, τ=20) dá A@1 0,78 [0,74–0,82] e A@3 0,94, contra 0,42 [0,38–0,46] da base.
  - O ganho depende do histórico normal por serviço, que no ShapleyIQ vem do bloco semi-sintético da Etapa H.
- **TraceRCA (deteção + localização, 16/17 casos)**
  - Nenhuma melhoria se destaca.
  - As diferenças na calibração são de 1 caso, ou seja, 0,06 em A@1. A final escolhida, só 5 (Δ com latência própria, 15 min, τ=100), dá 0,50 [0,29–0,74] nos retidos, contra 0,47 [0,26–0,71] da base.
  - Os intervalos sobrepõem-se quase totalmente.
  - (2) e (3) pioram no TraceRCA: as falhas injetadas são de latência e a contagem de chamadas > τ quase não muda. A deteção também baixa (0,69 de casos detetados contra 0,94), porque há menos histórico completo.
- **Conclusão:** a melhoria com efeito claro e consistente entre calibração e retidos é a (2) no ShapleyIQ. No TraceRCA, com 17 casos, não há evidência de melhoria.

## Custos
- Latência exclusiva TraceRCA: 58 s (85,6 M linhas).
- Construção ShapleyIQ: cerca de 2 s.
- Calibração: 4 s e 140 MB (TraceRCA); 78 s e 292 MB (ShapleyIQ).
- Avaliação nos retidos: 5,7 s e 322 MB.

