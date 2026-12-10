# GambitRCA: código e resultados

Código, configurações congeladas, protocolos pré-registados e resultados do artigo sobre o GambitRCA. É um método de localização da causa raiz em microsserviços que só usa agregados por serviço: o número de chamadas lentas (latência > τ) e a latência máxima, por janela.

Comparam-se o ShapleyIQ, o TraceRCA e o MicroRank, nos três datasets:
- TraceRCA: 33 incidentes, 16 de calibração e 17 retidos;
- ShapleyIQ: 291 cenários, 143 de calibração e 148 retidos;
- RCAEval RE2/RE3 com traces: 240 casos, 60 de calibração e 180 de teste.

## Estrutura
- `src/gambitrca/`: código do método, dos protocolos e dos executores dos baselines.
  - `frozen/`: configurações congeladas (`FROZEN_CONFIG_*.json`) e protocolos pré-registados (`PROTOCOL_*.md`), cada um com commit antes dos resultados a que se aplica.
- `src/original/`: código original do GambitRCA (versão anterior do artigo). `src/repro/` reproduz esse código.
- `results/<etapa>/`: relatórios (`RELATORIO_*.md`), resumos CSV, metadados de cada corrida (`*meta*.json`, com o comando e o commit), tabelas `.tex` e figuras. Ficam de fora:
  - os dados e as séries agregadas, que se reconstroem com os comandos abaixo;
  - três CSV de grelha com mais de 50 MB (`results/C_protocol/calib/shapleyiq_*/case_metrics.csv`).
- `THIRD_PARTY.md`: repositórios externos e os commits usados.

