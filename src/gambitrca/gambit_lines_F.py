#!/usr/bin/env python3
"""Etapa F: linhas GambitRCA no protocolo comum (caso = incidente/cenário dado; sem ADMXGB; localização).
  base: Δ (Algoritmo 1), product, tau=50, janela de 5 ticks (5 min no TraceRCA, 5 s no ShapleyIQ);
  final: configuração congelada da Etapa I (FROZEN_CONFIG_stage_I.json), sem a deteção própria (alarme = incidente).
Métrica: média sobre as janelas do incidente (como na Etapa I), IC95 bootstrap sobre os casos retidos.
ShapleyIQ: usa a série semi-sintética da Etapa I (bloco normal de 120 s, seed 1) porque Δ e z precisam de histórico."""
import json, sys, time, subprocess
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import improvements as I
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
commit = I.git_commit()
F = json.loads((HERE / 'frozen/FROZEN_CONFIG_stage_I.json').read_text()); rows = []
for ds, spec in F['datasets'].items():
    D = I.Data(spec['prep'], spec['split'], True, spec['ticks_per_hour'])
    fin = spec['configs']['final']
    for role, var, w, tau in [('base', 'base', 5, 50.0), ('final', fin['variant'], fin['window'], fin['tau'])]:
        t = time.perf_counter()
        X = D.evaluate('evaluation', w, tau, I.VARIANTS[var], None, spec['href'], spec['min_ref'])
        rows.append(dict(dataset=ds, role=role, variant=var, window=w, tau=tau, seconds=time.perf_counter() - t, **I.summarize(X, 1000, 20261208)))
R = pd.DataFrame(rows); R.to_csv(out / 'gambit_lines.csv', index=False)
(out / 'run_meta.json').write_text(json.dumps(dict(command=' '.join(sys.argv), commit=commit, doc=__doc__), indent=2, ensure_ascii=False))
print(R[['dataset', 'role', 'variant', 'window', 'tau', 'A@1', 'A@1_lo', 'A@1_hi', 'A@3', 'A@3_lo', 'A@3_hi', 'AvgR', 'AvgR_lo', 'AvgR_hi', 'cases']].round(3).to_string())
