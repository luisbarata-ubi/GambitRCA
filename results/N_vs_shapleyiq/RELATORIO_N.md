# Etapa N: onde o GambitRCA perde para o ShapleyIQ (só casos de calibração)

Corri o ShapleyIQ (método) também nos casos de calibração (opção --which calibration) para comparar caso a caso.

| Calibração | GambitRCA | ShapleyIQ |
|---|---|---|
| ShapleyIQ (143), A@1 | 0,853 (K única) | 0,892 |
| ShapleyIQ, só raiz única (122) | 0,914 | 0,959 |
| ShapleyIQ, multi-raiz (21) | 0,500 | 0,500 |
| TraceRCA (16), A@1 / A@3 / AvgR | 0,50 / 0,59 / 4,69 (regra M); K: 0,50 / 0,69 / 3,72 | 0,50 / 0,63 / 3,44 |

## Dataset ShapleyIQ, raiz única
- **Janelas erradas:** 92 de 942.
- **Quem vence a raiz nessas janelas:**
  - num caso em que a raiz é chamada (33), o chamador direto;
  - em 55, um serviço sem relação com a raiz, naturalmente lento e com muito tráfego (ts-preserve-service 32, ts-basic-service 16);
  - em 4, um filho.
- **Quando acontece:** quase sempre na 1.ª ou 2.ª janela do incidente, quando o sinal ainda é fraco.
- **Casos com A@1 do ShapleyIQ = 1 e do GambitRCA < 0,75:** 5, todos com a raiz em 2.º lugar em parte das janelas.

## Penalização do chamador mais forte ou recursiva (LOO)
- **ShapleyIQ:** máximo 0,868 com γ=3. Em LOO, 0,862, ganho +0,009 [−0,012; +0,032]; não significativo.
- **TraceRCA:** sem alteração.
