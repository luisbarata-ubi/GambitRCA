#!/usr/bin/env python3
"""Etapa I (melhoria 5): latência própria (exclusiva) por chamada no TraceRCA, agregada por minuto e serviço de destino.
O ficheiro não tem span_id/parent_id. Aproximação do aninhamento, por trace_id:
  pai de uma chamada c (source = s) = chamada p do mesmo trace com target = s, source != target,
  ts_p <= ts_c <= ts_p + latency_p, a mais recente (merge_asof para trás) -> a mais interior;
  exclusiva(p) = max(0, latency_p - soma das latências dos filhos atribuídos).
Chamadas sem pai encontrado não descontam nada. Só leitura de ~/GambitRCA-dados; os traces estão contíguos no CSV
(verificado), por isso o último trace de cada bloco passa para o bloco seguinte.
Saída: target_ticks no formato do pipeline, seleções 'all' (inclusiva) e 'all_excl', para cada tau."""
import argparse, json, time
from pathlib import Path
import numpy as np, pandas as pd
p = argparse.ArgumentParser()
p.add_argument('--input', default=str(Path.home() / 'GambitRCA-dados/art3_rca_all_datase.csv'))
p.add_argument('--base-prep', required=True, help='pasta results/prep/tracerca (ticks, cases, players)')
p.add_argument('--output', required=True); p.add_argument('--taus', type=float, nargs='+', default=[20, 50, 100])
p.add_argument('--chunksize', type=int, default=4_000_000)
a = p.parse_args(); t0 = time.perf_counter(); out = Path(a.output); out.mkdir(parents=True, exist_ok=True)

def excl(d):
    d = d.reset_index(drop=True); d['rid'] = np.arange(len(d))
    par = d[(d.source != d.target) & d.target.notna()][['trace_id', 'timestamp', 'latency', 'target', 'rid']]
    par = par.rename(columns={'target': 'svc', 'timestamp': 'ts_p', 'latency': 'lat_p', 'rid': 'pid'}).sort_values('ts_p')
    ch = d[d.source.notna()][['trace_id', 'timestamp', 'source', 'latency', 'rid']].rename(columns={'source': 'svc'}).sort_values('timestamp')
    m = pd.merge_asof(ch, par, left_on='timestamp', right_on='ts_p', by=['trace_id', 'svc'], direction='backward', allow_exact_matches=True)
    m = m[m.pid.notna() & (m.timestamp <= m.ts_p + m.lat_p) & (m.pid != m.rid)]
    sub = m.groupby('pid').latency.sum()
    d['lat_excl'] = (d.latency - d.rid.map(sub).fillna(0)).clip(lower=0)
    return d, len(m)

parts, carry, stats = [], None, dict(rows=0, matched_children=0)
cols = ['trace_id', 'timestamp', 'latency', 'source', 'target']
for d in pd.read_csv(a.input, usecols=cols, chunksize=a.chunksize, dtype={'trace_id': str, 'source': str, 'target': str}):
    if carry is not None: d = pd.concat([carry, d], ignore_index=True)
    last = d.trace_id.iloc[-1]; carry = d[d.trace_id == last]; d = d[d.trace_id != last]
    d, k = excl(d); stats['rows'] += len(d); stats['matched_children'] += k
    d = d[(d.latency >= 0) & d.target.notna()]; d['tick'] = d.timestamp // 60000
    for tau in a.taus:
        for sel, col in [('all', 'latency'), ('all_excl', 'lat_excl')]:
            v = d[d[col] > tau]
            g = v.groupby(['tick', 'target'])[col].agg(calls='size', lat_max='max', lat_sum='sum').reset_index()
            g['selection'] = sel; g['tau'] = tau; parts.append(g)
    print(f"{stats['rows']:,} linhas, {time.perf_counter() - t0:.0f}s", flush=True)
if carry is not None and len(carry):
    d, k = excl(carry); stats['rows'] += len(d); stats['matched_children'] += k
    d = d[(d.latency >= 0) & d.target.notna()]; d['tick'] = d.timestamp // 60000
    for tau in a.taus:
        for sel, col in [('all', 'latency'), ('all_excl', 'lat_excl')]:
            v = d[d[col] > tau]
            g = v.groupby(['tick', 'target'])[col].agg(calls='size', lat_max='max', lat_sum='sum').reset_index()
            g['selection'] = sel; g['tau'] = tau; parts.append(g)
tt = pd.concat(parts).groupby(['selection', 'tau', 'tick', 'target']).agg(calls=('calls', 'sum'), lat_max=('lat_max', 'max'),
                                                                        lat_sum=('lat_sum', 'sum')).reset_index()
tt = tt.rename(columns={'target': 'service'}); tt.insert(0, 'series', 'tracerca')
tt[['series', 'tau', 'tick', 'selection', 'service', 'calls', 'lat_max', 'lat_sum']].to_csv(out / 'target_ticks.csv', index=False)
b = Path(a.base_prep)
for f in ['ticks.csv', 'cases.csv', 'players.json']: (out / f).write_bytes((b / f).read_bytes())
stats['seconds'] = time.perf_counter() - t0; (out / 'audit.json').write_text(json.dumps(stats, indent=1)); print(stats)
