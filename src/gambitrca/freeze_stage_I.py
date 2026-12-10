#!/usr/bin/env python3
"""Congela a configuração final da Etapa I a partir SÓ dos resultados de calibração.
Por conjunto: 'final' = variante com maior A@1 (média do incidente) na calibração, desempates A@3, AvgR, janela, tau;
referências declaradas antes da avaliação: 'base' (Algoritmo 1 com autodeteção) e 'full' (+1+2+3+4+5), cada uma com a
sua melhor (janela, tau) na calibração."""
import argparse, json
from pathlib import Path
import pandas as pd
p = argparse.ArgumentParser(); p.add_argument('--calib', nargs='+', required=True, help='NOME=dir_calibração')
p.add_argument('--output', required=True); a = p.parse_args()
F = dict(rule=__doc__, datasets={})
for spec in a.calib:
    name, d = spec.split('='); d = Path(d)
    meta = json.loads((d / 'run_meta.json').read_text()); cfg = meta['config']
    B = pd.read_csv(d / 'calibration_best_per_variant.csv')
    fin = B.sort_values(['A@1', 'A@3', 'AvgR', 'window', 'tau'], ascending=[False, False, True, True, True]).iloc[0]
    def c(r): return dict(variant=r.variant, window=int(r.window), tau=float(r.tau),
                          threshold=None if pd.isna(r.threshold) else float(r.threshold),
                          calibration_A1=float(r['A@1']), calibration_A1_first=float(r['A@1_first']))
    F['datasets'][name] = dict(prep=cfg['prep'], split=cfg['split'], oracle_onset=cfg['oracle_onset'],
                               ticks_per_hour=cfg['ticks_per_hour'], href=cfg['href'], min_ref=cfg['min_ref'],
                               calibration_commit=meta['commit'],
                               configs=dict(final=c(fin), base=c(B[B.variant == 'base'].iloc[0]),
                                            full=c(B[B.variant == '+1+2+3+4+5'].iloc[0])))
Path(a.output).write_text(json.dumps(F, indent=2, ensure_ascii=False)); print(json.dumps(F, indent=1, ensure_ascii=False))