## Instalação (testado em macOS 26, Apple M4, Python 3.9.6)
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements/main.txt
python3 -m venv third_party/.venv-tracerca && third_party/.venv-tracerca/bin/pip install -r requirements/tracerca.txt
python3 -m venv third_party/.venv-rcaeval && third_party/.venv-rcaeval/bin/pip install -r requirements/rcaeval.txt   # pyarrow, só para converter o RCAEval
cp env.example.sh env.sh && source env.sh
```
Depois clonar o código de terceiros (ver `THIRD_PARTY.md`).

## Dados (não incluídos)
| Dataset | Onde obter | Onde pôr |
|---|---|---|
| TraceRCA, subject B (`art3_rca_all_datase.csv` com a coluna ADMXGB, e `ret_info.csv` com as falhas) | **A COMPLETAR**: origem e licença | `~/GambitRCA-dados/` |
| ShapleyIQ (traces Train Ticket e ficheiros de cenário) | **A COMPLETAR**: origem (repositório lonyle/ShapleyIQ ou pedido aos autores) | `$SHAPLEYIQ_DATA` |
| RCAEval RE2-OB, RE2-TT, RE3-OB, RE3-TT (traces) | Hugging Face `phamquiluan/RCAEval`, revisão `8b6c06a7`, MIT: `src/gambitrca/rcaeval_download.sh` (≈ 2,6 GB, só ficheiros de dados) | `~/GambitRCA-dados/RCAEval` |

## Preparação
```bash
# TraceRCA: agregados por minuto, casos e latência própria
python src/repro/prepare_minutes.py --output results/prep/tracerca_minutes
python src/gambitrca/adapt_tracerca.py --minutes-prep results/prep/tracerca_minutes --faults ~/GambitRCA-dados/ret_info.csv --frozen src/original/frozen_match_config.json --output results/prep/tracerca
python src/gambitrca/prepare_exclusive_tracerca.py --base-prep results/prep/tracerca --output results/prep/tracerca_excl
# ShapleyIQ
python src/gambitrca/prepare_shapleyiq.py --output results/prep/shapleyiq_raw
python src/gambitrca/admxgb_shapleyiq.py --raw results/prep/shapleyiq_raw --output results/B_shapleyiq/admxgb
python src/gambitrca/adapt_shapleyiq.py --raw results/prep/shapleyiq_raw --detector results/B_shapleyiq/admxgb --output results/prep/shapleyiq
# RCAEval
src/gambitrca/rcaeval_download.sh
third_party/.venv-rcaeval/bin/python src/gambitrca/rcaeval_convert.py
```

## Um comando por resultado
Cada `results/<etapa>/RELATORIO_*.md` descreve o protocolo e os números. Cada pasta de resultados tem um `*meta*.json` com o comando exato e o commit.

| Resultado | Comando | Relatório |
|---|---|---|
| Etapas A–E: reprodução, protocolo, varrimentos, desfasamentos | `src/gambitrca/stage_A_tracerca.sh`, `stage_B_shapleyiq.sh`, `stage_C_protocol.sh`, `stage_D_sweeps.sh`, `stage_E_offsets.sh` | `results/{A..E}_*/` |
| Comparação com ShapleyIQ, MicroRank e TraceRCA nos retidos (F) | `python src/gambitrca/baselines_shapleyiq_dataset.py --output results/F_baselines/shapleyiq`; `python src/gambitrca/baselines_tracerca_dataset.py --output results/F_baselines/tracerca`; `third_party/.venv-tracerca/bin/python src/gambitrca/baselines_tracerca_method.py --dataset {tracerca,shapleyiq} --output results/F_baselines/tracerca_method_{…}`; `python src/gambitrca/gambit_lines_F.py results/F_baselines/gambit` | `results/F_baselines/RELATORIO_F.md` |
| Desvio face aos valores publicados (F2) | `python src/gambitrca/f2_microrank_sanity.py results/F2_sanity/microrank`; `third_party/.venv-tracerca/bin/python src/gambitrca/f2_tracerca_sanity.py results/F2_sanity/tracerca` | `results/F2_sanity/RELATORIO_F2.md` |
| Autodeteção (G, H) | `src/gambitrca/stage_G_self_detection.sh`, `stage_H_shapleyiq_selfdet.sh` | `results/G_*`, `results/H_*` |
| Melhorias congeladas (I) | `src/gambitrca/stage_I_calibrate.sh`; `python src/gambitrca/improvements.py evaluate --frozen src/gambitrca/frozen/FROZEN_CONFIG_stage_I.json --output results/I_improvements/heldout` | `results/I_improvements/` |
| Tamanho das janelas (J) | `python src/gambitrca/stage_J_window_sweep.py results/J_window_sweep` | `results/J_window_sweep/RELATORIO_J.md` |
| Análise de erros e correções (K, K2) | `python src/gambitrca/k_graphs.py`; `python src/gambitrca/k_error_analysis.py`; `python src/gambitrca/k_loo.py results/K_error_analysis`; `python src/gambitrca/k_eval_heldout.py results/K_error_analysis/heldout` | `results/K_error_analysis/RELATORIO_K*.md` |
| Teste final no RCAEval (L, pré-registado em `frozen/PROTOCOL_L_RCAEval.md`) | `python src/gambitrca/rcaeval_gambit.py calibrate results/L_rcaeval`; `python src/gambitrca/rcaeval_gambit.py test results/L_rcaeval 60`; `python src/gambitrca/rcaeval_baselines.py results/L_rcaeval test`; `third_party/.venv-tracerca/bin/python src/gambitrca/rcaeval_tracerca.py results/L_rcaeval test`; `python src/gambitrca/rcaeval_report.py results/L_rcaeval` | `results/L_rcaeval/RELATORIO_L*.md` |
| Regra M: referência pré-falha, latência própria e profundidade (análise posterior) | `python src/gambitrca/m_depth.py results/M_depth calibration`; `python src/gambitrca/m_depth.py results/M_depth evaluation`; `python src/gambitrca/rcaeval_m_test.py results/M_depth` | `results/M_depth/RELATORIO_M.md` |
| Comparação caso a caso com o ShapleyIQ (N) | `python src/gambitrca/baselines_shapleyiq_dataset.py --which calibration --output results/N_vs_shapleyiq/shapleyiq_cal`; `python src/gambitrca/n_gamma.py results/N_vs_shapleyiq` | `results/N_vs_shapleyiq/RELATORIO_N.md` |
| Tempos de execução e escalabilidade (O) | `src/gambitrca/o_run_all.sh`; `third_party/.venv-tracerca/bin/python src/gambitrca/o_report.py results/O_runtime` | `results/O_runtime/RELATORIO_O.md`, `runtime_table.tex`, `scaling_loglog.pdf` |

Os scripts recusam correr com alterações por gravar em `src/` (o commit fica registado em cada resultado). Faça commit antes de correr.

## Licença
MIT (ver `LICENSE`). Os datasets e o código de terceiros têm as suas próprias licenças.
