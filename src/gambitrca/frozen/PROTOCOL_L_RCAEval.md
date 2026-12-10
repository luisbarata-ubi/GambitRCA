# Protocolo pré-registado — Etapa L, teste final no RCAEval
Fixado e com commit ANTES de qualquer resultado no RCAEval (2026-12-09). Aprovado pelo Luís ("Vamos avançar com a tua proposta", 15:04).

Dados: Hugging Face phamquiluan/RCAEval, revisão 8b6c06a7a15bcecdbf70b611a13b789c5925dc17 (MIT), em ~/GambitRCA-dados/RCAEval (só leitura).
Cada caso: traces.parquet (spans: traceID, spanID, parentSpanID, serviceName, operationName, startTime µs, duration µs, statusCode)
e inject_time.txt (segundos Unix). Os traces cobrem ±12 min à volta da injeção.

## Casos
- Universo: os 240 casos com traces: RE2-OB (90), RE2-TT (90), RE3-OB (30), RE3-TT (30).
- Raiz = serviço no nome do caso ({suite}_{serviço}_{falha}_{n}); uma raiz por caso.
- Calibração: os 60 casos RE2 com repetição _1. Servem SÓ para escolher a unidade do tick do GambitRCA ∈ {1 s, 1 min}
  (critério: maior A@1 médio; empate → 1 min). Nenhum outro parâmetro é afinado.
- Teste: os restantes 180 (RE2 _2 e _3 = 120; RE3 todos = 60). Os resultados principais são só estes.

## Entrada comum (sem rótulos)
- Incidente = spans de traces que começam em [inject_time, fim dos dados). Referência normal = traces que começam antes de inject_time.
- Candidatos = serviços que aparecem nos traces do caso (serviceName). Se a raiz não aparecer nos traces, o caso conta
  como falha (posição n+1) para todos os métodos; reporta-se quantos casos estão nessa situação e o resultado sem eles.
- Grafo de chamadas (para a penalização do GambitRCA): pai→filho por parentSpanID, só com traces anteriores à injeção.

## Métodos (todos com a mesma entrada; nenhum afinado no RCAEval exceto o tick do GambitRCA)
- GambitRCA: configuração K única congelada (FROZEN_CONFIG_K.json, "single"): loc=static, acc=True (soma desde o início),
  excl=False, τ=50 ms, janela = 5 ticks, γ=1 (s_i − max_{filho} max(s_c,0)); a_i = máx. duração × nº de spans com duração > τ;
  localização dado o incidente (janelas que intersetam o incidente), métrica = média nas janelas do incidente.
- ShapleyIQ (lonyle/ShapleyIQ@8d964f6): ShapleyValueRCA(using_cache=False).analyze_traces(traces, 'ave_by_prob') +
  contribution_to_prob; spans com spanId/parentSpanId/serviceName/rpc=operationName/timestamp/elapsed;
  no máximo 2000 traces do incidente amostrados com seed 0 (custo); score de serviço = máximo sobre operações.
- MicroRank (mesmo repositório, n_sigma=1): raiz = operação de entrada mais frequente no incidente; estatísticas e traces
  normais = traces anteriores à injeção com essa raiz; traces do incidente com essa raiz + igual número de normais (seed 1),
  no máximo 2000 de cada.
- TraceRCA (NetManAIOps/TraceRCA@b9087c7, hiperparâmetros do Makefile: FISHER=3, SIGMA=1, suporte 0,1, K=100):
  invocações (serviço do pai → serviço do span), latency = duração em ms, http_status = 2 se statusCode ∈ {0, 2xx} senão 5;
  história = invocações anteriores à injeção.

## Métricas
- Por caso: A@1..A@5 (esperança com empates), AvgR (posição média; fora dos candidatos = n+1).
- Agregado: A@1, A@3, AvgR com IC95 bootstrap sobre casos (1000, seed 20261208); AC@k = A@k e Avg@5 = média de AC@1..AC@5
  (definições do RCAEval).
- Quebras: por sistema (OB/TT), por suite (RE2/RE3) e por tipo de falha.
